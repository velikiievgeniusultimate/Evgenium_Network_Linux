use crate::crypto::{derive_directional_key, CipherKind};
use crate::fec::xor_into;
use crate::wire::{WireHeader, KIND_DATA, WIRE_HDR_LEN};
use anyhow::{bail, Context, Result};
use serde::Serialize;
use std::collections::HashMap;
use std::net::{Ipv4Addr, SocketAddr};
use std::os::fd::AsRawFd;
use std::sync::Arc;
use std::time::{Duration, Instant};
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::{TcpListener, TcpStream, UdpSocket};

const BENCH_BUF_SIZE: usize = 64 * 1024;
const UDP_MAGIC: [u8; 2] = *b"EB";
const UDP_DATA: u8 = 1;
const UDP_FINISH: u8 = 2;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum BenchProto {
    Tcp,
    Udp,
}

impl BenchProto {
    pub fn parse(s: &str) -> Result<Self> {
        match s.trim().to_ascii_lowercase().as_str() {
            "tcp" => Ok(Self::Tcp),
            "udp" => Ok(Self::Udp),
            other => bail!("unsupported bench proto '{other}', expected tcp | udp"),
        }
    }
}

#[derive(Serialize)]
pub struct CpuBenchEntry {
    pub cipher: String,
    pub threads: usize,
    pub pkt_size: usize,
    pub fec_k: usize,
    pub elapsed_s: f64,
    pub packets: u64,
    pub mpps: f64,
    pub gbps: f64,
}

#[derive(Serialize)]
pub struct NetBenchReport {
    pub proto: String,
    pub direction: String,
    pub streams: usize,
    pub duration_s: f64,
    pub tx_bytes: u64,
    pub rx_bytes: u64,
    pub tx_mbps: f64,
    pub rx_mbps: f64,
    pub tx_pps: f64,
    pub rx_pps: f64,
    pub loss_pct: f64,
    pub tcp_retrans: u64,
}

pub fn run_cpu_bench(
    pkt_size: usize,
    threads: usize,
    duration_secs: u64,
    json_out: bool,
) -> Result<()> {
    let threads = threads.max(1);
    let dur = Duration::from_secs(duration_secs.max(1));
    let mut results = Vec::new();
    let psk = b"cpu-bench-secret-key-0123456789abcdef";
    let ip_a = Ipv4Addr::new(195, 209, 211, 163);
    let ip_b = Ipv4Addr::new(38, 180, 164, 67);
    let na = [1u8; 16];
    let nb = [2u8; 16];

    for (cipher, fec_k) in [
        (CipherKind::Aes128Gcm, 0usize),
        (CipherKind::Aes128Gcm, 8usize),
        (CipherKind::Aes256Gcm, 0usize),
        (CipherKind::ChaCha20Poly1305, 0usize),
    ] {
        let t0 = Instant::now();
        let mut handles = Vec::with_capacity(threads);
        for tid in 0..threads {
            let psk = psk.to_vec();
            handles.push(std::thread::spawn(move || -> u64 {
                let key = derive_directional_key(
                    &psk,
                    ip_a,
                    ip_b,
                    &na,
                    &nb,
                    0x100 + tid as u32,
                    0x200 + tid as u32,
                    cipher,
                )
                .unwrap();
                let payload = vec![0xA5u8; pkt_size];
                let mut work = Vec::with_capacity(pkt_size + 32);
                let mut parity = vec![0u8; pkt_size + 2];
                let mut aad = [0u8; WIRE_HDR_LEN];
                let mut seq = 0u64;
                let deadline = Instant::now() + dur;
                while Instant::now() < deadline {
                    for _ in 0..256 {
                        seq += 1;
                        WireHeader::new(KIND_DATA, 0, 0x100 + tid as u32, seq).encode(&mut aad);
                        work.clear();
                        work.extend_from_slice(&payload);
                        let _ = key.seal_append_tag(0x100 + tid as u32, seq, &aad, &mut work);
                        if fec_k > 0 {
                            xor_into(&mut parity[2..], &payload);
                        }
                    }
                }
                seq
            }));
        }
        let mut total_pkts = 0u64;
        for h in handles {
            total_pkts += h.join().unwrap_or(0);
        }
        let elapsed = t0.elapsed().as_secs_f64();
        let bits = (total_pkts as f64) * (pkt_size as f64) * 8.0;
        results.push(CpuBenchEntry {
            cipher: cipher.as_str().to_string(),
            threads,
            pkt_size,
            fec_k,
            elapsed_s: elapsed,
            packets: total_pkts,
            mpps: (total_pkts as f64) / elapsed / 1_000_000.0,
            gbps: bits / elapsed / 1_000_000_000.0,
        });
    }

    if json_out {
        println!("{}", serde_json::to_string_pretty(&results)?);
    } else {
        println!(
            "{:<18} {:>7} {:>6} {:>5} {:>10} {:>10}",
            "CIPHER", "THREADS", "PKT_B", "FEC_K", "MPPS", "GBPS"
        );
        for r in &results {
            println!(
                "{:<18} {:>7} {:>6} {:>5} {:>10.3} {:>10.2}",
                r.cipher, r.threads, r.pkt_size, r.fec_k, r.mpps, r.gbps
            );
        }
    }
    Ok(())
}

pub fn run_bench_server(listen: SocketAddr) -> Result<()> {
    let rt = tokio::runtime::Builder::new_multi_thread()
        .enable_all()
        .build()?;
    rt.block_on(async move {
        let tcp_listener = TcpListener::bind(listen)
            .await
            .with_context(|| format!("TCP bind {listen} failed"))?;
        let udp_sock = Arc::new(
            UdpSocket::bind(listen)
                .await
                .with_context(|| format!("UDP bind {listen} failed"))?,
        );
        eprintln!("bench server listening TCP+UDP on {listen}");

        let udp_task = tokio::spawn(run_udp_bench_server(Arc::clone(&udp_sock)));
        let tcp_task = tokio::spawn(run_tcp_bench_server(tcp_listener));

        tokio::select! {
            res = tcp_task => { let _ = res; }
            res = udp_task => { let _ = res; }
            _ = tokio::signal::ctrl_c() => {}
        }
        Ok(())
    })
}

async fn run_tcp_bench_server(listener: TcpListener) {
    loop {
        let Ok((mut stream, _)) = listener.accept().await else {
            break;
        };
        let _ = stream.set_nodelay(true);
        tokio::spawn(async move {
            let mut ctrl = [0u8; 8];
            if stream.read_exact(&mut ctrl).await.is_err() {
                return;
            }
            let dir = ctrl[0];
            if dir == 0 {
                let mut buf = vec![0u8; BENCH_BUF_SIZE];
                let mut total = 0u64;
                while let Ok(n) = stream.read(&mut buf).await {
                    if n == 0 {
                        break;
                    }
                    total += n as u64;
                }
                let _ = total;
            } else {
                let buf = vec![0x5Au8; BENCH_BUF_SIZE];
                while stream.write_all(&buf).await.is_ok() {}
            }
        });
    }
}

struct UdpSessionStats {
    first_rx: Option<Instant>,
    last_rx: Instant,
    pkts: u64,
    bytes: u64,
}

async fn run_udp_bench_server(sock: Arc<UdpSocket>) {
    let mut buf = vec![0u8; 4096];
    let mut sessions: HashMap<u32, UdpSessionStats> = HashMap::new();
    while let Ok((n, peer)) = sock.recv_from(&mut buf).await {
        if n < 16 || buf[0..2] != UDP_MAGIC {
            continue;
        }
        let kind = buf[2];
        let run_id = u32::from_be_bytes(buf[4..8].try_into().unwrap());
        let now = Instant::now();

        if kind == UDP_DATA {
            let entry = sessions.entry(run_id).or_insert(UdpSessionStats {
                first_rx: Some(now),
                last_rx: now,
                pkts: 0,
                bytes: 0,
            });
            if entry.first_rx.is_none() {
                entry.first_rx = Some(now);
            }
            entry.last_rx = now;
            entry.pkts += 1;
            entry.bytes += n as u64;
        } else if kind == UDP_FINISH {
            let st = sessions.remove(&run_id).unwrap_or(UdpSessionStats {
                first_rx: None,
                last_rx: now,
                pkts: 0,
                bytes: 0,
            });
            let elapsed_ns = st
                .first_rx
                .map(|f| st.last_rx.saturating_duration_since(f).as_nanos() as u64)
                .unwrap_or(0);
            let mut reply = [0u8; 24];
            reply[0..8].copy_from_slice(&st.pkts.to_be_bytes());
            reply[8..16].copy_from_slice(&st.bytes.to_be_bytes());
            reply[16..24].copy_from_slice(&elapsed_ns.to_be_bytes());
            let _ = sock.send_to(&reply, peer).await;
        }
    }
}

#[allow(clippy::too_many_arguments)]
pub fn run_bench_client(
    remote: SocketAddr,
    proto: BenchProto,
    streams: usize,
    duration_secs: u64,
    reverse: bool,
    congestion: Option<&str>,
    rate_mbps: u64,
    pkt_size: usize,
    json_out: bool,
) -> Result<NetBenchReport> {
    let rt = tokio::runtime::Builder::new_multi_thread()
        .enable_all()
        .build()?;
    let report = rt.block_on(async move {
        match proto {
            BenchProto::Tcp => {
                run_tcp_bench_client(
                    remote,
                    streams.max(1),
                    duration_secs.max(1),
                    reverse,
                    congestion,
                )
                .await
            }
            BenchProto::Udp => {
                run_udp_bench_client(
                    remote,
                    streams.max(1),
                    duration_secs.max(1),
                    rate_mbps,
                    pkt_size.clamp(64, 1440),
                )
                .await
            }
        }
    })?;

    if json_out {
        println!("{}", serde_json::to_string_pretty(&report)?);
    } else {
        println!(
            "bench {} dir={} streams={} dur={:.2}s tx={:.2} Mbps rx={:.2} Mbps loss={:.2}% retrans={}",
            report.proto,
            report.direction,
            report.streams,
            report.duration_s,
            report.tx_mbps,
            report.rx_mbps,
            report.loss_pct,
            report.tcp_retrans
        );
    }
    Ok(report)
}

async fn run_tcp_bench_client(
    remote: SocketAddr,
    streams: usize,
    duration_secs: u64,
    reverse: bool,
    congestion: Option<&str>,
) -> Result<NetBenchReport> {
    let dur = Duration::from_secs(duration_secs);
    let t0 = Instant::now();
    let cc_owned = congestion.map(|s| s.to_string());
    let mut handles = Vec::with_capacity(streams);

    for _ in 0..streams {
        let cc = cc_owned.clone();
        handles.push(tokio::spawn(async move {
            let mut stream = TcpStream::connect(remote).await?;
            let _ = stream.set_nodelay(true);
            if let Some(ref cc_name) = cc {
                set_tcp_congestion(stream.as_raw_fd(), cc_name);
            }
            let mut ctrl = [0u8; 8];
            ctrl[0] = if reverse { 1 } else { 0 };
            stream.write_all(&ctrl).await?;

            let mut total = 0u64;
            let deadline = Instant::now() + dur;
            if reverse {
                let mut buf = vec![0u8; BENCH_BUF_SIZE];
                while Instant::now() < deadline {
                    match tokio::time::timeout(Duration::from_millis(200), stream.read(&mut buf))
                        .await
                    {
                        Ok(Ok(0)) => break,
                        Ok(Ok(n)) => total += n as u64,
                        Ok(Err(_)) => break,
                        Err(_) => {}
                    }
                }
            } else {
                let buf = vec![0x33u8; BENCH_BUF_SIZE];
                while Instant::now() < deadline {
                    match stream.write(&buf).await {
                        Ok(0) => break,
                        Ok(n) => total += n as u64,
                        Err(_) => break,
                    }
                }
                let _ = stream.shutdown().await;
            }
            let retrans = get_tcp_retransmits(stream.as_raw_fd());
            Ok::<(u64, u64), anyhow::Error>((total, retrans))
        }));
    }

    let mut total_bytes = 0u64;
    let mut total_retrans = 0u64;
    for h in handles {
        let (b, r) = h.await??;
        total_bytes += b;
        total_retrans += r;
    }
    let elapsed = t0.elapsed().as_secs_f64().max(0.001);
    let mbps = (total_bytes as f64) * 8.0 / elapsed / 1_000_000.0;

    Ok(NetBenchReport {
        proto: "tcp".to_string(),
        direction: if reverse { "reverse" } else { "forward" }.to_string(),
        streams,
        duration_s: elapsed,
        tx_bytes: if reverse { 0 } else { total_bytes },
        rx_bytes: if reverse { total_bytes } else { 0 },
        tx_mbps: mbps,
        rx_mbps: mbps,
        tx_pps: 0.0,
        rx_pps: 0.0,
        loss_pct: 0.0,
        tcp_retrans: total_retrans,
    })
}

async fn run_udp_bench_client(
    remote: SocketAddr,
    streams: usize,
    duration_secs: u64,
    rate_mbps: u64,
    pkt_size: usize,
) -> Result<NetBenchReport> {
    let run_id: u32 =
        ((std::process::id() & 0xFFFF) << 16) | (Instant::now().elapsed().subsec_nanos() & 0xFFFF);
    let dur = Duration::from_secs(duration_secs);
    let t0 = Instant::now();
    let per_stream_bps = if rate_mbps > 0 {
        Some((rate_mbps * 1_000_000) / (streams as u64 * 8))
    } else {
        None
    };

    let mut handles = Vec::with_capacity(streams);
    for s_idx in 0..streams {
        handles.push(tokio::spawn(async move {
            let sock = UdpSocket::bind("0.0.0.0:0").await?;
            sock.connect(remote).await?;
            let mut pkt = vec![0x42u8; pkt_size];
            pkt[0..2].copy_from_slice(&UDP_MAGIC);
            pkt[2] = UDP_DATA;
            pkt[3] = s_idx as u8;
            pkt[4..8].copy_from_slice(&run_id.to_be_bytes());

            let start = Instant::now();
            let deadline = start + dur;
            let mut seq = 0u64;
            let mut bytes = 0u64;
            while Instant::now() < deadline {
                pkt[8..16].copy_from_slice(&seq.to_be_bytes());
                if sock.send(&pkt).await.is_ok() {
                    seq += 1;
                    bytes += pkt_size as u64;
                }
                if let Some(bps) = per_stream_bps {
                    let expected_ns = (bytes as u128 * 1_000_000_000u128) / (bps.max(1) as u128);
                    let elapsed_ns = start.elapsed().as_nanos();
                    if expected_ns > elapsed_ns + 500_000 {
                        tokio::time::sleep(Duration::from_nanos((expected_ns - elapsed_ns) as u64))
                            .await;
                    }
                }
            }
            Ok::<(u64, u64), anyhow::Error>((seq, bytes))
        }));
    }

    let mut tx_pkts = 0u64;
    let mut tx_bytes = 0u64;
    for h in handles {
        let (p, b) = h.await??;
        tx_pkts += p;
        tx_bytes += b;
    }
    let elapsed = t0.elapsed().as_secs_f64().max(0.001);

    // Query server for received count
    let ctrl = UdpSocket::bind("0.0.0.0:0").await?;
    ctrl.connect(remote).await?;
    let mut fin = [0u8; 16];
    fin[0..2].copy_from_slice(&UDP_MAGIC);
    fin[2] = UDP_FINISH;
    fin[4..8].copy_from_slice(&run_id.to_be_bytes());

    let mut rx_pkts = 0u64;
    let mut rx_bytes = 0u64;
    let mut srv_ns = 0u64;
    for _ in 0..5 {
        let _ = ctrl.send(&fin).await;
        let mut rbuf = [0u8; 24];
        if let Ok(Ok(24)) =
            tokio::time::timeout(Duration::from_millis(400), ctrl.recv(&mut rbuf)).await
        {
            rx_pkts = u64::from_be_bytes(rbuf[0..8].try_into().unwrap());
            rx_bytes = u64::from_be_bytes(rbuf[8..16].try_into().unwrap());
            srv_ns = u64::from_be_bytes(rbuf[16..24].try_into().unwrap());
            break;
        }
    }

    let rx_elapsed = if srv_ns > 0 {
        (srv_ns as f64 / 1_000_000_000.0).max(0.001)
    } else {
        elapsed
    };
    let loss_pct = if tx_pkts == 0 {
        0.0
    } else {
        (tx_pkts.saturating_sub(rx_pkts) as f64) * 100.0 / (tx_pkts as f64)
    };

    Ok(NetBenchReport {
        proto: "udp".to_string(),
        direction: "forward".to_string(),
        streams,
        duration_s: elapsed,
        tx_bytes,
        rx_bytes,
        tx_mbps: (tx_bytes as f64) * 8.0 / elapsed / 1_000_000.0,
        rx_mbps: (rx_bytes as f64) * 8.0 / rx_elapsed / 1_000_000.0,
        tx_pps: (tx_pkts as f64) / elapsed,
        rx_pps: (rx_pkts as f64) / rx_elapsed,
        loss_pct,
        tcp_retrans: 0,
    })
}

fn set_tcp_congestion(fd: libc::c_int, algo: &str) {
    const TCP_CONGESTION: libc::c_int = 13;
    let bytes = algo.as_bytes();
    unsafe {
        libc::setsockopt(
            fd,
            libc::IPPROTO_TCP,
            TCP_CONGESTION,
            bytes.as_ptr().cast(),
            bytes.len() as libc::socklen_t,
        );
    }
}

fn get_tcp_retransmits(fd: libc::c_int) -> u64 {
    let mut info: libc::tcp_info = unsafe { std::mem::zeroed() };
    let mut len = std::mem::size_of::<libc::tcp_info>() as libc::socklen_t;
    let rc = unsafe {
        libc::getsockopt(
            fd,
            libc::IPPROTO_TCP,
            libc::TCP_INFO,
            (&mut info as *mut libc::tcp_info).cast(),
            &mut len,
        )
    };
    if rc == 0 {
        info.tcpi_total_retrans as u64
    } else {
        0
    }
}
