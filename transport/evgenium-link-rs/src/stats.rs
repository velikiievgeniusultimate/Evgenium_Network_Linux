use serde::Serialize;
use std::io::{BufRead, BufReader, Write};
use std::net::TcpListener;
use std::path::Path;
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::Arc;
use std::time::{SystemTime, UNIX_EPOCH};

pub struct ProtoStats {
    pub proto: u8,
    pub tx_pkts: AtomicU64,
    pub tx_bytes: AtomicU64,
    pub rx_pkts: AtomicU64,
    pub rx_bytes: AtomicU64,
    pub send_err: AtomicU64,
    pub aead_err: AtomicU64,
}

impl ProtoStats {
    pub fn new(proto: u8) -> Self {
        Self {
            proto,
            tx_pkts: AtomicU64::new(0),
            tx_bytes: AtomicU64::new(0),
            rx_pkts: AtomicU64::new(0),
            rx_bytes: AtomicU64::new(0),
            send_err: AtomicU64::new(0),
            aead_err: AtomicU64::new(0),
        }
    }
}

pub struct LinkStats {
    pub start_unix_ms: u64,
    pub peer_ready: AtomicBool,
    pub handshakes: AtomicU64,
    pub tx_pkts: AtomicU64,
    pub tx_bytes: AtomicU64,
    pub rx_pkts: AtomicU64,
    pub rx_bytes: AtomicU64,
    pub loss: AtomicU64,
    pub fec_sent: AtomicU64,
    pub fec_recovered: AtomicU64,
    pub reordered: AtomicU64,
    pub aead_err: AtomicU64,
    pub replay_drop: AtomicU64,
    pub send_err: AtomicU64,
    pub non_ipv4_drop: AtomicU64,
    pub tun_write_err: AtomicU64,
    pub per_proto: Vec<ProtoStats>,
}

#[derive(Serialize)]
pub struct ProtoStatsSnapshot {
    pub proto: u8,
    pub tx_pkts: u64,
    pub tx_bytes: u64,
    pub rx_pkts: u64,
    pub rx_bytes: u64,
    pub send_err: u64,
    pub aead_err: u64,
}

#[derive(Serialize)]
pub struct LinkStatsSnapshot {
    pub timestamp_unix_ms: u64,
    pub uptime_ms: u64,
    pub peer_ready: bool,
    pub handshakes: u64,
    pub tx_pkts: u64,
    pub tx_bytes: u64,
    pub rx_pkts: u64,
    pub rx_bytes: u64,
    pub loss: u64,
    pub fec_sent: u64,
    pub fec_recovered: u64,
    pub reordered: u64,
    pub aead_err: u64,
    pub replay_drop: u64,
    pub send_err: u64,
    pub non_ipv4_drop: u64,
    pub tun_write_err: u64,
    pub per_proto: Vec<ProtoStatsSnapshot>,
}

fn unix_ms() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_millis() as u64)
        .unwrap_or(0)
}

impl LinkStats {
    pub fn new(protocols: &[u8]) -> Arc<Self> {
        Arc::new(Self {
            start_unix_ms: unix_ms(),
            peer_ready: AtomicBool::new(false),
            handshakes: AtomicU64::new(0),
            tx_pkts: AtomicU64::new(0),
            tx_bytes: AtomicU64::new(0),
            rx_pkts: AtomicU64::new(0),
            rx_bytes: AtomicU64::new(0),
            loss: AtomicU64::new(0),
            fec_sent: AtomicU64::new(0),
            fec_recovered: AtomicU64::new(0),
            reordered: AtomicU64::new(0),
            aead_err: AtomicU64::new(0),
            replay_drop: AtomicU64::new(0),
            send_err: AtomicU64::new(0),
            non_ipv4_drop: AtomicU64::new(0),
            tun_write_err: AtomicU64::new(0),
            per_proto: protocols.iter().map(|&p| ProtoStats::new(p)).collect(),
        })
    }

    pub fn snapshot(&self) -> LinkStatsSnapshot {
        let now = unix_ms();
        LinkStatsSnapshot {
            timestamp_unix_ms: now,
            uptime_ms: now.saturating_sub(self.start_unix_ms),
            peer_ready: self.peer_ready.load(Ordering::Relaxed),
            handshakes: self.handshakes.load(Ordering::Relaxed),
            tx_pkts: self.tx_pkts.load(Ordering::Relaxed),
            tx_bytes: self.tx_bytes.load(Ordering::Relaxed),
            rx_pkts: self.rx_pkts.load(Ordering::Relaxed),
            rx_bytes: self.rx_bytes.load(Ordering::Relaxed),
            loss: self.loss.load(Ordering::Relaxed),
            fec_sent: self.fec_sent.load(Ordering::Relaxed),
            fec_recovered: self.fec_recovered.load(Ordering::Relaxed),
            reordered: self.reordered.load(Ordering::Relaxed),
            aead_err: self.aead_err.load(Ordering::Relaxed),
            replay_drop: self.replay_drop.load(Ordering::Relaxed),
            send_err: self.send_err.load(Ordering::Relaxed),
            non_ipv4_drop: self.non_ipv4_drop.load(Ordering::Relaxed),
            tun_write_err: self.tun_write_err.load(Ordering::Relaxed),
            per_proto: self
                .per_proto
                .iter()
                .map(|p| ProtoStatsSnapshot {
                    proto: p.proto,
                    tx_pkts: p.tx_pkts.load(Ordering::Relaxed),
                    tx_bytes: p.tx_bytes.load(Ordering::Relaxed),
                    rx_pkts: p.rx_pkts.load(Ordering::Relaxed),
                    rx_bytes: p.rx_bytes.load(Ordering::Relaxed),
                    send_err: p.send_err.load(Ordering::Relaxed),
                    aead_err: p.aead_err.load(Ordering::Relaxed),
                })
                .collect(),
        }
    }

    pub fn write_stats_file(&self, path: &Path) -> std::io::Result<()> {
        if let Some(parent) = path.parent() {
            if !parent.as_os_str().is_empty() {
                std::fs::create_dir_all(parent)?;
            }
        }
        let json = serde_json::to_string_pretty(&self.snapshot())?;
        let tmp = path.with_extension("tmp");
        std::fs::write(&tmp, json.as_bytes())?;
        std::fs::rename(&tmp, path)?;
        Ok(())
    }

    pub fn to_prometheus(&self) -> String {
        let s = self.snapshot();
        let mut out = String::with_capacity(1024);
        out.push_str(&format!(
            "evgenium_link_peer_ready {}\n\
             evgenium_link_handshakes {}\n\
             evgenium_link_tx_pkts {}\n\
             evgenium_link_tx_bytes {}\n\
             evgenium_link_rx_pkts {}\n\
             evgenium_link_rx_bytes {}\n\
             evgenium_link_loss {}\n\
             evgenium_link_fec_sent {}\n\
             evgenium_link_fec_recovered {}\n\
             evgenium_link_reordered {}\n\
             evgenium_link_aead_err {}\n\
             evgenium_link_replay_drop {}\n\
             evgenium_link_send_err {}\n\
             evgenium_link_non_ipv4_drop {}\n\
             evgenium_link_tun_write_err {}\n",
            if s.peer_ready { 1 } else { 0 },
            s.handshakes,
            s.tx_pkts,
            s.tx_bytes,
            s.rx_pkts,
            s.rx_bytes,
            s.loss,
            s.fec_sent,
            s.fec_recovered,
            s.reordered,
            s.aead_err,
            s.replay_drop,
            s.send_err,
            s.non_ipv4_drop,
            s.tun_write_err
        ));
        for p in &s.per_proto {
            out.push_str(&format!(
                "evgenium_link_proto_tx_pkts{{proto=\"{}\"}} {}\n\
                 evgenium_link_proto_tx_bytes{{proto=\"{}\"}} {}\n\
                 evgenium_link_proto_rx_pkts{{proto=\"{}\"}} {}\n\
                 evgenium_link_proto_rx_bytes{{proto=\"{}\"}} {}\n\
                 evgenium_link_proto_send_err{{proto=\"{}\"}} {}\n\
                 evgenium_link_proto_aead_err{{proto=\"{}\"}} {}\n",
                p.proto,
                p.tx_pkts,
                p.proto,
                p.tx_bytes,
                p.proto,
                p.rx_pkts,
                p.proto,
                p.rx_bytes,
                p.proto,
                p.send_err,
                p.proto,
                p.aead_err
            ));
        }
        out
    }
}

pub fn spawn_metrics_server(
    addr: &str,
    stats: Arc<LinkStats>,
    shutdown: Arc<AtomicBool>,
) -> std::io::Result<std::thread::JoinHandle<()>> {
    let listener = TcpListener::bind(addr)?;
    listener.set_nonblocking(true)?;
    Ok(std::thread::spawn(move || {
        while !shutdown.load(Ordering::Relaxed) {
            match listener.accept() {
                Ok((mut stream, _)) => {
                    let _ = stream.set_read_timeout(Some(std::time::Duration::from_millis(200)));
                    let mut reader = BufReader::new(&stream);
                    let mut line = String::new();
                    let _ = reader.read_line(&mut line);
                    let path = line.split_whitespace().nth(1).unwrap_or("/metrics");
                    let (ctype, body) = if path == "/health" {
                        let ok = stats.peer_ready.load(Ordering::Relaxed);
                        ("application/json", format!("{{\"ok\":{ok}}}\n"))
                    } else if path == "/stats.json" {
                        (
                            "application/json",
                            serde_json::to_string_pretty(&stats.snapshot()).unwrap_or_default(),
                        )
                    } else {
                        ("text/plain; version=0.0.4", stats.to_prometheus())
                    };
                    let resp = format!(
                        "HTTP/1.1 200 OK\r\nContent-Type: {ctype}\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",
                        body.len()
                    );
                    let _ = stream.write_all(resp.as_bytes());
                }
                Err(e) if e.kind() == std::io::ErrorKind::WouldBlock => {
                    std::thread::sleep(std::time::Duration::from_millis(50));
                }
                Err(_) => break,
            }
        }
    }))
}
