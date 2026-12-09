use std::fs;
use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream, UdpSocket};
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::time::{Duration, SystemTime, UNIX_EPOCH};

fn bin_path() -> &'static str {
    env!("CARGO_BIN_EXE_evgenium-tunnel-rs")
}

struct TempDir {
    path: PathBuf,
}

impl TempDir {
    fn new(prefix: &str) -> Self {
        let nanos = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        let path = std::env::temp_dir().join(format!("{prefix}_{}_{}", std::process::id(), nanos));
        fs::create_dir_all(&path).unwrap();
        Self { path }
    }
}

impl Drop for TempDir {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.path);
    }
}

struct ChildGuard(Child);

impl Drop for ChildGuard {
    fn drop(&mut self) {
        let _ = self.0.kill();
        let _ = self.0.wait();
    }
}

fn free_tcp_port() -> u16 {
    let l = TcpListener::bind("127.0.0.1:0").unwrap();
    l.local_addr().unwrap().port()
}

fn free_udp_port() -> u16 {
    let s = UdpSocket::bind("127.0.0.1:0").unwrap();
    s.local_addr().unwrap().port()
}

fn run_openssl(args: &[&str]) {
    let out = Command::new("openssl").args(args).output().unwrap();
    assert!(
        out.status.success(),
        "openssl {:?} failed: {}",
        args,
        String::from_utf8_lossy(&out.stderr)
    );
}

struct PkiFixture {
    ca_cert: PathBuf,
    ca_key: PathBuf,
    ca_conf: PathBuf,
    server_cert: PathBuf,
    server_key: PathBuf,
    client1_cert: PathBuf,
    client1_key: PathBuf,
    client2_cert: PathBuf,
    client2_key: PathBuf,
    rogue_cert: PathBuf,
    rogue_key: PathBuf,
    crl_pem: PathBuf,
}

fn build_pki(dir: &Path) -> PkiFixture {
    let ca_cert = dir.join("ca.pem");
    let ca_key = dir.join("ca.key");
    let ca_conf = dir.join("ca.conf");
    let index_txt = dir.join("index.txt");
    let serial_txt = dir.join("serial");
    let crlnumber_txt = dir.join("crlnumber");
    let newcerts = dir.join("newcerts");
    fs::create_dir_all(&newcerts).unwrap();
    fs::write(&index_txt, "").unwrap();
    fs::write(&serial_txt, "1000\n").unwrap();
    fs::write(&crlnumber_txt, "1000\n").unwrap();

    fs::write(
        &ca_conf,
        format!(
            "[ca]\ndefault_ca = CA_default\n\
             [CA_default]\ndir = {}\nnew_certs_dir = $dir/newcerts\n\
             database = $dir/index.txt\nserial = $dir/serial\ncrlnumber = $dir/crlnumber\n\
             certificate = $dir/ca.pem\nprivate_key = $dir/ca.key\n\
             default_md = sha256\ndefault_days = 365\ndefault_crl_days = 30\n\
             policy = policy_any\n\
             [policy_any]\ncommonName = supplied\n",
            dir.display()
        ),
    )
    .unwrap();

    // Generate CA
    run_openssl(&[
        "req",
        "-x509",
        "-newkey",
        "ec",
        "-pkeyopt",
        "ec_paramgen_curve:P-256",
        "-nodes",
        "-keyout",
        ca_key.to_str().unwrap(),
        "-out",
        ca_cert.to_str().unwrap(),
        "-days",
        "365",
        "-subj",
        "/CN=Evgenium-Test-CA",
    ]);

    // Server cert with SAN IP:127.0.0.1 & EKU=serverAuth
    let server_key = dir.join("server.key");
    let server_csr = dir.join("server.csr");
    let server_cert = dir.join("server.pem");
    let server_ext = dir.join("server.ext");
    fs::write(
        &server_ext,
        "basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth\nsubjectAltName=IP:127.0.0.1,DNS:localhost\n",
    )
    .unwrap();
    run_openssl(&[
        "req",
        "-newkey",
        "ec",
        "-pkeyopt",
        "ec_paramgen_curve:P-256",
        "-nodes",
        "-keyout",
        server_key.to_str().unwrap(),
        "-out",
        server_csr.to_str().unwrap(),
        "-subj",
        "/CN=localhost",
    ]);
    run_openssl(&[
        "ca",
        "-batch",
        "-notext",
        "-config",
        ca_conf.to_str().unwrap(),
        "-extfile",
        server_ext.to_str().unwrap(),
        "-in",
        server_csr.to_str().unwrap(),
        "-out",
        server_cert.to_str().unwrap(),
    ]);

    // Client 1 & Client 2
    let client_ext = dir.join("client.ext");
    fs::write(
        &client_ext,
        "basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=clientAuth\n",
    )
    .unwrap();

    let mk_client = |name: &str, cn: &str| -> (PathBuf, PathBuf) {
        let k = dir.join(format!("{name}.key"));
        let csr = dir.join(format!("{name}.csr"));
        let c = dir.join(format!("{name}.pem"));
        run_openssl(&[
            "req",
            "-newkey",
            "ec",
            "-pkeyopt",
            "ec_paramgen_curve:P-256",
            "-nodes",
            "-keyout",
            k.to_str().unwrap(),
            "-out",
            csr.to_str().unwrap(),
            "-subj",
            &format!("/CN={cn}"),
        ]);
        run_openssl(&[
            "ca",
            "-batch",
            "-notext",
            "-config",
            ca_conf.to_str().unwrap(),
            "-extfile",
            client_ext.to_str().unwrap(),
            "-in",
            csr.to_str().unwrap(),
            "-out",
            c.to_str().unwrap(),
        ]);
        (c, k)
    };

    let (client1_cert, client1_key) = mk_client("client1", "device-111111111111111111111111");
    let (client2_cert, client2_key) = mk_client("client2", "device-222222222222222222222222");

    // Rogue self-signed client cert
    let rogue_cert = dir.join("rogue.pem");
    let rogue_key = dir.join("rogue.key");
    run_openssl(&[
        "req",
        "-x509",
        "-newkey",
        "ec",
        "-pkeyopt",
        "ec_paramgen_curve:P-256",
        "-nodes",
        "-keyout",
        rogue_key.to_str().unwrap(),
        "-out",
        rogue_cert.to_str().unwrap(),
        "-days",
        "30",
        "-subj",
        "/CN=device-999999999999999999999999",
    ]);

    // Initial empty valid CRL
    let crl_pem = dir.join("devices.pem");
    run_openssl(&[
        "ca",
        "-batch",
        "-config",
        ca_conf.to_str().unwrap(),
        "-gencrl",
        "-out",
        crl_pem.to_str().unwrap(),
    ]);

    PkiFixture {
        ca_cert,
        ca_key,
        ca_conf,
        server_cert,
        server_key,
        client1_cert,
        client1_key,
        client2_cert,
        client2_key,
        rogue_cert,
        rogue_key,
        crl_pem,
    }
}

fn spawn_echo_server(sock: UdpSocket) {
    std::thread::spawn(move || {
        let mut buf = [0u8; 65535];
        while let Ok((n, peer)) = sock.recv_from(&mut buf) {
            let _ = sock.send_to(&buf[..n], peer);
        }
    });
}

#[test]
fn integration_v2_and_v1_roundtrip_and_metrics() {
    let tmp = TempDir::new("evg_rs_int");
    let pki = build_pki(&tmp.path);

    let echo = UdpSocket::bind("127.0.0.1:0").unwrap();
    let echo_port = echo.local_addr().unwrap().port();
    spawn_echo_server(echo);

    let tls_port = free_tcp_port();
    let metrics_port = free_tcp_port();
    let cli_v2_udp = free_udp_port();
    let cli_v1_udp = free_udp_port();

    let _srv = ChildGuard(
        Command::new(bin_path())
            .args([
                "--mode",
                "server",
                "--listen",
                &format!("127.0.0.1:{tls_port}"),
                "--remote",
                &format!("127.0.0.1:{echo_port}"),
                "--cert",
                pki.server_cert.to_str().unwrap(),
                "--key",
                pki.server_key.to_str().unwrap(),
                "--ca",
                pki.ca_cert.to_str().unwrap(),
                "--metrics",
                &format!("127.0.0.1:{metrics_port}"),
            ])
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .spawn()
            .unwrap(),
    );
    std::thread::sleep(Duration::from_millis(300));

    let _cli_v2 = ChildGuard(
        Command::new(bin_path())
            .args([
                "--mode",
                "client",
                "--listen",
                &format!("127.0.0.1:{cli_v2_udp}"),
                "--remote",
                &format!("127.0.0.1:{tls_port}"),
                "--cert",
                pki.client1_cert.to_str().unwrap(),
                "--key",
                pki.client1_key.to_str().unwrap(),
                "--ca",
                pki.ca_cert.to_str().unwrap(),
            ])
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .spawn()
            .unwrap(),
    );

    let _cli_v1 = ChildGuard(
        Command::new(bin_path())
            .args([
                "--mode",
                "client",
                "--listen",
                &format!("127.0.0.1:{cli_v1_udp}"),
                "--remote",
                &format!("127.0.0.1:{tls_port}"),
                "--cert",
                pki.client2_cert.to_str().unwrap(),
                "--key",
                pki.client2_key.to_str().unwrap(),
                "--ca",
                pki.ca_cert.to_str().unwrap(),
                "--alpn",
                "v1",
            ])
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .spawn()
            .unwrap(),
    );

    std::thread::sleep(Duration::from_millis(400));

    // V2 supports jumbo UDP payloads (> 4096 bytes)
    let sender_v2 = UdpSocket::bind("127.0.0.1:0").unwrap();
    sender_v2
        .set_read_timeout(Some(Duration::from_secs(3)))
        .unwrap();
    let big_payload = vec![0xABu8; 8192];
    sender_v2
        .send_to(&big_payload, format!("127.0.0.1:{cli_v2_udp}"))
        .unwrap();
    let mut recv_buf = vec![0u8; 16384];
    let (n, _) = sender_v2.recv_from(&mut recv_buf).unwrap();
    assert_eq!(&recv_buf[..n], &big_payload[..]);

    // V1 fallback roundtrip
    let sender_v1 = UdpSocket::bind("127.0.0.1:0").unwrap();
    sender_v1
        .set_read_timeout(Some(Duration::from_secs(3)))
        .unwrap();
    sender_v1
        .send_to(b"v1-compat-ping", format!("127.0.0.1:{cli_v1_udp}"))
        .unwrap();
    let (n1, _) = sender_v1.recv_from(&mut recv_buf).unwrap();
    assert_eq!(&recv_buf[..n1], b"v1-compat-ping");

    // Metrics & health HTTP checks
    let mut conn = TcpStream::connect(format!("127.0.0.1:{metrics_port}")).unwrap();
    conn.write_all(b"GET /metrics HTTP/1.1\r\nHost: localhost\r\n\r\n")
        .unwrap();
    let mut resp = String::new();
    conn.read_to_string(&mut resp).unwrap();
    assert!(resp.contains("200 OK"));
    assert!(resp.contains("evgenium_tunnel_active_sessions{mode=\"server\"} 2"));

    let mut hconn = TcpStream::connect(format!("127.0.0.1:{metrics_port}")).unwrap();
    hconn
        .write_all(b"GET /health HTTP/1.1\r\nHost: localhost\r\n\r\n")
        .unwrap();
    let mut hresp = String::new();
    hconn.read_to_string(&mut hresp).unwrap();
    assert!(hresp.contains("200 OK"));
    assert!(hresp.contains("\"status\":\"ok\""));
}

#[test]
fn integration_crl_hot_reload_revokes_only_target_client() {
    let tmp = TempDir::new("evg_rs_crl");
    let pki = build_pki(&tmp.path);

    let echo = UdpSocket::bind("127.0.0.1:0").unwrap();
    let echo_port = echo.local_addr().unwrap().port();
    spawn_echo_server(echo);

    let tls_port = free_tcp_port();
    let c1_udp = free_udp_port();
    let c2_udp = free_udp_port();
    let rogue_udp = free_udp_port();

    let _srv = ChildGuard(
        Command::new(bin_path())
            .args([
                "--mode",
                "server",
                "--listen",
                &format!("127.0.0.1:{tls_port}"),
                "--remote",
                &format!("127.0.0.1:{echo_port}"),
                "--cert",
                pki.server_cert.to_str().unwrap(),
                "--key",
                pki.server_key.to_str().unwrap(),
                "--ca",
                pki.ca_cert.to_str().unwrap(),
                "--crl",
                pki.crl_pem.to_str().unwrap(),
                "--peer-cn-regex",
                r"^device-[a-f0-9]{24}$",
            ])
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .spawn()
            .unwrap(),
    );
    std::thread::sleep(Duration::from_millis(300));

    let _c1 = ChildGuard(
        Command::new(bin_path())
            .args([
                "--mode",
                "client",
                "--listen",
                &format!("127.0.0.1:{c1_udp}"),
                "--remote",
                &format!("127.0.0.1:{tls_port}"),
                "--cert",
                pki.client1_cert.to_str().unwrap(),
                "--key",
                pki.client1_key.to_str().unwrap(),
                "--ca",
                pki.ca_cert.to_str().unwrap(),
            ])
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .spawn()
            .unwrap(),
    );

    let _c2 = ChildGuard(
        Command::new(bin_path())
            .args([
                "--mode",
                "client",
                "--listen",
                &format!("127.0.0.1:{c2_udp}"),
                "--remote",
                &format!("127.0.0.1:{tls_port}"),
                "--cert",
                pki.client2_cert.to_str().unwrap(),
                "--key",
                pki.client2_key.to_str().unwrap(),
                "--ca",
                pki.ca_cert.to_str().unwrap(),
            ])
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .spawn()
            .unwrap(),
    );

    let _rogue = ChildGuard(
        Command::new(bin_path())
            .args([
                "--mode",
                "client",
                "--listen",
                &format!("127.0.0.1:{rogue_udp}"),
                "--remote",
                &format!("127.0.0.1:{tls_port}"),
                "--cert",
                pki.rogue_cert.to_str().unwrap(),
                "--key",
                pki.rogue_key.to_str().unwrap(),
                "--ca",
                pki.ca_cert.to_str().unwrap(),
            ])
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .spawn()
            .unwrap(),
    );

    std::thread::sleep(Duration::from_millis(450));

    let u1 = UdpSocket::bind("127.0.0.1:0").unwrap();
    u1.set_read_timeout(Some(Duration::from_millis(800)))
        .unwrap();
    let u2 = UdpSocket::bind("127.0.0.1:0").unwrap();
    u2.set_read_timeout(Some(Duration::from_millis(800)))
        .unwrap();
    let ur = UdpSocket::bind("127.0.0.1:0").unwrap();
    ur.set_read_timeout(Some(Duration::from_millis(500)))
        .unwrap();

    let mut buf = [0u8; 256];
    u1.send_to(b"c1-before", format!("127.0.0.1:{c1_udp}"))
        .unwrap();
    let (n1, _) = u1.recv_from(&mut buf).unwrap();
    assert_eq!(&buf[..n1], b"c1-before");

    u2.send_to(b"c2-before", format!("127.0.0.1:{c2_udp}"))
        .unwrap();
    let (n2, _) = u2.recv_from(&mut buf).unwrap();
    assert_eq!(&buf[..n2], b"c2-before");

    // Rogue client rejected
    ur.send_to(b"rogue", format!("127.0.0.1:{rogue_udp}"))
        .unwrap();
    assert!(ur.recv_from(&mut buf).is_err());

    // Revoke client1 and atomically update devices.pem
    run_openssl(&[
        "ca",
        "-batch",
        "-config",
        pki.ca_conf.to_str().unwrap(),
        "-revoke",
        pki.client1_cert.to_str().unwrap(),
    ]);
    let crl_tmp = tmp.path.join("devices.pem.new");
    run_openssl(&[
        "ca",
        "-batch",
        "-config",
        pki.ca_conf.to_str().unwrap(),
        "-gencrl",
        "-out",
        crl_tmp.to_str().unwrap(),
    ]);
    fs::rename(&crl_tmp, &pki.crl_pem).unwrap();

    // Wait for 2s CRL watcher to reload
    std::thread::sleep(Duration::from_millis(2500));

    // Client1 must now be revoked & disconnected
    u1.send_to(b"c1-after", format!("127.0.0.1:{c1_udp}"))
        .unwrap();
    assert!(
        u1.recv_from(&mut buf).is_err(),
        "Revoked client1 still passed traffic after CRL hot-reload"
    );

    // Client2 must remain connected seamlessly
    u2.send_to(b"c2-after", format!("127.0.0.1:{c2_udp}"))
        .unwrap();
    let (n2_after, _) = u2.recv_from(&mut buf).unwrap();
    assert_eq!(&buf[..n2_after], b"c2-after");

    // Verify forged/invalid CRL fails closed at startup
    let bad_crl = tmp.path.join("bad_crl.pem");
    fs::write(&bad_crl, "not a valid crl").unwrap();
    let bad_status = Command::new(bin_path())
        .args([
            "--mode",
            "server",
            "--listen",
            "127.0.0.1:0",
            "--remote",
            "127.0.0.1:4500",
            "--cert",
            pki.server_cert.to_str().unwrap(),
            "--key",
            pki.server_key.to_str().unwrap(),
            "--ca",
            pki.ca_cert.to_str().unwrap(),
            "--crl",
            bad_crl.to_str().unwrap(),
        ])
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .status()
        .unwrap();
    assert!(!bad_status.success());
    let _ = pki.ca_key;
}
