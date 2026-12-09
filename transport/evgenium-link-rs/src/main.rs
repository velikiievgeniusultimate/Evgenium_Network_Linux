use anyhow::{bail, Result};
use clap::{Parser, Subcommand};
use evgenium_link_rs::bench::{run_bench_client, run_bench_server, run_cpu_bench, BenchProto};
use evgenium_link_rs::carrier::TransportMode;
use evgenium_link_rs::crypto::CipherKind;
use evgenium_link_rs::engine::{run_tunnel, StripeMode, TunnelConfig};
use evgenium_link_rs::probe::{run_probe, ProbeConfig};
use evgenium_link_rs::tun::parse_cidr;
use evgenium_link_rs::wire::RESERVED_R3_PROTOCOLS;
use std::net::{Ipv4Addr, SocketAddr};
use std::path::PathBuf;

#[derive(Parser)]
#[command(
    name = "evgenium-link-rs",
    version,
    about = "High-throughput multi-protocol raw IPv4 AEAD striped interserver tunnel"
)]
struct Cli {
    #[command(subcommand)]
    command: Commands,
}

#[derive(Subcommand)]
enum Commands {
    /// Run the encrypted interserver TUN tunnel
    Tunnel {
        #[arg(long, default_value = "raw")]
        transport: String,
        #[arg(long)]
        local_ip: Ipv4Addr,
        #[arg(long)]
        peer_ip: Ipv4Addr,
        #[arg(long, default_value = "142")]
        protocols: String,
        #[arg(long)]
        fec_proto: Option<u8>,
        #[arg(long, default_value_t = 42000)]
        udp_local_base_port: u16,
        #[arg(long, default_value_t = 42000)]
        udp_peer_base_port: u16,
        #[arg(long, default_value = "evg-link-rs")]
        tun: String,
        #[arg(long)]
        netns: Option<String>,
        #[arg(long)]
        tun_cidr: Option<String>,
        #[arg(long, default_value_t = 1440)]
        mtu: u16,
        #[arg(long, default_value_t = 4096)]
        txqueuelen: i32,
        #[arg(long, default_value_t = 2)]
        queues: usize,
        #[arg(long, default_value_t = 16)]
        socket_buf_mb: usize,
        #[arg(long, default_value = "per-flow")]
        stripe: String,
        #[arg(long, default_value_t = 0)]
        reorder_window_ms: u64,
        #[arg(long, default_value_t = 0)]
        fec_k: usize,
        #[arg(long, default_value_t = 2)]
        fec_flush_ms: u64,
        #[arg(long, default_value = "aes-128-gcm")]
        cipher: String,
        #[arg(long)]
        psk: String,
        #[arg(long)]
        stats_file: Option<PathBuf>,
        #[arg(long)]
        metrics: Option<String>,
        #[arg(long)]
        duration_secs: Option<u64>,
        #[arg(long, default_value_t = false)]
        allow_reserved_proto: bool,
    },
    /// Probe candidate IPv4 protocols bidirectionally for reachability, loss, and RTT
    Probe {
        #[arg(long)]
        mode: String,
        #[arg(long, default_value = "raw")]
        transport: String,
        #[arg(long)]
        local_ip: Ipv4Addr,
        #[arg(long)]
        peer_ip: Ipv4Addr,
        #[arg(long, alias = "probe-protocols")]
        protocols: String,
        #[arg(long, default_value_t = 43000)]
        udp_local_base_port: u16,
        #[arg(long, default_value_t = 43000)]
        udp_peer_base_port: u16,
        #[arg(long)]
        psk: String,
        #[arg(long, default_value_t = 20)]
        count: usize,
        #[arg(long, default_value_t = 128)]
        pkt_size: usize,
        #[arg(long, default_value_t = 10)]
        gap_ms: u64,
        #[arg(long, default_value_t = 1500)]
        timeout_ms: u64,
        #[arg(long)]
        duration_secs: Option<u64>,
        #[arg(long, default_value_t = false)]
        json: bool,
        #[arg(long, default_value_t = false)]
        allow_reserved_proto: bool,
    },
    /// Built-in TCP/UDP throughput benchmark (for inner-netns & loopback measurement)
    Bench {
        #[arg(long)]
        mode: String,
        #[arg(long)]
        listen: Option<SocketAddr>,
        #[arg(long)]
        remote: Option<SocketAddr>,
        #[arg(long, default_value = "tcp")]
        proto: String,
        #[arg(long, default_value_t = 4)]
        streams: usize,
        #[arg(long, default_value_t = 10)]
        duration: u64,
        #[arg(long, default_value_t = false)]
        reverse: bool,
        #[arg(long)]
        congestion: Option<String>,
        #[arg(long, default_value_t = 0)]
        rate_mbps: u64,
        #[arg(long, default_value_t = 1380)]
        pkt_size: usize,
        #[arg(long, default_value_t = false)]
        json: bool,
    },
    /// Benchmark local CPU AEAD + XOR FEC throughput ceiling
    CpuBench {
        #[arg(long, default_value_t = 1400)]
        pkt_size: usize,
        #[arg(long, default_value_t = 1)]
        threads: usize,
        #[arg(long, default_value_t = 2)]
        duration: u64,
        #[arg(long, default_value_t = false)]
        json: bool,
    },
}

fn parse_protocols(s: &str, allow_reserved: bool) -> Result<Vec<u8>> {
    let mut out = Vec::new();
    for tok in s.split(',') {
        let t = tok.trim();
        if t.is_empty() {
            continue;
        }
        let p: u8 = t.parse()?;
        if !allow_reserved && RESERVED_R3_PROTOCOLS.contains(&p) {
            bail!(
                "refusing R3-reserved protocol {p} (47=evg-gre-wan, 253/254=evg-aead-user); pass --allow-reserved-proto only if explicitly intended"
            );
        }
        if !out.contains(&p) {
            out.push(p);
        }
    }
    if out.is_empty() {
        bail!("empty protocol list");
    }
    Ok(out)
}

fn main() -> Result<()> {
    let cli = Cli::parse();
    match cli.command {
        Commands::Tunnel {
            transport,
            local_ip,
            peer_ip,
            protocols,
            fec_proto,
            udp_local_base_port,
            udp_peer_base_port,
            tun,
            netns,
            tun_cidr,
            mtu,
            txqueuelen,
            queues,
            socket_buf_mb,
            stripe,
            reorder_window_ms,
            fec_k,
            fec_flush_ms,
            cipher,
            psk,
            stats_file,
            metrics,
            duration_secs,
            allow_reserved_proto,
        } => {
            let protos = parse_protocols(&protocols, allow_reserved_proto)?;
            if let Some(fp) = fec_proto {
                if !allow_reserved_proto && RESERVED_R3_PROTOCOLS.contains(&fp) {
                    bail!("refusing R3-reserved FEC protocol {fp}");
                }
            }
            let cidr = match tun_cidr {
                Some(ref c) => Some(parse_cidr(c)?),
                None => None,
            };
            run_tunnel(TunnelConfig {
                transport: TransportMode::parse(&transport)?,
                local_ip,
                peer_ip,
                protocols: protos,
                fec_proto,
                udp_local_base_port,
                udp_peer_base_port,
                tun_name: tun,
                netns,
                tun_cidr: cidr,
                mtu,
                txqueuelen,
                queues,
                socket_buf_mb,
                stripe: StripeMode::parse(&stripe)?,
                reorder_window_ms,
                fec_k,
                fec_flush_ms,
                cipher: CipherKind::parse(&cipher)?,
                psk,
                stats_file,
                metrics_addr: metrics,
                duration_secs,
            })
        }
        Commands::Probe {
            mode,
            transport,
            local_ip,
            peer_ip,
            protocols,
            udp_local_base_port,
            udp_peer_base_port,
            psk,
            count,
            pkt_size,
            gap_ms,
            timeout_ms,
            duration_secs,
            json,
            allow_reserved_proto,
        } => {
            let is_server = match mode.trim().to_ascii_lowercase().as_str() {
                "server" => true,
                "client" => false,
                other => bail!("unsupported probe mode '{other}', expected server | client"),
            };
            run_probe(ProbeConfig {
                is_server,
                transport: TransportMode::parse(&transport)?,
                local_ip,
                peer_ip,
                protocols: parse_protocols(&protocols, allow_reserved_proto)?,
                udp_local_base_port,
                udp_peer_base_port,
                psk,
                count,
                pkt_size,
                gap_ms,
                timeout_ms,
                duration_secs,
                json_output: json,
            })
        }
        Commands::Bench {
            mode,
            listen,
            remote,
            proto,
            streams,
            duration,
            reverse,
            congestion,
            rate_mbps,
            pkt_size,
            json,
        } => match mode.trim().to_ascii_lowercase().as_str() {
            "server" => {
                let addr =
                    listen.ok_or_else(|| anyhow::anyhow!("--listen required in server mode"))?;
                run_bench_server(addr)
            }
            "client" => {
                let addr =
                    remote.ok_or_else(|| anyhow::anyhow!("--remote required in client mode"))?;
                run_bench_client(
                    addr,
                    BenchProto::parse(&proto)?,
                    streams,
                    duration,
                    reverse,
                    congestion.as_deref(),
                    rate_mbps,
                    pkt_size,
                    json,
                )?;
                Ok(())
            }
            other => bail!("unsupported bench mode '{other}', expected server | client"),
        },
        Commands::CpuBench {
            pkt_size,
            threads,
            duration,
            json,
        } => run_cpu_bench(pkt_size, threads, duration, json),
    }
}
