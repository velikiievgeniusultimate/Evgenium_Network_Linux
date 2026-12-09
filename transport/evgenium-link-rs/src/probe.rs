use crate::carrier::{CarrierSocket, TransportMode, MAX_BATCH};
use crate::crypto::{parse_psk, sign_control, verify_control, CONTROL_HMAC_LEN};
use crate::wire::{WireHeader, KIND_PROBE, KIND_PROBE_ACK, SEQ_TAG_CONTROL, WIRE_HDR_LEN};
use anyhow::{bail, Result};
use serde::Serialize;
use std::collections::HashMap;
use std::net::Ipv4Addr;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Arc;
use std::time::{Duration, Instant};

const PROBE_META_LEN: usize = 16; // [proto: u8][rsv:3][idx: u32][tx_ns: u64]

#[derive(Serialize)]
pub struct ProbeProtoResult {
    pub proto: u8,
    pub sent: usize,
    pub received: usize,
    pub loss_pct: f64,
    pub rtt_min_ms: f64,
    pub rtt_avg_ms: f64,
    pub rtt_max_ms: f64,
}

pub struct ProbeConfig {
    pub is_server: bool,
    pub transport: TransportMode,
    pub local_ip: Ipv4Addr,
    pub peer_ip: Ipv4Addr,
    pub protocols: Vec<u8>,
    pub udp_local_base_port: u16,
    pub udp_peer_base_port: u16,
    pub psk: String,
    pub count: usize,
    pub pkt_size: usize,
    pub gap_ms: u64,
    pub timeout_ms: u64,
    pub duration_secs: Option<u64>,
    pub json_output: bool,
}

pub fn run_probe(cfg: ProbeConfig) -> Result<()> {
    if cfg.protocols.is_empty() {
        bail!("--protocols must not be empty");
    }
    let psk = parse_psk(&cfg.psk)?;
    let mut carriers = Vec::with_capacity(cfg.protocols.len());
    for (idx, &proto) in cfg.protocols.iter().enumerate() {
        let sock = match cfg.transport {
            TransportMode::Raw => CarrierSocket::open_raw(proto, cfg.local_ip, cfg.peer_ip, 4)?,
            TransportMode::Udp => CarrierSocket::open_udp(
                proto,
                cfg.local_ip,
                cfg.udp_local_base_port + idx as u16,
                cfg.peer_ip,
                cfg.udp_peer_base_port + idx as u16,
                4,
            )?,
        };
        carriers.push(sock);
    }

    if cfg.is_server {
        run_probe_server(
            &carriers,
            &psk,
            cfg.local_ip,
            cfg.peer_ip,
            cfg.duration_secs,
        )
    } else {
        let results = run_probe_client(&carriers, &psk, &cfg)?;
        if cfg.json_output {
            println!("{}", serde_json::to_string_pretty(&results)?);
        } else {
            println!(
                "{:<6} {:>6} {:>6} {:>8} {:>10} {:>10} {:>10}",
                "PROTO", "SENT", "RECV", "LOSS%", "MIN_MS", "AVG_MS", "MAX_MS"
            );
            for r in &results {
                println!(
                    "{:<6} {:>6} {:>6} {:>7.1}% {:>10.2} {:>10.2} {:>10.2}",
                    r.proto,
                    r.sent,
                    r.received,
                    r.loss_pct,
                    r.rtt_min_ms,
                    r.rtt_avg_ms,
                    r.rtt_max_ms
                );
            }
        }
        Ok(())
    }
}

fn run_probe_server(
    carriers: &[CarrierSocket],
    psk: &[u8],
    local_ip: Ipv4Addr,
    peer_ip: Ipv4Addr,
    duration_secs: Option<u64>,
) -> Result<()> {
    let shutdown = Arc::new(AtomicBool::new(false));
    let mut rx_counts: Vec<u64> = vec![0; carriers.len()];
    let mut bufs = vec![vec![0u8; 2048]; MAX_BATCH];
    let mut lens = vec![0usize; MAX_BATCH];
    let mut srcs = vec![Ipv4Addr::UNSPECIFIED; MAX_BATCH];
    let mut pollfds: Vec<libc::pollfd> = carriers
        .iter()
        .map(|c| libc::pollfd {
            fd: c.as_raw_fd(),
            events: libc::POLLIN,
            revents: 0,
        })
        .collect();
    let start = Instant::now();

    eprintln!(
        "probe server listening: local={} peer={} protos={:?}",
        local_ip,
        peer_ip,
        carriers.iter().map(|c| c.proto_id).collect::<Vec<_>>()
    );

    while !shutdown.load(Ordering::Relaxed) {
        if let Some(secs) = duration_secs {
            if start.elapsed() >= Duration::from_secs(secs) {
                break;
            }
        }
        let _ = unsafe { libc::poll(pollfds.as_mut_ptr(), pollfds.len() as libc::nfds_t, 50) };
        for (idx, carrier) in carriers.iter().enumerate() {
            if (pollfds[idx].revents & libc::POLLIN) == 0 {
                continue;
            }
            loop {
                match carrier.recv_batch(&mut bufs, &mut lens, &mut srcs) {
                    Ok(0) => break,
                    Ok(n) => {
                        for i in 0..n {
                            let raw = &bufs[i][..lens[i]];
                            let Some(payload) = carrier.extract_payload(raw, srcs[i]) else {
                                continue;
                            };
                            if payload.len() < WIRE_HDR_LEN + PROBE_META_LEN + CONTROL_HMAC_LEN {
                                continue;
                            }
                            let Some(hdr) = WireHeader::decode(payload) else {
                                continue;
                            };
                            if hdr.kind() != KIND_PROBE {
                                continue;
                            }
                            let (signed, tag) = payload.split_at(payload.len() - CONTROL_HMAC_LEN);
                            if !verify_control(psk, peer_ip, local_ip, signed, tag) {
                                continue;
                            }
                            rx_counts[idx] += 1;
                            let mut ack = payload.to_vec();
                            let ack_hdr = WireHeader::new(
                                KIND_PROBE_ACK,
                                hdr.proto_slot,
                                hdr.epoch_id,
                                hdr.seq,
                            );
                            ack_hdr.encode(&mut ack[..WIRE_HDR_LEN]);
                            let ack_len = ack.len();
                            let new_tag = sign_control(
                                psk,
                                local_ip,
                                peer_ip,
                                &ack[..ack_len - CONTROL_HMAC_LEN],
                            );
                            ack[ack_len - CONTROL_HMAC_LEN..].copy_from_slice(&new_tag);
                            let _ = carrier.send_one(&ack);
                        }
                    }
                    Err(e) if e.kind() == std::io::ErrorKind::WouldBlock => break,
                    Err(_) => break,
                }
            }
        }
    }

    for (idx, c) in carriers.iter().enumerate() {
        eprintln!(
            "probe server rx proto={}: {} pkts",
            c.proto_id, rx_counts[idx]
        );
    }
    Ok(())
}

fn run_probe_client(
    carriers: &[CarrierSocket],
    psk: &[u8],
    cfg: &ProbeConfig,
) -> Result<Vec<ProbeProtoResult>> {
    let min_len = WIRE_HDR_LEN + PROBE_META_LEN + CONTROL_HMAC_LEN;
    let total_len = cfg.pkt_size.max(min_len).min(1440);
    let mut results = Vec::with_capacity(carriers.len());
    let mut bufs = vec![vec![0u8; 2048]; MAX_BATCH];
    let mut lens = vec![0usize; MAX_BATCH];
    let mut srcs = vec![Ipv4Addr::UNSPECIFIED; MAX_BATCH];

    let start_all = Instant::now();
    for (slot, carrier) in carriers.iter().enumerate() {
        let mut sent_times: HashMap<u32, u64> = HashMap::new();
        let mut rtts_ms: Vec<f64> = Vec::new();
        let epoch_id = 0x5052_4F40u32 | (carrier.proto_id as u32);

        for idx in 0..cfg.count {
            let tx_ns = start_all.elapsed().as_nanos() as u64;
            sent_times.insert(idx as u32, tx_ns);

            let mut pkt = vec![0u8; total_len];
            WireHeader::new(
                KIND_PROBE,
                slot as u8,
                epoch_id,
                SEQ_TAG_CONTROL | (idx as u64 + 1),
            )
            .encode(&mut pkt[..WIRE_HDR_LEN]);
            pkt[WIRE_HDR_LEN] = carrier.proto_id;
            pkt[WIRE_HDR_LEN + 4..WIRE_HDR_LEN + 8].copy_from_slice(&(idx as u32).to_be_bytes());
            pkt[WIRE_HDR_LEN + 8..WIRE_HDR_LEN + 16].copy_from_slice(&tx_ns.to_be_bytes());
            let tag = sign_control(
                psk,
                cfg.local_ip,
                cfg.peer_ip,
                &pkt[..total_len - CONTROL_HMAC_LEN],
            );
            pkt[total_len - CONTROL_HMAC_LEN..].copy_from_slice(&tag);
            let _ = carrier.send_one(&pkt);
            if cfg.gap_ms > 0 {
                std::thread::sleep(Duration::from_millis(cfg.gap_ms));
            }
        }

        let deadline = Instant::now() + Duration::from_millis(cfg.timeout_ms);
        while rtts_ms.len() < cfg.count && Instant::now() < deadline {
            let rem_ms = deadline
                .saturating_duration_since(Instant::now())
                .as_millis()
                .clamp(1, 50) as i32;
            let mut pfd = libc::pollfd {
                fd: carrier.as_raw_fd(),
                events: libc::POLLIN,
                revents: 0,
            };
            let _ = unsafe { libc::poll(&mut pfd, 1, rem_ms) };
            loop {
                match carrier.recv_batch(&mut bufs, &mut lens, &mut srcs) {
                    Ok(0) => break,
                    Ok(n) => {
                        let rx_ns = start_all.elapsed().as_nanos() as u64;
                        for i in 0..n {
                            let raw = &bufs[i][..lens[i]];
                            let Some(payload) = carrier.extract_payload(raw, srcs[i]) else {
                                continue;
                            };
                            if payload.len() < min_len {
                                continue;
                            }
                            let Some(hdr) = WireHeader::decode(payload) else {
                                continue;
                            };
                            if hdr.kind() != KIND_PROBE_ACK || hdr.epoch_id != epoch_id {
                                continue;
                            }
                            let (signed, tag) = payload.split_at(payload.len() - CONTROL_HMAC_LEN);
                            if !verify_control(psk, cfg.peer_ip, cfg.local_ip, signed, tag) {
                                continue;
                            }
                            let idx = u32::from_be_bytes(
                                payload[WIRE_HDR_LEN + 4..WIRE_HDR_LEN + 8]
                                    .try_into()
                                    .unwrap(),
                            );
                            if let Some(tx_ns) = sent_times.remove(&idx) {
                                let rtt_ms = rx_ns.saturating_sub(tx_ns) as f64 / 1_000_000.0;
                                rtts_ms.push(rtt_ms);
                            }
                        }
                    }
                    Err(e) if e.kind() == std::io::ErrorKind::WouldBlock => break,
                    Err(_) => break,
                }
            }
        }

        let received = rtts_ms.len();
        let sent = cfg.count;
        let loss_pct = if sent == 0 {
            0.0
        } else {
            ((sent - received) as f64) * 100.0 / (sent as f64)
        };
        let (rtt_min_ms, rtt_avg_ms, rtt_max_ms) = if rtts_ms.is_empty() {
            (0.0, 0.0, 0.0)
        } else {
            let min = rtts_ms.iter().copied().fold(f64::INFINITY, f64::min);
            let max = rtts_ms.iter().copied().fold(0.0f64, f64::max);
            let avg = rtts_ms.iter().sum::<f64>() / (rtts_ms.len() as f64);
            (min, avg, max)
        };

        results.push(ProbeProtoResult {
            proto: carrier.proto_id,
            sent,
            received,
            loss_pct,
            rtt_min_ms,
            rtt_avg_ms,
            rtt_max_ms,
        });
    }

    Ok(results)
}
