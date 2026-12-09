use crate::cli::Args;
use crate::framing::{
    Frame, ProtocolVersion, SeqTracker, KIND_DATA, KIND_PING, KIND_PONG, MAX_PAYLOAD_V2,
};
use crate::metrics::Metrics;
use crate::tls::{
    build_client_config, build_server_config, parse_leaf_identity, ReloadableClientVerifier,
    SessionRegistry,
};
use anyhow::{anyhow, bail, Context, Result};
use bytes::{Bytes, BytesMut};
use regex::Regex;
use socket2::{SockRef, TcpKeepalive};
use std::net::SocketAddr;
use std::sync::atomic::Ordering;
use std::sync::{Arc, Mutex, RwLock};
use std::time::{Duration, Instant};
use tokio::io::{AsyncRead, AsyncReadExt, AsyncWrite, AsyncWriteExt, BufWriter};
use tokio::net::{TcpListener, TcpStream, UdpSocket};
use tokio::sync::{mpsc, watch, Semaphore};
use tokio_rustls::{TlsAcceptor, TlsConnector};

const HANDSHAKE_TIMEOUT: Duration = Duration::from_secs(6);
const HEARTBEAT_INTERVAL: Duration = Duration::from_secs(3);
const HEARTBEAT_TIMEOUT: Duration = Duration::from_secs(12);
const READ_DEADLINE: Duration = Duration::from_secs(20);
const WRITER_BUF_CAP: usize = 64 * 1024;
const UDP_SOCKET_BUF: usize = 4 * 1024 * 1024;

fn tune_udp_socket(sock: &UdpSocket) {
    let sock_ref = SockRef::from(sock);
    let _ = sock_ref.set_recv_buffer_size(UDP_SOCKET_BUF);
    let _ = sock_ref.set_send_buffer_size(UDP_SOCKET_BUF);
}

fn tune_tcp_stream(stream: &TcpStream) {
    let _ = stream.set_nodelay(true);
    let sock_ref = SockRef::from(stream);
    let ka = TcpKeepalive::new()
        .with_time(Duration::from_secs(15))
        .with_interval(Duration::from_secs(5));
    let _ = sock_ref.set_tcp_keepalive(&ka);
}

fn monotonic_ts_bytes(epoch: Instant) -> [u8; 8] {
    let us = epoch.elapsed().as_micros() as u64;
    us.to_be_bytes()
}

async fn exchange_preamble<S: AsyncRead + AsyncWrite + Unpin>(
    stream: &mut S,
    expected: &[u8; 8],
) -> Result<()> {
    stream.write_all(expected).await?;
    stream.flush().await?;
    let mut got = [0u8; 8];
    stream.read_exact(&mut got).await?;
    if &got != expected {
        bail!("invalid_protocol_preamble");
    }
    Ok(())
}

#[allow(clippy::too_many_arguments)]
async fn run_tls_writer<W: AsyncWrite + Unpin>(
    writer: W,
    mut data_rx: mpsc::Receiver<Bytes>,
    mut ctrl_rx: mpsc::Receiver<Frame>,
    max_payload: usize,
    batch_packets: usize,
    metrics: Arc<Metrics>,
    epoch: Instant,
    mut cancel_rx: watch::Receiver<bool>,
) -> Result<()> {
    let mut bw = BufWriter::with_capacity(WRITER_BUF_CAP, writer);
    let mut out_buf = BytesMut::with_capacity(8192);
    let mut tx_seq: u64 = 1;
    let mut ping_ticker = tokio::time::interval(HEARTBEAT_INTERVAL);
    ping_ticker.set_missed_tick_behavior(tokio::time::MissedTickBehavior::Delay);
    // Advance past immediate tick at t=0; first PING after 3s (or send immediate? wait 3s is standard)
    ping_ticker.tick().await;

    loop {
        out_buf.clear();
        let mut frames_in_batch = 0usize;

        tokio::select! {
            biased;
            _ = cancel_rx.changed() => {
                if *cancel_rx.borrow() {
                    break;
                }
                continue;
            }
            Some(ctrl) = ctrl_rx.recv() => {
                ctrl.encode_into(&mut out_buf, max_payload)?;
                frames_in_batch += 1;
            }
            _ = ping_ticker.tick() => {
                let ping = Frame::ping(monotonic_ts_bytes(epoch));
                ping.encode_into(&mut out_buf, max_payload)?;
                frames_in_batch += 1;
            }
            maybe_pkt = data_rx.recv() => {
                let Some(pkt) = maybe_pkt else {
                    break;
                };
                if pkt.len() > max_payload {
                    continue;
                }
                let frame = Frame::data(tx_seq, pkt);
                tx_seq = tx_seq.saturating_add(1);
                frame.encode_into(&mut out_buf, max_payload)?;
                frames_in_batch += 1;
            }
        }

        // Coalesce any pending control frames first, then up to batch_packets data frames.
        while frames_in_batch < batch_packets {
            if let Ok(ctrl) = ctrl_rx.try_recv() {
                ctrl.encode_into(&mut out_buf, max_payload)?;
                frames_in_batch += 1;
                continue;
            }
            match data_rx.try_recv() {
                Ok(pkt) => {
                    if pkt.len() > max_payload {
                        continue;
                    }
                    let frame = Frame::data(tx_seq, pkt);
                    tx_seq = tx_seq.saturating_add(1);
                    frame.encode_into(&mut out_buf, max_payload)?;
                    frames_in_batch += 1;
                }
                Err(_) => break,
            }
        }

        if !out_buf.is_empty() {
            bw.write_all(&out_buf).await?;
            bw.flush().await?;
            metrics
                .frames_written
                .fetch_add(frames_in_batch as u64, Ordering::Relaxed);
            metrics.tls_flushes.fetch_add(1, Ordering::Relaxed);
        }
    }

    let _ = bw.shutdown().await;
    Ok(())
}

async fn run_tls_reader<R: AsyncRead + Unpin>(
    mut reader: R,
    ctrl_tx: mpsc::Sender<Frame>,
    max_payload: usize,
    metrics: Arc<Metrics>,
    epoch: Instant,
    mut cancel_rx: watch::Receiver<bool>,
    on_datagram: impl Fn(Bytes) -> std::pin::Pin<Box<dyn std::future::Future<Output = Result<()>> + Send>>
        + Send,
) -> Result<()> {
    let mut seq_tracker = SeqTracker::default();
    let mut last_pong = Instant::now();
    let mut hb_check = tokio::time::interval(Duration::from_secs(1));
    hb_check.set_missed_tick_behavior(tokio::time::MissedTickBehavior::Skip);

    loop {
        tokio::select! {
            biased;
            _ = cancel_rx.changed() => {
                if *cancel_rx.borrow() {
                    break;
                }
            }
            _ = hb_check.tick() => {
                if last_pong.elapsed() > HEARTBEAT_TIMEOUT {
                    metrics.heartbeat_timeouts.fetch_add(1, Ordering::Relaxed);
                    bail!("heartbeat_roundtrip_timeout");
                }
            }
            res = tokio::time::timeout(READ_DEADLINE, Frame::decode_from(&mut reader, max_payload)) => {
                let frame = match res {
                    Ok(Ok(f)) => f,
                    Ok(Err(e)) => {
                        let msg = format!("{e:#}");
                        if msg.contains("invalid_frame") || msg.contains("invalid_data_frame_length") || msg.contains("invalid_control_frame_length") {
                            metrics.invalid_frames.fetch_add(1, Ordering::Relaxed);
                        }
                        return Err(e);
                    }
                    Err(_) => {
                        metrics.heartbeat_timeouts.fetch_add(1, Ordering::Relaxed);
                        bail!("tls_read_deadline_expired");
                    }
                };
                match frame.kind {
                    KIND_DATA => {
                        if let Err(e) = seq_tracker.check_data_seq(frame.seq) {
                            metrics.sequence_gaps.fetch_add(1, Ordering::Relaxed);
                            return Err(e);
                        }
                        last_pong = Instant::now();
                        on_datagram(frame.data).await?;
                    }
                    KIND_PING => {
                        last_pong = Instant::now();
                        let mut ts = [0u8; 8];
                        ts.copy_from_slice(&frame.data);
                        let _ = ctrl_tx.try_send(Frame::pong(ts));
                    }
                    KIND_PONG => {
                        last_pong = Instant::now();
                        let mut ts = [0u8; 8];
                        ts.copy_from_slice(&frame.data);
                        let sent_us = u64::from_be_bytes(ts);
                        let now_us = epoch.elapsed().as_micros() as u64;
                        if now_us >= sent_us {
                            metrics.rtt_us.store(now_us - sent_us, Ordering::Relaxed);
                        }
                    }
                    _ => {
                        metrics.invalid_frames.fetch_add(1, Ordering::Relaxed);
                        bail!("unexpected_frame_kind");
                    }
                }
            }
        }
    }
    Ok(())
}

pub async fn run_server(
    args: Args,
    metrics: Arc<Metrics>,
    metrics_listener: Option<TcpListener>,
    mut shutdown: watch::Receiver<bool>,
) -> Result<()> {
    let peer_cn_regex = match args.peer_cn_regex.as_deref() {
        Some(pattern) => Some(
            Regex::new(pattern)
                .with_context(|| format!("invalid --peer-cn-regex pattern: {pattern}"))?,
        ),
        None => None,
    };

    let (server_cfg, verifier) = build_server_config(
        &args.cert,
        &args.key,
        &args.ca,
        args.crl.clone(),
        args.peer_name.clone(),
        peer_cn_regex,
        args.alpn,
        Arc::clone(&metrics),
    )?;

    let remote_udp: SocketAddr = args
        .remote
        .parse()
        .with_context(|| format!("server --remote must be <ip:port>, got {}", args.remote))?;

    let tcp_listener = TcpListener::bind(args.listen)
        .await
        .with_context(|| format!("failed to bind server TLS listener on {}", args.listen))?;

    if let Some(ml) = metrics_listener {
        let m = Arc::clone(&metrics);
        let rx = shutdown.clone();
        tokio::spawn(crate::metrics::serve_metrics(ml, m, "server", rx));
    }

    let registry = Arc::new(Mutex::new(SessionRegistry::default()));
    spawn_crl_reload_tasks(
        args.crl.is_some(),
        Arc::clone(&verifier),
        Arc::clone(&registry),
        shutdown.clone(),
    );

    let acceptor = TlsAcceptor::from(server_cfg);
    let semaphore = Arc::new(Semaphore::new(args.max_sessions as usize));
    let max_per_device = args.effective_max_per_device();
    let queue_cap = args.queue as usize;
    let batch_packets = args.batch_packets as usize;

    loop {
        tokio::select! {
            biased;
            _ = shutdown.changed() => {
                if *shutdown.borrow() {
                    break;
                }
            }
            accepted = tcp_listener.accept() => {
                let (tcp_stream, _) = match accepted {
                    Ok(pair) => pair,
                    Err(_) => continue,
                };
                let Ok(permit) = Arc::clone(&semaphore).try_acquire_owned() else {
                    drop(tcp_stream);
                    continue;
                };
                tune_tcp_stream(&tcp_stream);
                let acceptor = acceptor.clone();
                let metrics = Arc::clone(&metrics);
                let registry = Arc::clone(&registry);
                let shutdown_rx = shutdown.clone();

                tokio::spawn(async move {
                    let _permit = permit;
                    let _ = handle_server_session(
                        tcp_stream,
                        acceptor,
                        remote_udp,
                        queue_cap,
                        batch_packets,
                        max_per_device,
                        metrics,
                        registry,
                        shutdown_rx,
                    )
                    .await;
                });
            }
        }
    }

    Ok(())
}

fn spawn_crl_reload_tasks(
    enabled: bool,
    verifier: Arc<ReloadableClientVerifier>,
    registry: Arc<Mutex<SessionRegistry>>,
    mut shutdown: watch::Receiver<bool>,
) {
    if !enabled {
        return;
    }
    tokio::spawn(async move {
        let mut ticker = tokio::time::interval(Duration::from_secs(2));
        ticker.set_missed_tick_behavior(tokio::time::MissedTickBehavior::Delay);
        let mut sighup =
            tokio::signal::unix::signal(tokio::signal::unix::SignalKind::hangup()).ok();
        loop {
            tokio::select! {
                _ = shutdown.changed() => {
                    if *shutdown.borrow() {
                        break;
                    }
                }
                _ = ticker.tick() => {
                    let _ = verifier.reload_crl(&registry);
                }
                _ = async {
                    match sighup.as_mut() {
                        Some(s) => s.recv().await,
                        None => std::future::pending::<Option<()>>().await,
                    }
                } => {
                    let _ = verifier.reload_crl(&registry);
                }
            }
        }
    });
}

#[allow(clippy::too_many_arguments)]
async fn handle_server_session(
    tcp_stream: TcpStream,
    acceptor: TlsAcceptor,
    remote_udp: SocketAddr,
    queue_cap: usize,
    batch_packets: usize,
    max_per_device: usize,
    metrics: Arc<Metrics>,
    registry: Arc<Mutex<SessionRegistry>>,
    mut shutdown: watch::Receiver<bool>,
) -> Result<()> {
    let mut tls_stream =
        match tokio::time::timeout(HANDSHAKE_TIMEOUT, acceptor.accept(tcp_stream)).await {
            Ok(Ok(s)) => s,
            Ok(Err(e)) => {
                metrics.tls_handshake_errors.fetch_add(1, Ordering::Relaxed);
                return Err(anyhow!("tls_accept_error: {e}"));
            }
            Err(_) => {
                metrics.tls_handshake_errors.fetch_add(1, Ordering::Relaxed);
                bail!("tls_accept_timeout");
            }
        };

    let (_, server_conn) = tls_stream.get_ref();
    let alpn = server_conn
        .alpn_protocol()
        .ok_or_else(|| anyhow!("missing_alpn"))?;
    let proto = ProtocolVersion::from_alpn(alpn)?;

    let leaf = server_conn
        .peer_certificates()
        .and_then(|c| c.first())
        .ok_or_else(|| anyhow!("missing_client_certificate"))?;
    let (serial, cn) = parse_leaf_identity(leaf)?;
    let device_key = if !cn.is_empty() {
        format!("{cn}:{}", hex_prefix(&serial))
    } else {
        hex_prefix(&serial)
    };

    let (session_id, mut session_cancel_rx) = registry
        .lock()
        .unwrap()
        .try_register(serial, device_key, max_per_device)
        .ok_or_else(|| anyhow!("per_device_session_limit_exceeded"))?;

    struct RegGuard {
        id: u64,
        registry: Arc<Mutex<SessionRegistry>>,
        metrics: Arc<Metrics>,
    }
    impl Drop for RegGuard {
        fn drop(&mut self) {
            self.registry.lock().unwrap().unregister(self.id);
            self.metrics.active_sessions.fetch_sub(1, Ordering::Relaxed);
        }
    }

    metrics.total_sessions.fetch_add(1, Ordering::Relaxed);
    metrics.active_sessions.fetch_add(1, Ordering::Relaxed);
    let _guard = RegGuard {
        id: session_id,
        registry,
        metrics: Arc::clone(&metrics),
    };

    tokio::time::timeout(
        HANDSHAKE_TIMEOUT,
        exchange_preamble(&mut tls_stream, proto.preamble()),
    )
    .await
    .context("preamble_timeout")??;

    let bind_addr: SocketAddr = if remote_udp.is_ipv4() {
        "0.0.0.0:0".parse().unwrap()
    } else {
        "[::]:0".parse().unwrap()
    };
    let udp = Arc::new(UdpSocket::bind(bind_addr).await?);
    tune_udp_socket(&udp);
    udp.connect(remote_udp).await?;

    let (tls_read, tls_write) = tokio::io::split(tls_stream);
    let (data_tx, data_rx) = mpsc::channel::<Bytes>(queue_cap);
    let (ctrl_tx, ctrl_rx) = mpsc::channel::<Frame>(64);
    let (cancel_tx, cancel_rx) = watch::channel(false);
    let epoch = Instant::now();

    let udp_for_read = Arc::clone(&udp);
    let metrics_udp = Arc::clone(&metrics);
    let mut udp_cancel = cancel_rx.clone();
    let udp_task = tokio::spawn(async move {
        let mut buf = vec![0u8; MAX_PAYLOAD_V2];
        loop {
            tokio::select! {
                biased;
                _ = udp_cancel.changed() => {
                    if *udp_cancel.borrow() {
                        break;
                    }
                }
                res = udp_for_read.recv(&mut buf) => {
                    match res {
                        Ok(n) if n > 0 => {
                            metrics_udp.udp_rx_packets.fetch_add(1, Ordering::Relaxed);
                            metrics_udp.udp_rx_bytes.fetch_add(n as u64, Ordering::Relaxed);
                            let pkt = Bytes::copy_from_slice(&buf[..n]);
                            if data_tx.try_send(pkt).is_err() {
                                metrics_udp.queue_drops.fetch_add(1, Ordering::Relaxed);
                            }
                        }
                        Ok(_) => continue,
                        Err(_) => break,
                    }
                }
            }
        }
    });

    let writer_task = tokio::spawn(run_tls_writer(
        tls_write,
        data_rx,
        ctrl_rx,
        proto.max_payload(),
        batch_packets,
        Arc::clone(&metrics),
        epoch,
        cancel_rx.clone(),
    ));

    let udp_for_write = Arc::clone(&udp);
    let metrics_tx = Arc::clone(&metrics);
    let reader_task = tokio::spawn(run_tls_reader(
        tls_read,
        ctrl_tx,
        proto.max_payload(),
        Arc::clone(&metrics),
        epoch,
        cancel_rx.clone(),
        move |pkt| {
            let u = Arc::clone(&udp_for_write);
            let m = Arc::clone(&metrics_tx);
            Box::pin(async move {
                let len = pkt.len();
                u.send(&pkt).await?;
                m.udp_tx_packets.fetch_add(1, Ordering::Relaxed);
                m.udp_tx_bytes.fetch_add(len as u64, Ordering::Relaxed);
                Ok(())
            })
        },
    ));

    let mut w_handle = writer_task;
    let mut r_handle = reader_task;
    let mut u_handle = udp_task;

    tokio::select! {
        _ = shutdown.changed() => {}
        _ = session_cancel_rx.changed() => {}
        _ = &mut w_handle => {}
        _ = &mut r_handle => {}
        _ = &mut u_handle => {}
    }

    let _ = cancel_tx.send(true);
    w_handle.abort();
    r_handle.abort();
    u_handle.abort();
    Ok(())
}

fn hex_prefix(bytes: &[u8]) -> String {
    let mut out = String::with_capacity(bytes.len() * 2);
    for b in bytes {
        use std::fmt::Write;
        let _ = write!(&mut out, "{b:02x}");
    }
    out
}

pub async fn run_client(
    args: Args,
    metrics: Arc<Metrics>,
    metrics_listener: Option<TcpListener>,
    mut shutdown: watch::Receiver<bool>,
) -> Result<()> {
    let (client_cfg, server_name) = build_client_config(
        &args.cert,
        &args.key,
        &args.ca,
        &args.remote,
        args.server_name.as_deref(),
        args.alpn,
    )?;

    // Validate --remote resolves syntactically before entering loop
    let _ = crate::tls::extract_host_from_remote(&args.remote)?;

    let udp = Arc::new(
        UdpSocket::bind(args.listen)
            .await
            .with_context(|| format!("failed to bind client UDP listener on {}", args.listen))?,
    );
    tune_udp_socket(&udp);

    if let Some(ml) = metrics_listener {
        let m = Arc::clone(&metrics);
        let rx = shutdown.clone();
        tokio::spawn(crate::metrics::serve_metrics(ml, m, "client", rx));
    }

    let fixed_peer = args.udp_peer;
    let active_peer: Arc<RwLock<Option<SocketAddr>>> = Arc::new(RwLock::new(fixed_peer));
    let current_tx: Arc<RwLock<Option<mpsc::Sender<Bytes>>>> = Arc::new(RwLock::new(None));

    // Persistent UDP reader task across TLS reconnects
    let udp_reader = Arc::clone(&udp);
    let peer_ref = Arc::clone(&active_peer);
    let tx_ref = Arc::clone(&current_tx);
    let metrics_udp = Arc::clone(&metrics);
    let mut udp_shutdown = shutdown.clone();

    tokio::spawn(async move {
        let mut buf = vec![0u8; MAX_PAYLOAD_V2];
        loop {
            tokio::select! {
                biased;
                _ = udp_shutdown.changed() => {
                    if *udp_shutdown.borrow() {
                        break;
                    }
                }
                res = udp_reader.recv_from(&mut buf) => {
                    let (n, src) = match res {
                        Ok(pair) => pair,
                        Err(_) => continue,
                    };
                    if n == 0 {
                        continue;
                    }
                    if fixed_peer.is_none() {
                        let mut guard = peer_ref.write().unwrap();
                        if *guard != Some(src) {
                            *guard = Some(src);
                        }
                    } else if fixed_peer != Some(src) {
                        continue;
                    }
                    metrics_udp.udp_rx_packets.fetch_add(1, Ordering::Relaxed);
                    metrics_udp.udp_rx_bytes.fetch_add(n as u64, Ordering::Relaxed);

                    let maybe_sender = tx_ref.read().unwrap().clone();
                    if let Some(sender) = maybe_sender {
                        let pkt = Bytes::copy_from_slice(&buf[..n]);
                        if sender.try_send(pkt).is_err() {
                            metrics_udp.queue_drops.fetch_add(1, Ordering::Relaxed);
                        }
                    } else {
                        metrics_udp.queue_drops.fetch_add(1, Ordering::Relaxed);
                    }
                }
            }
        }
    });

    let connector = TlsConnector::from(client_cfg);
    let queue_cap = args.queue as usize;
    let batch_packets = args.batch_packets as usize;
    let mut backoff = Duration::from_millis(250);

    loop {
        if *shutdown.borrow() {
            break;
        }

        let res = run_client_session(
            &args.remote,
            &connector,
            server_name.clone(),
            Arc::clone(&udp),
            Arc::clone(&active_peer),
            Arc::clone(&current_tx),
            queue_cap,
            batch_packets,
            Arc::clone(&metrics),
            shutdown.clone(),
        )
        .await;

        *current_tx.write().unwrap() = None;

        if *shutdown.borrow() {
            break;
        }

        if res.is_ok() {
            backoff = Duration::from_millis(250);
        } else {
            metrics.reconnects.fetch_add(1, Ordering::Relaxed);
        }

        tokio::select! {
            _ = shutdown.changed() => {
                if *shutdown.borrow() {
                    break;
                }
            }
            _ = tokio::time::sleep(backoff) => {}
        }
        backoff = (backoff * 2).min(Duration::from_secs(2));
    }

    Ok(())
}

#[allow(clippy::too_many_arguments)]
async fn run_client_session(
    remote: &str,
    connector: &TlsConnector,
    server_name: rustls_pki_types::ServerName<'static>,
    udp: Arc<UdpSocket>,
    active_peer: Arc<RwLock<Option<SocketAddr>>>,
    current_tx: Arc<RwLock<Option<mpsc::Sender<Bytes>>>>,
    queue_cap: usize,
    batch_packets: usize,
    metrics: Arc<Metrics>,
    mut shutdown: watch::Receiver<bool>,
) -> Result<()> {
    let tcp_stream = tokio::time::timeout(HANDSHAKE_TIMEOUT, TcpStream::connect(remote))
        .await
        .context("tcp_connect_timeout")?
        .context("tcp_connect_error")?;
    tune_tcp_stream(&tcp_stream);

    let mut tls_stream = match tokio::time::timeout(
        HANDSHAKE_TIMEOUT,
        connector.connect(server_name, tcp_stream),
    )
    .await
    {
        Ok(Ok(s)) => s,
        Ok(Err(e)) => {
            metrics.tls_handshake_errors.fetch_add(1, Ordering::Relaxed);
            return Err(anyhow!("tls_connect_error: {e}"));
        }
        Err(_) => {
            metrics.tls_handshake_errors.fetch_add(1, Ordering::Relaxed);
            bail!("tls_connect_timeout");
        }
    };

    let (_, client_conn) = tls_stream.get_ref();
    let alpn = client_conn
        .alpn_protocol()
        .ok_or_else(|| anyhow!("missing_alpn"))?;
    let proto = ProtocolVersion::from_alpn(alpn)?;

    tokio::time::timeout(
        HANDSHAKE_TIMEOUT,
        exchange_preamble(&mut tls_stream, proto.preamble()),
    )
    .await
    .context("preamble_timeout")??;

    struct ActiveGuard(Arc<Metrics>);
    impl Drop for ActiveGuard {
        fn drop(&mut self) {
            self.0.active_sessions.fetch_sub(1, Ordering::Relaxed);
        }
    }
    metrics.total_sessions.fetch_add(1, Ordering::Relaxed);
    metrics.active_sessions.fetch_add(1, Ordering::Relaxed);
    let _active_guard = ActiveGuard(Arc::clone(&metrics));

    let (tls_read, tls_write) = tokio::io::split(tls_stream);
    let (data_tx, data_rx) = mpsc::channel::<Bytes>(queue_cap);
    let (ctrl_tx, ctrl_rx) = mpsc::channel::<Frame>(64);
    let (cancel_tx, cancel_rx) = watch::channel(false);
    *current_tx.write().unwrap() = Some(data_tx);

    let epoch = Instant::now();
    let mut w_handle = tokio::spawn(run_tls_writer(
        tls_write,
        data_rx,
        ctrl_rx,
        proto.max_payload(),
        batch_packets,
        Arc::clone(&metrics),
        epoch,
        cancel_rx.clone(),
    ));

    let udp_for_write = Arc::clone(&udp);
    let peer_for_write = Arc::clone(&active_peer);
    let metrics_tx = Arc::clone(&metrics);
    let mut r_handle = tokio::spawn(run_tls_reader(
        tls_read,
        ctrl_tx,
        proto.max_payload(),
        Arc::clone(&metrics),
        epoch,
        cancel_rx,
        move |pkt| {
            let u = Arc::clone(&udp_for_write);
            let p = Arc::clone(&peer_for_write);
            let m = Arc::clone(&metrics_tx);
            Box::pin(async move {
                let target = *p.read().unwrap();
                if let Some(addr) = target {
                    let len = pkt.len();
                    u.send_to(&pkt, addr).await?;
                    m.udp_tx_packets.fetch_add(1, Ordering::Relaxed);
                    m.udp_tx_bytes.fetch_add(len as u64, Ordering::Relaxed);
                }
                Ok(())
            })
        },
    ));

    tokio::select! {
        _ = shutdown.changed() => {}
        _ = &mut w_handle => {}
        _ = &mut r_handle => {}
    }

    *current_tx.write().unwrap() = None;
    let _ = cancel_tx.send(true);
    w_handle.abort();
    r_handle.abort();
    Ok(())
}
