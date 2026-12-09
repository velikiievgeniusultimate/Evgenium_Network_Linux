use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::Arc;
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::TcpListener;
use tokio::sync::watch;

#[derive(Debug, Default)]
pub struct Metrics {
    pub active_sessions: AtomicU64,
    pub total_sessions: AtomicU64,
    pub tls_handshake_errors: AtomicU64,
    pub crl_reloads: AtomicU64,
    pub crl_rejections: AtomicU64,
    pub udp_rx_packets: AtomicU64,
    pub udp_rx_bytes: AtomicU64,
    pub udp_tx_packets: AtomicU64,
    pub udp_tx_bytes: AtomicU64,
    pub frames_written: AtomicU64,
    pub tls_flushes: AtomicU64,
    pub queue_drops: AtomicU64,
    pub invalid_frames: AtomicU64,
    pub sequence_gaps: AtomicU64,
    pub heartbeat_timeouts: AtomicU64,
    pub reconnects: AtomicU64,
    pub rtt_us: AtomicU64,
}

impl Metrics {
    pub fn new() -> Arc<Self> {
        Arc::new(Self::default())
    }

    pub fn render_prometheus(&self, mode: &str) -> String {
        let active = self.active_sessions.load(Ordering::Relaxed);
        let total = self.total_sessions.load(Ordering::Relaxed);
        let hs_err = self.tls_handshake_errors.load(Ordering::Relaxed);
        let crl_rel = self.crl_reloads.load(Ordering::Relaxed);
        let crl_rej = self.crl_rejections.load(Ordering::Relaxed);
        let udp_rx_p = self.udp_rx_packets.load(Ordering::Relaxed);
        let udp_rx_b = self.udp_rx_bytes.load(Ordering::Relaxed);
        let udp_tx_p = self.udp_tx_packets.load(Ordering::Relaxed);
        let udp_tx_b = self.udp_tx_bytes.load(Ordering::Relaxed);
        let frames_w = self.frames_written.load(Ordering::Relaxed);
        let flushes = self.tls_flushes.load(Ordering::Relaxed);
        let drops = self.queue_drops.load(Ordering::Relaxed);
        let inv = self.invalid_frames.load(Ordering::Relaxed);
        let gaps = self.sequence_gaps.load(Ordering::Relaxed);
        let hb_to = self.heartbeat_timeouts.load(Ordering::Relaxed);
        let recon = self.reconnects.load(Ordering::Relaxed);
        let rtt = self.rtt_us.load(Ordering::Relaxed);

        format!(
            "# HELP evgenium_tunnel_active_sessions Current active TLS tunnel sessions\n\
             # TYPE evgenium_tunnel_active_sessions gauge\n\
             evgenium_tunnel_active_sessions{{mode=\"{mode}\"}} {active}\n\
             # HELP evgenium_tunnel_total_sessions Total accepted or initiated TLS tunnel sessions\n\
             # TYPE evgenium_tunnel_total_sessions counter\n\
             evgenium_tunnel_total_sessions{{mode=\"{mode}\"}} {total}\n\
             # HELP evgenium_tunnel_tls_handshake_errors_total Total TLS handshake errors\n\
             # TYPE evgenium_tunnel_tls_handshake_errors_total counter\n\
             evgenium_tunnel_tls_handshake_errors_total{{mode=\"{mode}\"}} {hs_err}\n\
             # HELP evgenium_tunnel_crl_reloads_total Successful CRL hot reloads\n\
             # TYPE evgenium_tunnel_crl_reloads_total counter\n\
             evgenium_tunnel_crl_reloads_total{{mode=\"{mode}\"}} {crl_rel}\n\
             # HELP evgenium_tunnel_crl_rejections_total Client rejections due to CRL or revocation\n\
             # TYPE evgenium_tunnel_crl_rejections_total counter\n\
             evgenium_tunnel_crl_rejections_total{{mode=\"{mode}\"}} {crl_rej}\n\
             # HELP evgenium_tunnel_udp_rx_packets_total UDP packets read from local socket\n\
             # TYPE evgenium_tunnel_udp_rx_packets_total counter\n\
             evgenium_tunnel_udp_rx_packets_total{{mode=\"{mode}\"}} {udp_rx_p}\n\
             # HELP evgenium_tunnel_udp_rx_bytes_total UDP bytes read from local socket\n\
             # TYPE evgenium_tunnel_udp_rx_bytes_total counter\n\
             evgenium_tunnel_udp_rx_bytes_total{{mode=\"{mode}\"}} {udp_rx_b}\n\
             # HELP evgenium_tunnel_udp_tx_packets_total UDP packets written to local socket\n\
             # TYPE evgenium_tunnel_udp_tx_packets_total counter\n\
             evgenium_tunnel_udp_tx_packets_total{{mode=\"{mode}\"}} {udp_tx_p}\n\
             # HELP evgenium_tunnel_udp_tx_bytes_total UDP bytes written to local socket\n\
             # TYPE evgenium_tunnel_udp_tx_bytes_total counter\n\
             evgenium_tunnel_udp_tx_bytes_total{{mode=\"{mode}\"}} {udp_tx_b}\n\
             # HELP evgenium_tunnel_frames_written_total Framed TLS records written\n\
             # TYPE evgenium_tunnel_frames_written_total counter\n\
             evgenium_tunnel_frames_written_total{{mode=\"{mode}\"}} {frames_w}\n\
             # HELP evgenium_tunnel_tls_flushes_total TLS BufWriter flushes\n\
             # TYPE evgenium_tunnel_tls_flushes_total counter\n\
             evgenium_tunnel_tls_flushes_total{{mode=\"{mode}\"}} {flushes}\n\
             # HELP evgenium_tunnel_queue_drops_total Outbound datagrams dropped due to full queue\n\
             # TYPE evgenium_tunnel_queue_drops_total counter\n\
             evgenium_tunnel_queue_drops_total{{mode=\"{mode}\"}} {drops}\n\
             # HELP evgenium_tunnel_invalid_frames_total Invalid protocol frames received\n\
             # TYPE evgenium_tunnel_invalid_frames_total counter\n\
             evgenium_tunnel_invalid_frames_total{{mode=\"{mode}\"}} {inv}\n\
             # HELP evgenium_tunnel_sequence_gaps_total Non-monotonic DATA sequence errors\n\
             # TYPE evgenium_tunnel_sequence_gaps_total counter\n\
             evgenium_tunnel_sequence_gaps_total{{mode=\"{mode}\"}} {gaps}\n\
             # HELP evgenium_tunnel_heartbeat_timeouts_total Heartbeat roundtrip timeouts\n\
             # TYPE evgenium_tunnel_heartbeat_timeouts_total counter\n\
             evgenium_tunnel_heartbeat_timeouts_total{{mode=\"{mode}\"}} {hb_to}\n\
             # HELP evgenium_tunnel_reconnects_total Client TLS reconnect attempts\n\
             # TYPE evgenium_tunnel_reconnects_total counter\n\
             evgenium_tunnel_reconnects_total{{mode=\"{mode}\"}} {recon}\n\
             # HELP evgenium_tunnel_heartbeat_rtt_microseconds Latest measured heartbeat RTT in microseconds\n\
             # TYPE evgenium_tunnel_heartbeat_rtt_microseconds gauge\n\
             evgenium_tunnel_heartbeat_rtt_microseconds{{mode=\"{mode}\"}} {rtt}\n"
        )
    }

    pub fn render_health(&self, mode: &str) -> String {
        let active = self.active_sessions.load(Ordering::Relaxed);
        let total = self.total_sessions.load(Ordering::Relaxed);
        let rtt = self.rtt_us.load(Ordering::Relaxed);
        format!(
            "{{\"status\":\"ok\",\"mode\":\"{mode}\",\"active_sessions\":{active},\"total_sessions\":{total},\"rtt_us\":{rtt}}}\n"
        )
    }
}

pub async fn serve_metrics(
    listener: TcpListener,
    metrics: Arc<Metrics>,
    mode: &'static str,
    mut shutdown: watch::Receiver<bool>,
) {
    loop {
        tokio::select! {
            biased;
            _ = shutdown.changed() => {
                if *shutdown.borrow() {
                    break;
                }
            }
            accepted = listener.accept() => {
                let (mut stream, _) = match accepted {
                    Ok(pair) => pair,
                    Err(_) => continue,
                };
                let metrics = Arc::clone(&metrics);
                tokio::spawn(async move {
                    let mut buf = [0u8; 2048];
                    let n = match tokio::time::timeout(
                        std::time::Duration::from_secs(2),
                        stream.read(&mut buf),
                    ).await {
                        Ok(Ok(n)) if n > 0 => n,
                        _ => return,
                    };
                    let req = String::from_utf8_lossy(&buf[..n]);
                    let first_line = req.lines().next().unwrap_or("");
                    let mut parts = first_line.split_whitespace();
                    let method = parts.next().unwrap_or("");
                    let path = parts.next().unwrap_or("");
                    let path_clean = path.split('?').next().unwrap_or(path);

                    let (status, ctype, body) = if method == "GET" && path_clean == "/metrics" {
                        (
                            "200 OK",
                            "text/plain; version=0.0.4; charset=utf-8",
                            metrics.render_prometheus(mode),
                        )
                    } else if method == "GET" && path_clean == "/health" {
                        (
                            "200 OK",
                            "application/json; charset=utf-8",
                            metrics.render_health(mode),
                        )
                    } else {
                        ("404 Not Found", "text/plain; charset=utf-8", "not found\n".to_string())
                    };

                    let header = format!(
                        "HTTP/1.1 {status}\r\nContent-Type: {ctype}\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",
                        body.len()
                    );
                    let _ = stream.write_all(header.as_bytes()).await;
                    let _ = stream.write_all(body.as_bytes()).await;
                    let _ = stream.flush().await;
                });
            }
        }
    }
}
