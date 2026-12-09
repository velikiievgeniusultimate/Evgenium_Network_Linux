use evgenium_link_rs::bench::{run_bench_client, run_bench_server, BenchProto};
use evgenium_link_rs::carrier::TransportMode;
use evgenium_link_rs::probe::{run_probe, ProbeConfig};
use std::net::{Ipv4Addr, SocketAddr, TcpListener, TcpStream, UdpSocket};
use std::process::Command;
use std::time::{Duration, Instant};

fn find_free_udp_block(count: u16) -> u16 {
    for base in (45000u16..58000).step_by(count as usize) {
        let mut socks = Vec::new();
        let mut ok = true;
        for offset in 0..count {
            match UdpSocket::bind(("127.0.0.1", base + offset)) {
                Ok(s) => socks.push(s),
                Err(_) => {
                    ok = false;
                    break;
                }
            }
        }
        if ok {
            return base;
        }
    }
    panic!("failed to find {count} contiguous free UDP ports");
}

fn find_free_tcp_udp_port() -> u16 {
    for _ in 0..100 {
        let l = TcpListener::bind("127.0.0.1:0").unwrap();
        let port = l.local_addr().unwrap().port();
        if let Ok(u) = UdpSocket::bind(("127.0.0.1", port)) {
            drop(u);
            drop(l);
            return port;
        }
    }
    panic!("failed to find dual free TCP+UDP port");
}

#[test]
fn udp_probe_client_server_roundtrip() {
    let base = find_free_udp_block(6);
    let srv_base = base;
    let cli_base = base + 3;
    let lo = Ipv4Addr::new(127, 0, 0, 1);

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
        .unwrap();
    });

    std::thread::sleep(Duration::from_millis(120));

    run_probe(ProbeConfig {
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
    })
    .unwrap();

    srv.join().unwrap();
}

#[test]
fn bench_tcp_and_udp_loopback() {
    let port = find_free_tcp_udp_port();
    let addr: SocketAddr = format!("127.0.0.1:{port}").parse().unwrap();
    std::thread::spawn(move || {
        let _ = run_bench_server(addr);
    });

    let deadline = Instant::now() + Duration::from_secs(2);
    while Instant::now() < deadline {
        if TcpStream::connect(addr).is_ok() {
            break;
        }
        std::thread::sleep(Duration::from_millis(20));
    }

    let tcp_rep =
        run_bench_client(addr, BenchProto::Tcp, 2, 1, false, None, 0, 1380, false).unwrap();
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
