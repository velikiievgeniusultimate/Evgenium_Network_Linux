use crate::carrier::{CarrierSocket, TransportMode, MAX_BATCH};
use crate::crypto::{
    derive_directional_key, parse_psk, random_base_epoch, random_bytes, sign_control,
    verify_control, CipherKind, DirectionalKey, ReplayWindow, AEAD_TAG_LEN, CONTROL_HMAC_LEN,
};
use crate::fec::{FecDecoder, FecEncoder};
use crate::stats::{spawn_metrics_server, LinkStats};
use crate::tun::{open_tun_queues, TunConfig, TunQueue};
use crate::wire::{
    ipv4_flow_hash, valid_ipv4_packet, WireHeader, KIND_DATA, KIND_FEC, KIND_HELLO, KIND_HELLO_ACK,
    KIND_KEEPALIVE, SEQ_TAG_CONTROL, SEQ_TAG_FEC, SEQ_TAG_KEEPALIVE, WIRE_HDR_LEN,
};
use anyhow::{bail, Result};
use std::collections::{BTreeMap, VecDeque};
use std::net::Ipv4Addr;
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex, RwLock};
use std::time::{Duration, Instant};

const MAX_SHARDS: usize = 16;
const HELLO_BODY_LEN: usize = 40; // [sender_nonce:16][peer_epoch:4][peer_nonce:16][cipher:1][fec_k:1][rsv:2]
const HELLO_TOTAL_LEN: usize = WIRE_HDR_LEN + HELLO_BODY_LEN + CONTROL_HMAC_LEN;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum StripeMode {
    PerFlow,
    PerPacket,
}

impl StripeMode {
    pub fn parse(s: &str) -> Result<Self> {
        match s.trim().to_ascii_lowercase().as_str() {
            "per-flow" | "flow" => Ok(Self::PerFlow),
            "per-packet" | "packet" => Ok(Self::PerPacket),
            other => bail!("unsupported stripe mode '{other}', expected per-flow | per-packet"),
        }
    }
}

pub struct TunnelConfig {
    pub transport: TransportMode,
    pub local_ip: Ipv4Addr,
    pub peer_ip: Ipv4Addr,
    pub protocols: Vec<u8>,
    pub fec_proto: Option<u8>,
    pub udp_local_base_port: u16,
    pub udp_peer_base_port: u16,
    pub tun_name: String,
    pub netns: Option<String>,
    pub tun_cidr: Option<(Ipv4Addr, u8)>,
    pub mtu: u16,
    pub txqueuelen: i32,
    pub queues: usize,
    pub socket_buf_mb: usize,
    pub stripe: StripeMode,
    pub reorder_window_ms: u64,
    pub fec_k: usize,
    pub fec_flush_ms: u64,
    pub cipher: CipherKind,
    pub psk: String,
    pub stats_file: Option<PathBuf>,
    pub metrics_addr: Option<String>,
    pub duration_secs: Option<u64>,
}

struct ActiveKeys {
    peer_base_epoch: u32,
    tx_key: DirectionalKey,
    rx_key: DirectionalKey,
}

struct HandshakeState {
    peer_epoch: Option<u32>,
    peer_nonce: Option<[u8; 16]>,
    retired: VecDeque<(u32, [u8; 16])>,
    ctrl_seq: u64,
    established: bool,
}

struct ReorderBuffer {
    window: Duration,
    next_seq: Option<u64>,
    pending: BTreeMap<u64, (Instant, Vec<u8>)>,
}

impl ReorderBuffer {
    fn new(window_ms: u64) -> Self {
        Self {
            window: Duration::from_millis(window_ms),
            next_seq: None,
            pending: BTreeMap::new(),
        }
    }

    fn reset(&mut self) {
        self.next_seq = None;
        self.pending.clear();
    }

    fn push_and_drain<F: FnMut(&[u8])>(
        &mut self,
        seq: u64,
        pkt: Vec<u8>,
        now: Instant,
        stats: &LinkStats,
        mut deliver: F,
    ) {
        if self.window.is_zero() {
            deliver(&pkt);
            return;
        }
        let expected = match self.next_seq {
            None => {
                self.next_seq = Some(seq + 1);
                deliver(&pkt);
                return;
            }
            Some(e) => e,
        };
        if seq <= expected {
            if seq == expected {
                self.next_seq = Some(seq + 1);
            }
            deliver(&pkt);
            self.drain_ready(now, &mut deliver);
        } else {
            stats.reordered.fetch_add(1, Ordering::Relaxed);
            if self.pending.len() >= 512 {
                if let Some((&oldest_seq, _)) = self.pending.iter().next() {
                    if let Some((_, old_pkt)) = self.pending.remove(&oldest_seq) {
                        deliver(&old_pkt);
                        self.next_seq = Some(oldest_seq + 1);
                    }
                }
            }
            self.pending.insert(seq, (now, pkt));
            self.drain_ready(now, &mut deliver);
        }
    }

    fn drain_ready<F: FnMut(&[u8])>(&mut self, now: Instant, mut deliver: F) {
        loop {
            let expected = self.next_seq.unwrap_or(1);
            if let Some((_, pkt)) = self.pending.remove(&expected) {
                deliver(&pkt);
                self.next_seq = Some(expected + 1);
                continue;
            }
            let expired = self
                .pending
                .iter()
                .next()
                .map(|(&s, (ts, _))| (s, now.duration_since(*ts) >= self.window));
            if let Some((oldest_seq, true)) = expired {
                if let Some((_, pkt)) = self.pending.remove(&oldest_seq) {
                    deliver(&pkt);
                    self.next_seq = Some(oldest_seq + 1);
                    continue;
                }
            }
            break;
        }
    }
}

struct RxShard {
    epoch_id: u32,
    data_replay: ReplayWindow,
    fec_replay: ReplayWindow,
    fec_dec: FecDecoder,
    reorder: ReorderBuffer,
}

impl RxShard {
    fn new(fec_k: usize, mtu: usize, reorder_window_ms: u64) -> Self {
        Self {
            epoch_id: 0,
            data_replay: ReplayWindow::new(),
            fec_replay: ReplayWindow::new(),
            fec_dec: FecDecoder::new(fec_k, mtu),
            reorder: ReorderBuffer::new(reorder_window_ms),
        }
    }

    fn reset_for_epoch(&mut self, epoch_id: u32) {
        self.epoch_id = epoch_id;
        self.data_replay.reset();
        self.fec_replay.reset();
        self.fec_dec.reset();
        self.reorder.reset();
    }
}

struct SharedSession {
    local_ip: Ipv4Addr,
    peer_ip: Ipv4Addr,
    psk: Vec<u8>,
    cipher: CipherKind,
    fec_k: usize,
    mtu: usize,
    local_base_epoch: u32,
    local_nonce: [u8; 16],
    active: RwLock<Option<Arc<ActiveKeys>>>,
    handshake: Mutex<HandshakeState>,
    rx_shards: Vec<Mutex<RxShard>>,
    stats: Arc<LinkStats>,
}

impl SharedSession {
    fn new(cfg: &TunnelConfig, psk: Vec<u8>, stats: Arc<LinkStats>) -> Result<Arc<Self>> {
        let local_base_epoch = random_base_epoch()?;
        let mut local_nonce = [0u8; 16];
        random_bytes(&mut local_nonce)?;
        let rx_shards = (0..MAX_SHARDS)
            .map(|_| {
                Mutex::new(RxShard::new(
                    cfg.fec_k,
                    cfg.mtu as usize,
                    cfg.reorder_window_ms,
                ))
            })
            .collect();
        Ok(Arc::new(Self {
            local_ip: cfg.local_ip,
            peer_ip: cfg.peer_ip,
            psk,
            cipher: cfg.cipher,
            fec_k: cfg.fec_k,
            mtu: cfg.mtu as usize,
            local_base_epoch,
            local_nonce,
            active: RwLock::new(None),
            handshake: Mutex::new(HandshakeState {
                peer_epoch: None,
                peer_nonce: None,
                retired: VecDeque::with_capacity(64),
                ctrl_seq: 0,
                established: false,
            }),
            rx_shards,
            stats,
        }))
    }

    fn build_hello_packet(&self, kind: u8) -> Vec<u8> {
        let (peer_ep, peer_nc) = {
            let hs = self.handshake.lock().unwrap();
            (
                hs.peer_epoch.unwrap_or(0),
                hs.peer_nonce.unwrap_or([0u8; 16]),
            )
        };
        self.build_control_packet(kind, peer_ep, peer_nc)
    }

    fn build_control_packet(&self, kind: u8, peer_ep: u32, peer_nc: [u8; 16]) -> Vec<u8> {
        let seq = {
            let mut hs = self.handshake.lock().unwrap();
            hs.ctrl_seq += 1;
            SEQ_TAG_CONTROL | hs.ctrl_seq
        };

        let mut buf = vec![0u8; HELLO_TOTAL_LEN];
        WireHeader::new(kind, 0, self.local_base_epoch, seq).encode(&mut buf[..WIRE_HDR_LEN]);
        let body = &mut buf[WIRE_HDR_LEN..WIRE_HDR_LEN + HELLO_BODY_LEN];
        body[0..16].copy_from_slice(&self.local_nonce);
        body[16..20].copy_from_slice(&peer_ep.to_be_bytes());
        body[20..36].copy_from_slice(&peer_nc);
        body[36] = self.cipher as u8;
        body[37] = self.fec_k as u8;
        body[38..40].copy_from_slice(&[0, 0]);

        let tag = sign_control(
            &self.psk,
            self.local_ip,
            self.peer_ip,
            &buf[..WIRE_HDR_LEN + HELLO_BODY_LEN],
        );
        buf[WIRE_HDR_LEN + HELLO_BODY_LEN..].copy_from_slice(&tag);
        buf
    }

    fn handle_control_packet(&self, hdr: WireHeader, payload: &[u8], ctrl_carrier: &CarrierSocket) {
        if payload.len() != HELLO_TOTAL_LEN {
            return;
        }
        let (signed_part, tag) = payload.split_at(WIRE_HDR_LEN + HELLO_BODY_LEN);
        if !verify_control(&self.psk, self.peer_ip, self.local_ip, signed_part, tag) {
            self.stats.aead_err.fetch_add(1, Ordering::Relaxed);
            return;
        }
        let body = &signed_part[WIRE_HDR_LEN..];
        let mut sender_nonce = [0u8; 16];
        sender_nonce.copy_from_slice(&body[0..16]);
        let peer_epoch_seen = u32::from_be_bytes([body[16], body[17], body[18], body[19]]);
        let mut peer_nonce_seen = [0u8; 16];
        peer_nonce_seen.copy_from_slice(&body[20..36]);
        let sender_epoch = hdr.epoch_id & 0xFFFF_FFF0;
        if sender_epoch == 0 {
            return;
        }

        let mut need_ack = hdr.kind() == KIND_HELLO;
        let mut challenge_peer: Option<(u32, [u8; 16])> = None;
        let mut new_session = false;
        let mut became_established = false;
        let echoes_us =
            peer_epoch_seen == self.local_base_epoch && peer_nonce_seen == self.local_nonce;

        {
            let mut hs = self.handshake.lock().unwrap();
            if hs.retired.contains(&(sender_epoch, sender_nonce)) {
                return;
            }
            let same_peer =
                hs.peer_epoch == Some(sender_epoch) && hs.peer_nonce == Some(sender_nonce);
            if !same_peer {
                if hs.established && !(hdr.kind() == KIND_HELLO_ACK && echoes_us) {
                    // Established session: do NOT reset rx_shards or overwrite active keys on an
                    // unverified/replayed HELLO; reply with HELLO_ACK + fresh HELLO challenge and
                    // transition only once peer proves liveness by echoing our local_nonce.
                    challenge_peer = Some((sender_epoch, sender_nonce));
                    need_ack = false;
                } else {
                    if let (Some(old_ep), Some(old_nc)) = (hs.peer_epoch, hs.peer_nonce) {
                        if hs.retired.len() >= 64 {
                            hs.retired.pop_front();
                        }
                        hs.retired.push_back((old_ep, old_nc));
                    }
                    hs.peer_epoch = Some(sender_epoch);
                    hs.peer_nonce = Some(sender_nonce);
                    hs.established = echoes_us;
                    became_established = echoes_us;
                    new_session = true;
                    need_ack = true;
                }
            } else if echoes_us {
                if !hs.established {
                    hs.established = true;
                    became_established = true;
                }
            } else if hdr.kind() == KIND_HELLO_ACK {
                need_ack = true;
            }
        }

        if new_session {
            if let (Ok(tx_key), Ok(rx_key)) = (
                derive_directional_key(
                    &self.psk,
                    self.local_ip,
                    self.peer_ip,
                    &self.local_nonce,
                    &sender_nonce,
                    self.local_base_epoch,
                    sender_epoch,
                    self.cipher,
                ),
                derive_directional_key(
                    &self.psk,
                    self.peer_ip,
                    self.local_ip,
                    &sender_nonce,
                    &self.local_nonce,
                    sender_epoch,
                    self.local_base_epoch,
                    self.cipher,
                ),
            ) {
                for (q, shard_mu) in self.rx_shards.iter().enumerate() {
                    let mut shard = shard_mu.lock().unwrap();
                    shard.reset_for_epoch(sender_epoch | (q as u32));
                }
                let keys = Arc::new(ActiveKeys {
                    peer_base_epoch: sender_epoch,
                    tx_key,
                    rx_key,
                });
                *self.active.write().unwrap() = Some(keys);
                self.stats.handshakes.fetch_add(1, Ordering::Relaxed);
            }
        }

        if became_established {
            self.stats.peer_ready.store(true, Ordering::Relaxed);
        }

        if let Some((ch_ep, ch_nc)) = challenge_peer {
            let ack = self.build_control_packet(KIND_HELLO_ACK, ch_ep, ch_nc);
            let _ = ctrl_carrier.send_one(&ack);
            let hello = self.build_control_packet(KIND_HELLO, ch_ep, ch_nc);
            let _ = ctrl_carrier.send_one(&hello);
        } else if need_ack {
            let ack = self.build_hello_packet(KIND_HELLO_ACK);
            let _ = ctrl_carrier.send_one(&ack);
        }
    }
}

pub fn run_tunnel(cfg: TunnelConfig) -> Result<()> {
    if cfg.protocols.is_empty() {
        bail!("at least one protocol must be configured");
    }
    let psk = parse_psk(&cfg.psk)?;
    let tun_queues = open_tun_queues(&TunConfig {
        name: &cfg.tun_name,
        netns: cfg.netns.as_deref(),
        queues: cfg.queues,
        mtu: cfg.mtu,
        txqueuelen: cfg.txqueuelen,
        cidr: cfg.tun_cidr,
    })?;
    let tun_queues: Vec<Arc<TunQueue>> = tun_queues.into_iter().map(Arc::new).collect();

    // Open carrier sockets in root netns AFTER TUN opened in target netns
    let mut all_protos = cfg.protocols.clone();
    let fec_proto_idx = if let Some(fp) = cfg.fec_proto {
        if let Some(pos) = all_protos.iter().position(|&p| p == fp) {
            pos
        } else {
            all_protos.push(fp);
            all_protos.len() - 1
        }
    } else {
        all_protos.len() - 1
    };
    let num_data_protos = cfg.protocols.len();

    let mut carriers = Vec::with_capacity(all_protos.len());
    for (idx, &proto) in all_protos.iter().enumerate() {
        let sock = match cfg.transport {
            TransportMode::Raw => {
                CarrierSocket::open_raw(proto, cfg.local_ip, cfg.peer_ip, cfg.socket_buf_mb)?
            }
            TransportMode::Udp => CarrierSocket::open_udp(
                proto,
                cfg.local_ip,
                cfg.udp_local_base_port + idx as u16,
                cfg.peer_ip,
                cfg.udp_peer_base_port + idx as u16,
                cfg.socket_buf_mb,
            )?,
        };
        carriers.push(Arc::new(sock));
    }

    eprintln!(
        "evgenium-link-rs tunnel started: mode={:?} local={} peer={} protos={:?} fec_k={} fec_proto={} queues={} mtu={} stripe={:?} rcvbuf={} sndbuf={}",
        cfg.transport,
        cfg.local_ip,
        cfg.peer_ip,
        cfg.protocols,
        cfg.fec_k,
        all_protos[fec_proto_idx],
        tun_queues.len(),
        cfg.mtu,
        cfg.stripe,
        carriers[0].actual_rcvbuf,
        carriers[0].actual_sndbuf,
    );

    let stats = LinkStats::new(&all_protos);
    let session = SharedSession::new(&cfg, psk, Arc::clone(&stats))?;
    let shutdown = Arc::new(AtomicBool::new(false));
    install_sig_handlers(Arc::clone(&shutdown));

    let metrics_handle = if let Some(ref addr) = cfg.metrics_addr {
        Some(spawn_metrics_server(
            addr,
            Arc::clone(&stats),
            Arc::clone(&shutdown),
        )?)
    } else {
        None
    };

    // Spawn RX threads (one per carrier socket)
    let mut handles = Vec::new();
    for (proto_idx, carrier) in carriers.iter().enumerate() {
        let carrier = Arc::clone(carrier);
        let ctrl_carrier = Arc::clone(&carriers[0]);
        let session = Arc::clone(&session);
        let tun_q = Arc::clone(&tun_queues[proto_idx % tun_queues.len()]);
        let shutdown = Arc::clone(&shutdown);
        handles.push(std::thread::spawn(move || {
            rx_worker_loop(proto_idx, carrier, ctrl_carrier, session, tun_q, shutdown);
        }));
    }

    // Spawn TX threads (one per TUN queue)
    for (q_idx, tun_q) in tun_queues.iter().enumerate() {
        let tun_q = Arc::clone(tun_q);
        let carriers_tx: Vec<Arc<CarrierSocket>> = carriers.iter().map(Arc::clone).collect();
        let session = Arc::clone(&session);
        let shutdown = Arc::clone(&shutdown);
        let stripe = cfg.stripe;
        let mtu = cfg.mtu as usize;
        let fec_k = cfg.fec_k;
        let fec_flush_ms = cfg.fec_flush_ms;
        handles.push(std::thread::spawn(move || {
            tx_worker_loop(
                q_idx,
                tun_q,
                carriers_tx,
                num_data_protos,
                fec_proto_idx,
                session,
                stripe,
                mtu,
                fec_k,
                fec_flush_ms,
                shutdown,
            );
        }));
    }

    // Control / handshake / keepalive / stats-writer loop
    let start = Instant::now();
    let mut keepalive_seq: u64 = 0;
    let mut last_stats_write = Instant::now() - Duration::from_secs(1);
    while !shutdown.load(Ordering::Relaxed) {
        if let Some(secs) = cfg.duration_secs {
            if start.elapsed() >= Duration::from_secs(secs) {
                shutdown.store(true, Ordering::Relaxed);
                break;
            }
        }

        let established = { session.handshake.lock().unwrap().established };
        if !established {
            let hello = session.build_hello_packet(KIND_HELLO);
            let _ = carriers[0].send_one(&hello);
        } else if let Some(keys) = session.active.read().unwrap().as_ref().map(Arc::clone) {
            keepalive_seq += 1;
            let seq = SEQ_TAG_KEEPALIVE | keepalive_seq;
            let mut pkt = Vec::with_capacity(WIRE_HDR_LEN + AEAD_TAG_LEN);
            pkt.resize(WIRE_HDR_LEN, 0);
            WireHeader::new(KIND_KEEPALIVE, 0, session.local_base_epoch, seq).encode(&mut pkt);
            if keys
                .tx_key
                .seal_frame_in_place(session.local_base_epoch, seq, WIRE_HDR_LEN, &mut pkt)
                .is_ok()
            {
                let _ = carriers[0].send_one(&pkt);
            }
        }

        if let Some(ref path) = cfg.stats_file {
            if last_stats_write.elapsed() >= Duration::from_millis(500) {
                let _ = stats.write_stats_file(path);
                last_stats_write = Instant::now();
            }
        }

        std::thread::sleep(Duration::from_millis(250));
    }

    for h in handles {
        let _ = h.join();
    }
    if let Some(h) = metrics_handle {
        let _ = h.join();
    }
    if let Some(ref path) = cfg.stats_file {
        let _ = stats.write_stats_file(path);
    }
    let final_snap = stats.snapshot();
    eprintln!(
        "evgenium-link-rs stopped: tx_pkts={} tx_bytes={} rx_pkts={} rx_bytes={} loss={} fec_recovered={} aead_err={} replay_drop={} send_err={}",
        final_snap.tx_pkts,
        final_snap.tx_bytes,
        final_snap.rx_pkts,
        final_snap.rx_bytes,
        final_snap.loss,
        final_snap.fec_recovered,
        final_snap.aead_err,
        final_snap.replay_drop,
        final_snap.send_err
    );
    Ok(())
}

#[allow(clippy::too_many_arguments)]
fn tx_worker_loop(
    q_idx: usize,
    tun_q: Arc<TunQueue>,
    carriers: Vec<Arc<CarrierSocket>>,
    num_data_protos: usize,
    fec_proto_idx: usize,
    session: Arc<SharedSession>,
    stripe: StripeMode,
    mtu: usize,
    fec_k: usize,
    fec_flush_ms: u64,
    shutdown: Arc<AtomicBool>,
) {
    let epoch_q = session.local_base_epoch | ((q_idx as u32) & 0x0F);
    let mut data_seq: u64 = 0;
    let mut fec_seq: u64 = 0;
    let mut rr_idx: usize = q_idx;
    let mut fec_enc = FecEncoder::new(fec_k, Duration::from_millis(fec_flush_ms.max(1)));
    let mut read_buf = vec![0u8; mtu + 64];
    let mut proto_batches: Vec<Vec<Vec<u8>>> = (0..carriers.len())
        .map(|_| Vec::with_capacity(MAX_BATCH))
        .collect();
    let mut fec_batch: Vec<Vec<u8>> = Vec::with_capacity(MAX_BATCH);

    while !shutdown.load(Ordering::Relaxed) {
        let timeout_ms = if fec_enc.has_pending() { 1 } else { 50 };
        let mut pfd = libc::pollfd {
            fd: tun_q.as_raw_fd(),
            events: libc::POLLIN,
            revents: 0,
        };
        let _ = unsafe { libc::poll(&mut pfd, 1, timeout_ms) };

        let now = Instant::now();
        let active_opt = session.active.read().unwrap().as_ref().map(Arc::clone);

        let mut packets_read = 0usize;
        while packets_read < MAX_BATCH {
            match tun_q.read(&mut read_buf) {
                Ok(n) if n > 0 => {
                    packets_read += 1;
                    let pkt = &read_buf[..n];
                    if !valid_ipv4_packet(pkt, mtu) {
                        session.stats.non_ipv4_drop.fetch_add(1, Ordering::Relaxed);
                        continue;
                    }
                    let Some(ref keys) = active_opt else {
                        continue;
                    };

                    data_seq += 1;
                    let slot = match stripe {
                        StripeMode::PerFlow => (ipv4_flow_hash(pkt) as usize) % num_data_protos,
                        StripeMode::PerPacket => {
                            let s = rr_idx % num_data_protos;
                            rr_idx = rr_idx.wrapping_add(1);
                            s
                        }
                    };

                    let mut frame = Vec::with_capacity(WIRE_HDR_LEN + n + AEAD_TAG_LEN);
                    frame.resize(WIRE_HDR_LEN, 0);
                    WireHeader::new(KIND_DATA, slot as u8, epoch_q, data_seq).encode(&mut frame);
                    frame.extend_from_slice(pkt);
                    if keys
                        .tx_key
                        .seal_frame_in_place(epoch_q, data_seq, WIRE_HDR_LEN, &mut frame)
                        .is_ok()
                    {
                        proto_batches[slot].push(frame);
                        if let Some(fec_payload) = fec_enc.push_packet(data_seq, pkt, now) {
                            fec_seq += 1;
                            let f_seq_wire = SEQ_TAG_FEC | fec_seq;
                            let mut f_frame =
                                Vec::with_capacity(WIRE_HDR_LEN + fec_payload.len() + AEAD_TAG_LEN);
                            f_frame.resize(WIRE_HDR_LEN, 0);
                            WireHeader::new(KIND_FEC, fec_proto_idx as u8, epoch_q, f_seq_wire)
                                .encode(&mut f_frame);
                            f_frame.extend_from_slice(&fec_payload);
                            if keys
                                .tx_key
                                .seal_frame_in_place(
                                    epoch_q,
                                    f_seq_wire,
                                    WIRE_HDR_LEN,
                                    &mut f_frame,
                                )
                                .is_ok()
                            {
                                fec_batch.push(f_frame);
                            }
                        }
                    }
                }
                Ok(_) => break,
                Err(e) if e.kind() == std::io::ErrorKind::WouldBlock => break,
                Err(_) => break,
            }
        }

        if let Some(ref keys) = active_opt {
            if let Some(fec_payload) = fec_enc.poll_flush(now) {
                fec_seq += 1;
                let f_seq_wire = SEQ_TAG_FEC | fec_seq;
                let mut f_frame =
                    Vec::with_capacity(WIRE_HDR_LEN + fec_payload.len() + AEAD_TAG_LEN);
                f_frame.resize(WIRE_HDR_LEN, 0);
                WireHeader::new(KIND_FEC, fec_proto_idx as u8, epoch_q, f_seq_wire)
                    .encode(&mut f_frame);
                f_frame.extend_from_slice(&fec_payload);
                if keys
                    .tx_key
                    .seal_frame_in_place(epoch_q, f_seq_wire, WIRE_HDR_LEN, &mut f_frame)
                    .is_ok()
                {
                    fec_batch.push(f_frame);
                }
            }
        }

        for (p_idx, batch) in proto_batches.iter_mut().enumerate() {
            if batch.is_empty() {
                continue;
            }
            let refs: Vec<&[u8]> = batch.iter().map(|v| v.as_slice()).collect();
            let (sent, errs) = carriers[p_idx].send_batch(&refs);
            let bytes: u64 = batch.iter().take(sent).map(|v| v.len() as u64).sum();
            if sent > 0 {
                session
                    .stats
                    .tx_pkts
                    .fetch_add(sent as u64, Ordering::Relaxed);
                session.stats.tx_bytes.fetch_add(bytes, Ordering::Relaxed);
                session.stats.per_proto[p_idx]
                    .tx_pkts
                    .fetch_add(sent as u64, Ordering::Relaxed);
                session.stats.per_proto[p_idx]
                    .tx_bytes
                    .fetch_add(bytes, Ordering::Relaxed);
            }
            if errs > 0 {
                session
                    .stats
                    .send_err
                    .fetch_add(errs as u64, Ordering::Relaxed);
                session.stats.per_proto[p_idx]
                    .send_err
                    .fetch_add(errs as u64, Ordering::Relaxed);
            }
            batch.clear();
        }

        if !fec_batch.is_empty() {
            let refs: Vec<&[u8]> = fec_batch.iter().map(|v| v.as_slice()).collect();
            let (sent, errs) = carriers[fec_proto_idx].send_batch(&refs);
            let bytes: u64 = fec_batch.iter().take(sent).map(|v| v.len() as u64).sum();
            if sent > 0 {
                session
                    .stats
                    .fec_sent
                    .fetch_add(sent as u64, Ordering::Relaxed);
                session.stats.per_proto[fec_proto_idx]
                    .tx_pkts
                    .fetch_add(sent as u64, Ordering::Relaxed);
                session.stats.per_proto[fec_proto_idx]
                    .tx_bytes
                    .fetch_add(bytes, Ordering::Relaxed);
            }
            if errs > 0 {
                session
                    .stats
                    .send_err
                    .fetch_add(errs as u64, Ordering::Relaxed);
                session.stats.per_proto[fec_proto_idx]
                    .send_err
                    .fetch_add(errs as u64, Ordering::Relaxed);
            }
            fec_batch.clear();
        }
    }
}

fn rx_worker_loop(
    proto_idx: usize,
    carrier: Arc<CarrierSocket>,
    ctrl_carrier: Arc<CarrierSocket>,
    session: Arc<SharedSession>,
    tun_q: Arc<TunQueue>,
    shutdown: Arc<AtomicBool>,
) {
    let mut bufs = vec![vec![0u8; session.mtu + 256]; MAX_BATCH];
    let mut lens = vec![0usize; MAX_BATCH];
    let mut srcs = vec![Ipv4Addr::UNSPECIFIED; MAX_BATCH];

    while !shutdown.load(Ordering::Relaxed) {
        let mut drained = false;
        loop {
            match carrier.recv_batch(&mut bufs, &mut lens, &mut srcs) {
                Ok(0) => break,
                Ok(n) => {
                    drained = true;
                    let now = Instant::now();
                    for i in 0..n {
                        let raw = &bufs[i][..lens[i]];
                        let Some(payload) = carrier.extract_payload(raw, srcs[i]) else {
                            continue;
                        };
                        let Some(hdr) = WireHeader::decode(payload) else {
                            continue;
                        };
                        let kind = hdr.kind();
                        if kind == KIND_HELLO || kind == KIND_HELLO_ACK {
                            session.handle_control_packet(hdr, payload, &ctrl_carrier);
                            continue;
                        }
                        let Some(keys) = session.active.read().unwrap().as_ref().map(Arc::clone)
                        else {
                            continue;
                        };
                        if (hdr.epoch_id & 0xFFFF_FFF0) != keys.peer_base_epoch {
                            continue;
                        }
                        if payload.len() < WIRE_HDR_LEN + AEAD_TAG_LEN {
                            continue;
                        }
                        let q_id = hdr.queue_id().min(MAX_SHARDS - 1);
                        let mut ct = payload[WIRE_HDR_LEN..].to_vec();
                        let aad = &payload[..WIRE_HDR_LEN];

                        if kind == KIND_KEEPALIVE {
                            if keys
                                .rx_key
                                .open_in_place(hdr.epoch_id, hdr.seq, aad, &mut ct)
                                .is_ok()
                            {
                                session.stats.peer_ready.store(true, Ordering::Relaxed);
                            }
                            continue;
                        }

                        if kind == KIND_DATA {
                            // Fast pre-check before AEAD (read-only)
                            {
                                let shard = session.rx_shards[q_id].lock().unwrap();
                                if !shard.data_replay.can_accept(hdr.seq) {
                                    session.stats.replay_drop.fetch_add(1, Ordering::Relaxed);
                                    continue;
                                }
                            }
                            let Ok(pt) =
                                keys.rx_key
                                    .open_in_place(hdr.epoch_id, hdr.seq, aad, &mut ct)
                            else {
                                session.stats.aead_err.fetch_add(1, Ordering::Relaxed);
                                session.stats.per_proto[proto_idx]
                                    .aead_err
                                    .fetch_add(1, Ordering::Relaxed);
                                continue;
                            };
                            if !valid_ipv4_packet(pt, session.mtu) {
                                continue;
                            }
                            let pt_owned = pt.to_vec();
                            let pkt_len = pt_owned.len() as u64;

                            let mut shard = session.rx_shards[q_id].lock().unwrap();
                            let prev_evicted = shard.data_replay.evicted_losses;
                            if !shard.data_replay.accept(hdr.seq) {
                                session.stats.replay_drop.fetch_add(1, Ordering::Relaxed);
                                continue;
                            }
                            let delta_loss = shard
                                .data_replay
                                .evicted_losses
                                .saturating_sub(prev_evicted);
                            if delta_loss > 0 {
                                session.stats.loss.fetch_add(delta_loss, Ordering::Relaxed);
                            }

                            session.stats.rx_pkts.fetch_add(1, Ordering::Relaxed);
                            session.stats.rx_bytes.fetch_add(pkt_len, Ordering::Relaxed);
                            session.stats.per_proto[proto_idx]
                                .rx_pkts
                                .fetch_add(1, Ordering::Relaxed);
                            session.stats.per_proto[proto_idx]
                                .rx_bytes
                                .fetch_add(pkt_len, Ordering::Relaxed);

                            let recovered = shard.fec_dec.on_data(hdr.seq, &pt_owned);
                            shard.reorder.push_and_drain(
                                hdr.seq,
                                pt_owned,
                                now,
                                &session.stats,
                                |p| {
                                    if tun_q.write(p).is_err() {
                                        session.stats.tun_write_err.fetch_add(1, Ordering::Relaxed);
                                    }
                                },
                            );

                            if let Some((rec_seq, rec_pkt)) = recovered {
                                if shard.data_replay.accept(rec_seq) {
                                    let rec_len = rec_pkt.len() as u64;
                                    session.stats.fec_recovered.fetch_add(1, Ordering::Relaxed);
                                    session.stats.rx_pkts.fetch_add(1, Ordering::Relaxed);
                                    session.stats.rx_bytes.fetch_add(rec_len, Ordering::Relaxed);
                                    shard.reorder.push_and_drain(
                                        rec_seq,
                                        rec_pkt,
                                        now,
                                        &session.stats,
                                        |p| {
                                            if tun_q.write(p).is_err() {
                                                session
                                                    .stats
                                                    .tun_write_err
                                                    .fetch_add(1, Ordering::Relaxed);
                                            }
                                        },
                                    );
                                }
                            }
                        } else if kind == KIND_FEC {
                            {
                                let shard = session.rx_shards[q_id].lock().unwrap();
                                if !shard.fec_replay.can_accept(hdr.seq) {
                                    session.stats.replay_drop.fetch_add(1, Ordering::Relaxed);
                                    continue;
                                }
                            }
                            let Ok(pt) =
                                keys.rx_key
                                    .open_in_place(hdr.epoch_id, hdr.seq, aad, &mut ct)
                            else {
                                session.stats.aead_err.fetch_add(1, Ordering::Relaxed);
                                continue;
                            };
                            let mut shard = session.rx_shards[q_id].lock().unwrap();
                            if !shard.fec_replay.accept(hdr.seq) {
                                session.stats.replay_drop.fetch_add(1, Ordering::Relaxed);
                                continue;
                            }
                            if let Some((rec_seq, rec_pkt)) = shard.fec_dec.on_fec(pt) {
                                if shard.data_replay.accept(rec_seq) {
                                    let rec_len = rec_pkt.len() as u64;
                                    session.stats.fec_recovered.fetch_add(1, Ordering::Relaxed);
                                    session.stats.rx_pkts.fetch_add(1, Ordering::Relaxed);
                                    session.stats.rx_bytes.fetch_add(rec_len, Ordering::Relaxed);
                                    shard.reorder.push_and_drain(
                                        rec_seq,
                                        rec_pkt,
                                        now,
                                        &session.stats,
                                        |p| {
                                            if tun_q.write(p).is_err() {
                                                session
                                                    .stats
                                                    .tun_write_err
                                                    .fetch_add(1, Ordering::Relaxed);
                                            }
                                        },
                                    );
                                }
                            }
                        }
                    }
                }
                Err(e) if e.kind() == std::io::ErrorKind::WouldBlock => break,
                Err(_) => break,
            }
        }

        // Flush expired reorder buffers if configured
        let now = Instant::now();
        for shard_mu in &session.rx_shards {
            if let Ok(mut shard) = shard_mu.try_lock() {
                if !shard.reorder.pending.is_empty() {
                    shard.reorder.drain_ready(now, |p| {
                        if tun_q.write(p).is_err() {
                            session.stats.tun_write_err.fetch_add(1, Ordering::Relaxed);
                        }
                    });
                }
            }
        }

        if !drained {
            let mut pfd = libc::pollfd {
                fd: carrier.as_raw_fd(),
                events: libc::POLLIN,
                revents: 0,
            };
            let _ = unsafe { libc::poll(&mut pfd, 1, 20) };
        }
    }
}

static SHUTDOWN_FLAG: std::sync::OnceLock<Arc<AtomicBool>> = std::sync::OnceLock::new();

extern "C" fn handle_sig(_: libc::c_int) {
    if let Some(flag) = SHUTDOWN_FLAG.get() {
        flag.store(true, Ordering::Relaxed);
    }
}

fn install_sig_handlers(shutdown: Arc<AtomicBool>) {
    let _ = SHUTDOWN_FLAG.set(shutdown);
    unsafe {
        libc::signal(libc::SIGINT, handle_sig as *const () as libc::sighandler_t);
        libc::signal(libc::SIGTERM, handle_sig as *const () as libc::sighandler_t);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reorder_buffer_orders_out_of_order_packets_and_expires() {
        let stats = LinkStats::new(&[142]);
        let mut rb = ReorderBuffer::new(10);
        let t0 = Instant::now();
        let mut out = Vec::new();

        rb.push_and_drain(1, vec![1], t0, &stats, |p| out.push(p[0]));
        rb.push_and_drain(3, vec![3], t0, &stats, |p| out.push(p[0]));
        assert_eq!(out, vec![1]);
        rb.push_and_drain(2, vec![2], t0, &stats, |p| out.push(p[0]));
        assert_eq!(out, vec![1, 2, 3]);

        // Gap: packet 4 lost, packet 5 arrives, expires after 10ms
        rb.push_and_drain(5, vec![5], t0, &stats, |p| out.push(p[0]));
        assert_eq!(out, vec![1, 2, 3]);
        rb.drain_ready(t0 + Duration::from_millis(12), |p| out.push(p[0]));
        assert_eq!(out, vec![1, 2, 3, 5]);
    }

    fn test_session() -> Arc<SharedSession> {
        let lo = Ipv4Addr::new(127, 0, 0, 1);
        let cfg = TunnelConfig {
            transport: TransportMode::Udp,
            local_ip: lo,
            peer_ip: lo,
            protocols: vec![142],
            fec_proto: None,
            udp_local_base_port: 0,
            udp_peer_base_port: 0,
            tun_name: "tun-test".to_string(),
            netns: None,
            tun_cidr: None,
            mtu: 1440,
            txqueuelen: 1000,
            queues: 1,
            socket_buf_mb: 1,
            stripe: StripeMode::PerFlow,
            reorder_window_ms: 0,
            fec_k: 0,
            fec_flush_ms: 2,
            cipher: CipherKind::Aes128Gcm,
            psk: "hello-replay-freshness-test-psk".to_string(),
            stats_file: None,
            metrics_addr: None,
            duration_secs: None,
        };
        let psk = parse_psk(&cfg.psk).unwrap();
        let stats = LinkStats::new(&cfg.protocols);
        SharedSession::new(&cfg, psk, stats).unwrap()
    }

    fn drain_udp_packets(sock: &CarrierSocket) -> Vec<Vec<u8>> {
        let mut out = Vec::new();
        let mut bufs = vec![vec![0u8; 512]; 16];
        let mut lens = [0usize; 16];
        let mut srcs = [Ipv4Addr::UNSPECIFIED; 16];
        loop {
            match sock.recv_batch(&mut bufs, &mut lens, &mut srcs) {
                Ok(0) => break,
                Ok(n) => {
                    for i in 0..n {
                        if let Some(p) = sock.extract_payload(&bufs[i][..lens[i]], srcs[i]) {
                            out.push(p.to_vec());
                        }
                    }
                }
                Err(_) => break,
            }
        }
        out
    }

    #[test]
    fn hello_replay_does_not_reset_established_session_while_restart_converges() {
        let lo = Ipv4Addr::new(127, 0, 0, 1);
        let mut sock_a = CarrierSocket::open_udp(142, lo, 0, lo, 0, 1).unwrap();
        let sock_b = CarrierSocket::open_udp(142, lo, 0, lo, sock_a.local_port, 1).unwrap();
        sock_a.set_peer_port(sock_b.local_port);

        let a = test_session();
        let b1 = test_session();
        let b_stale = test_session();
        let b2 = test_session();

        // 1. Establish initial session between A and B1
        let hello_b1 = b1.build_hello_packet(KIND_HELLO);
        a.handle_control_packet(WireHeader::decode(&hello_b1).unwrap(), &hello_b1, &sock_a);
        for pkt in drain_udp_packets(&sock_b) {
            b1.handle_control_packet(WireHeader::decode(&pkt).unwrap(), &pkt, &sock_b);
        }
        for pkt in drain_udp_packets(&sock_a) {
            a.handle_control_packet(WireHeader::decode(&pkt).unwrap(), &pkt, &sock_a);
        }

        assert!(a.handshake.lock().unwrap().established);
        assert!(b1.handshake.lock().unwrap().established);
        assert_eq!(a.stats.handshakes.load(Ordering::Relaxed), 1);
        assert_eq!(
            a.active.read().unwrap().as_ref().unwrap().peer_base_epoch,
            b1.local_base_epoch
        );

        // Mark seq=100 in A's replay window to prove rx_shards is not cleared by stale replay
        assert!(a.rx_shards[0].lock().unwrap().data_replay.accept(100));
        assert!(!a.rx_shards[0].lock().unwrap().data_replay.can_accept(100));

        // 2. Replay an unrequested historical HELLO from b_stale -> MUST NOT reset A
        let stale_hello = b_stale.build_hello_packet(KIND_HELLO);
        a.handle_control_packet(
            WireHeader::decode(&stale_hello).unwrap(),
            &stale_hello,
            &sock_a,
        );
        assert!(a.handshake.lock().unwrap().established);
        assert_eq!(a.stats.handshakes.load(Ordering::Relaxed), 1);
        assert_eq!(
            a.active.read().unwrap().as_ref().unwrap().peer_base_epoch,
            b1.local_base_epoch
        );
        assert_eq!(a.handshake.lock().unwrap().peer_nonce, Some(b1.local_nonce));
        assert!(
            !a.rx_shards[0].lock().unwrap().data_replay.can_accept(100),
            "stale HELLO must not clear rx_shards replay window"
        );
        // A sent a challenge (HELLO_ACK + HELLO) back; drain it before genuine restart
        let challenge_pkts = drain_udp_packets(&sock_b);
        assert_eq!(challenge_pkts.len(), 2);

        // 3. Genuine peer restart (B2) responds to A's challenge with HELLO_ACK echoing A's local_nonce
        let hello_b2 = b2.build_hello_packet(KIND_HELLO);
        a.handle_control_packet(WireHeader::decode(&hello_b2).unwrap(), &hello_b2, &sock_a);
        // Before B2 echoes A's local_nonce, A still keeps B1 active
        assert_eq!(
            a.active.read().unwrap().as_ref().unwrap().peer_base_epoch,
            b1.local_base_epoch
        );
        for pkt in drain_udp_packets(&sock_b) {
            b2.handle_control_packet(WireHeader::decode(&pkt).unwrap(), &pkt, &sock_b);
        }
        let replies_from_b2 = drain_udp_packets(&sock_a);
        assert!(!replies_from_b2.is_empty());
        for pkt in replies_from_b2 {
            a.handle_control_packet(WireHeader::decode(&pkt).unwrap(), &pkt, &sock_a);
        }
        // Drain any final ACK to B2
        for pkt in drain_udp_packets(&sock_b) {
            b2.handle_control_packet(WireHeader::decode(&pkt).unwrap(), &pkt, &sock_b);
        }

        assert!(a.handshake.lock().unwrap().established);
        assert!(b2.handshake.lock().unwrap().established);
        assert_eq!(a.stats.handshakes.load(Ordering::Relaxed), 2);
        assert_eq!(
            a.active.read().unwrap().as_ref().unwrap().peer_base_epoch,
            b2.local_base_epoch
        );
        assert_eq!(a.handshake.lock().unwrap().peer_nonce, Some(b2.local_nonce));
        assert!(
            a.rx_shards[0].lock().unwrap().data_replay.can_accept(100),
            "genuine peer restart must reset rx_shards for new epoch"
        );
    }
}
