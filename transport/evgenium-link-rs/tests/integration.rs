use evgenium_link_rs::bench::{run_bench_client, run_bench_server, BenchProto};
use evgenium_link_rs::carrier::TransportMode;
use evgenium_link_rs::probe::{run_probe, ProbeConfig};
use std::io::ErrorKind;
use std::net::{Ipv4Addr, SocketAddr, TcpListener, TcpStream, UdpSocket};
use std::process::Command;
use std::sync::Mutex;
use std::time::{Duration, Instant};

const PORT_POOL_START: u16 = 20_000;
const PORT_POOL_END: u16 = 32_000;

static PORT_CURSOR: Mutex<Option<u16>> = Mutex::new(None);

fn linux_ephemeral_range() -> (u16, u16) {
    if let Ok(text) = std::fs::read_to_string("/proc/sys/net/ipv4/ip_local_port_range") {
        let mut parts = text.split_whitespace();
        if let (Some(lo), Some(hi)) = (
            parts.next().and_then(|s| s.parse::<u16>().ok()),
            parts.next().and_then(|s| s.parse::<u16>().ok()),
        ) {
            if lo <= hi {
                return (lo, hi);
            }
        }
    }
    (32_768, 60_999)
}

fn is_ephemeral(port: u16, eph: (u16, u16)) -> bool {
    port >= eph.0 && port <= eph.1
}

fn candidate_ports_outside_ephemeral(count: u16) -> (u16, u16, (u16, u16)) {
    let eph = linux_ephemeral_range();
    if PORT_POOL_END <= eph.0 && (PORT_POOL_END - PORT_POOL_START) >= count {
        (PORT_POOL_START, PORT_POOL_END, eph)
    } else {
        (10_000, 65_000, eph)
    }
}

fn is_addr_in_use(err: &anyhow::Error) -> bool {
    err.chain().any(|cause| {
        cause
            .downcast_ref::<std::io::Error>()
            .is_some_and(|io_err| io_err.kind() == ErrorKind::AddrInUse)
    })
}

fn is_connection_refused(err: &anyhow::Error) -> bool {
    err.chain().any(|cause| {
        cause
            .downcast_ref::<std::io::Error>()
            .is_some_and(|io_err| io_err.kind() == ErrorKind::ConnectionRefused)
    })
}

fn find_free_udp_block(count: u16) -> u16 {
    assert!(count > 0, "port block size must be positive");
    let (pool_start, pool_end, eph) = candidate_ports_outside_ephemeral(count);
    let pool_len = u32::from(pool_end - pool_start);
    let mut guard = PORT_CURSOR.lock().unwrap_or_else(|e| e.into_inner());
    let cursor = guard
        .get_or_insert_with(|| ((std::process::id() as u32).wrapping_mul(257) % pool_len) as u16);
    let start_offset = u32::from(*cursor) % pool_len;

    let mut step = 0u32;
    while step < pool_len {
        let offset = (start_offset + step) % pool_len;
        let base = pool_start + offset as u16;
        if base > pool_end - count {
            step += u32::from(pool_end - base);
            continue;
        }
        if (0..count).any(|o| is_ephemeral(base + o, eph)) {
            step += u32::from(count);
            continue;
        }
        let mut socks = Vec::with_capacity(count as usize);
        let mut ok = true;
        for o in 0..count {
            match UdpSocket::bind(("127.0.0.1", base + o)) {
                Ok(s) => socks.push(s),
                Err(_) => {
                    ok = false;
                    break;
                }
            }
        }
        if ok {
            *cursor = ((offset + u32::from(count)) % pool_len) as u16;
            return base;
        }
        step += u32::from(count);
    }
    panic!("failed to find {count} contiguous free UDP ports");
}

fn find_free_tcp_udp_port() -> u16 {
    let (pool_start, pool_end, eph) = candidate_ports_outside_ephemeral(1);
    let pool_len = u32::from(pool_end - pool_start);
    let mut guard = PORT_CURSOR.lock().unwrap_or_else(|e| e.into_inner());
    let cursor = guard
        .get_or_insert_with(|| ((std::process::id() as u32).wrapping_mul(257) % pool_len) as u16);
    let start_offset = u32::from(*cursor) % pool_len;

    for step in 0..pool_len {
        let offset = (start_offset + step) % pool_len;
        let port = pool_start + offset as u16;
        if is_ephemeral(port, eph) {
            continue;
        }
        if let Ok(l) = TcpListener::bind(("127.0.0.1", port)) {
            if let Ok(u) = UdpSocket::bind(("127.0.0.1", port)) {
                drop(u);
                drop(l);
                *cursor = ((offset + 1) % pool_len) as u16;
                return port;
            }
        }
    }
    panic!("failed to find dual free TCP+UDP port");
}

#[test]
fn udp_probe_client_server_roundtrip() {
    let lo = Ipv4Addr::new(127, 0, 0, 1);
    const MAX_ATTEMPTS: usize = 8;

    for attempt in 1..=MAX_ATTEMPTS {
        let base = find_free_udp_block(6);
        let srv_base = base;
        let cli_base = base + 3;

        let srv = std::thread::spawn(move || {
            run_probe(ProbeConfig {
                is_server: true,
                transport: TransportMode::Udp,
                local_ip: lo,
                peer_ip: lo,
                protocols: vec![142, 103, 41],
                udp_local_base_port: srv_base,
                udp_peer_base_port: cli_base,
                psk: "integration-probe-psk".to_string(),
                count: 5,
                pkt_size: 128,
                gap_ms: 2,
                timeout_ms: 800,
                duration_secs: Some(2),
                json_output: false,
            })
        });

        let wait_deadline = Instant::now() + Duration::from_millis(120);
        while Instant::now() < wait_deadline && !srv.is_finished() {
            std::thread::sleep(Duration::from_millis(10));
        }
        if srv.is_finished() {
            match srv.join().unwrap() {
                Err(e) if is_addr_in_use(&e) && attempt < MAX_ATTEMPTS => continue,
                Err(e) => panic!("probe server failed: {e:#}"),
                Ok(()) => panic!("probe server exited prematurely before client ran"),
            }
        }

        let cli_res = run_probe(ProbeConfig {
            is_server: false,
            transport: TransportMode::Udp,
            local_ip: lo,
            peer_ip: lo,
            protocols: vec![142, 103, 41],
            udp_local_base_port: cli_base,
            udp_peer_base_port: srv_base,
            psk: "integration-probe-psk".to_string(),
            count: 5,
            pkt_size: 128,
            gap_ms: 2,
            timeout_ms: 800,
            duration_secs: None,
            json_output: true,
        });

        let srv_res = srv.join().unwrap();
        match (cli_res, srv_res) {
            (Ok(()), Ok(())) => return,
            (Err(e), _) | (_, Err(e)) if is_addr_in_use(&e) && attempt < MAX_ATTEMPTS => continue,
            (Err(e), _) => panic!("probe client failed: {e:#}"),
            (_, Err(e)) => panic!("probe server failed: {e:#}"),
        }
    }
    unreachable!("exhausted MAX_ATTEMPTS retrying AddrInUse");
}

#[test]
fn bench_tcp_and_udp_loopback() {
    const MAX_ATTEMPTS: usize = 8;
    let mut bound_addr = None;
    let mut srv_handle = None;

    for attempt in 1..=MAX_ATTEMPTS {
        let port = find_free_tcp_udp_port();
        let addr: SocketAddr = format!("127.0.0.1:{port}").parse().unwrap();
        let mut srv = Some(std::thread::spawn(move || run_bench_server(addr)));

        let deadline = Instant::now() + Duration::from_secs(2);
        let mut connected = false;
        let mut retry_addr = false;
        while Instant::now() < deadline {
            if srv.as_ref().is_some_and(|h| h.is_finished()) {
                match srv.take().unwrap().join().unwrap() {
                    Err(e) if is_addr_in_use(&e) && attempt < MAX_ATTEMPTS => {
                        retry_addr = true;
                        break;
                    }
                    Err(e) => panic!("bench server failed: {e:#}"),
                    Ok(()) => panic!("bench server exited unexpectedly"),
                }
            }
            if TcpStream::connect(addr).is_ok() {
                if srv.as_ref().is_some_and(|h| h.is_finished()) {
                    match srv.take().unwrap().join().unwrap() {
                        Err(e) if is_addr_in_use(&e) && attempt < MAX_ATTEMPTS => {
                            retry_addr = true;
                            break;
                        }
                        Err(e) => panic!("bench server failed: {e:#}"),
                        Ok(()) => panic!("bench server exited unexpectedly"),
                    }
                }
                connected = true;
                break;
            }
            std::thread::sleep(Duration::from_millis(20));
        }
        if retry_addr {
            continue;
        }
        assert!(connected, "timed out waiting for bench server on {addr}");
        bound_addr = Some(addr);
        srv_handle = srv;
        break;
    }

    let addr = bound_addr.expect("failed to start bench server");
    let srv_handle = srv_handle.expect("missing bench server handle");
    let mut tcp_rep = None;
    for attempt in 1..=3 {
        match run_bench_client(addr, BenchProto::Tcp, 2, 1, false, None, 0, 1380, false) {
            Ok(rep) => {
                tcp_rep = Some(rep);
                break;
            }
            Err(e) if is_connection_refused(&e) && !srv_handle.is_finished() && attempt < 3 => {
                std::thread::sleep(Duration::from_millis(20));
            }
            Err(e) => {
                panic!("run_bench_client TCP failed on {addr}: {e:#}");
            }
        }
    }
    let tcp_rep = tcp_rep.expect("bench TCP client failed");
    assert!(tcp_rep.tx_bytes > 0);
    assert!(tcp_rep.tx_mbps > 10.0);

    let udp_rep =
        run_bench_client(addr, BenchProto::Udp, 1, 1, false, None, 20, 1200, false).unwrap();
    assert!(udp_rep.tx_bytes > 0);
    assert!(udp_rep.rx_bytes > 0);
}

#[test]
fn cli_rejects_r3_reserved_protocols() {
    let bin = env!("CARGO_BIN_EXE_evgenium-link-rs");
    for proto in ["47", "253", "254", "142,47"] {
        let out = Command::new(bin)
            .args([
                "probe",
                "--mode",
                "client",
                "--local-ip",
                "127.0.0.1",
                "--peer-ip",
                "127.0.0.1",
                "--protocols",
                proto,
                "--psk",
                "test",
            ])
            .output()
            .unwrap();
        assert!(
            !out.status.success(),
            "expected failure for reserved proto {proto}"
        );
        let stderr = String::from_utf8_lossy(&out.stderr);
        assert!(
            stderr.contains("R3-reserved"),
            "unexpected stderr for {proto}: {stderr}"
        );
    }
}
