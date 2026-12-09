use clap::{Parser, ValueEnum};
use std::net::SocketAddr;
use std::path::PathBuf;

#[derive(Debug, Clone, Copy, PartialEq, Eq, ValueEnum)]
pub enum Mode {
    Client,
    Server,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, ValueEnum)]
pub enum AlpnMode {
    Auto,
    V1,
    V2,
}

impl AlpnMode {
    pub fn protocols(self) -> Vec<Vec<u8>> {
        match self {
            AlpnMode::Auto => vec![b"evgenium/2".to_vec(), b"evgenium/1".to_vec()],
            AlpnMode::V2 => vec![b"evgenium/2".to_vec()],
            AlpnMode::V1 => vec![b"evgenium/1".to_vec()],
        }
    }
}

#[derive(Debug, Clone, Parser)]
#[command(
    name = "evgenium-tunnel-rs",
    version,
    about = "EvgeniumVPN TLS 1.3 mutual-auth framed datagram tunnel"
)]
pub struct Args {
    /// Operating mode: client (local UDP -> remote TLS) or server (TLS -> local UDP)
    #[arg(long, value_enum)]
    pub mode: Mode,

    /// Listen address (client: local UDP bind addr:port; server: TLS TCP bind addr:port)
    #[arg(long)]
    pub listen: SocketAddr,

    /// Remote target (client: TLS server host:port; server: local UDP target addr:port)
    #[arg(long)]
    pub remote: String,

    /// Path to PEM leaf certificate
    #[arg(long)]
    pub cert: PathBuf,

    /// Path to PEM private key
    #[arg(long)]
    pub key: PathBuf,

    /// Path to PEM CA certificate bundle
    #[arg(long)]
    pub ca: PathBuf,

    /// Optional HTTP metrics & health listen address (GET /metrics, GET /health)
    #[arg(long)]
    pub metrics: Option<SocketAddr>,

    /// Override TLS SNI / certificate verification hostname in client mode
    #[arg(long)]
    pub server_name: Option<String>,

    /// Optional PEM CRL file in server mode (enables strict CRL verification + hot-reload)
    #[arg(long)]
    pub crl: Option<PathBuf>,

    /// Optional exact peer Common Name (CN) constraint in server mode
    #[arg(long)]
    pub peer_name: Option<String>,

    /// Optional peer Common Name regex constraint in server mode
    #[arg(long)]
    pub peer_cn_regex: Option<String>,

    /// Optional fixed local UDP peer address in client mode (default: dynamic latest sender)
    #[arg(long)]
    pub udp_peer: Option<SocketAddr>,

    /// Outbound per-session frame queue depth (1..=4096)
    #[arg(long, default_value_t = 1024, value_parser = clap::value_parser!(u16).range(1..=4096))]
    pub queue: u16,

    /// Maximum queued frames coalesced per TLS BufWriter flush (1..=32)
    #[arg(long, default_value_t = 32, value_parser = clap::value_parser!(u8).range(1..=32))]
    pub batch_packets: u8,

    /// Maximum concurrent TLS sessions in server mode (1..=512)
    #[arg(long, default_value_t = 64, value_parser = clap::value_parser!(u16).range(1..=512))]
    pub max_sessions: u16,

    /// Maximum concurrent sessions per device certificate (0 = unlimited; default 2 when --crl is set)
    #[arg(long)]
    pub max_per_device: Option<usize>,

    /// ALPN protocol selection (auto = evgenium/2 with evgenium/1 fallback)
    #[arg(long, value_enum, default_value_t = AlpnMode::Auto)]
    pub alpn: AlpnMode,
}

impl Args {
    pub fn effective_max_per_device(&self) -> usize {
        match self.max_per_device {
            Some(v) => v,
            None => {
                if self.crl.is_some() {
                    2
                } else {
                    0
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn cli_parses_required_flags() {
        let args = Args::try_parse_from([
            "evgenium-tunnel-rs",
            "--mode",
            "server",
            "--listen",
            "127.0.0.1:24582",
            "--remote",
            "127.0.0.1:4500",
            "--cert",
            "/tmp/cert.pem",
            "--key",
            "/tmp/key.pem",
            "--ca",
            "/tmp/ca.pem",
            "--metrics",
            "127.0.0.1:24596",
        ])
        .expect("parse args");
        assert_eq!(args.mode, Mode::Server);
        assert_eq!(args.queue, 1024);
        assert_eq!(args.batch_packets, 32);
        assert_eq!(args.max_sessions, 64);
        assert_eq!(args.effective_max_per_device(), 0);
    }

    #[test]
    fn cli_rejects_out_of_range_queue() {
        let err = Args::try_parse_from([
            "evgenium-tunnel-rs",
            "--mode",
            "client",
            "--listen",
            "127.0.0.1:24573",
            "--remote",
            "127.0.0.1:24582",
            "--cert",
            "c.pem",
            "--key",
            "k.pem",
            "--ca",
            "ca.pem",
            "--queue",
            "9999",
        ]);
        assert!(err.is_err());
    }
}
