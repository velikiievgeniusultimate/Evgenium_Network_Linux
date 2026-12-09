use crate::cli::AlpnMode;
use crate::metrics::Metrics;
use anyhow::{anyhow, bail, Context, Result};
use regex::Regex;
use ring::digest::{digest, SHA256};
use rustls::client::Resumption;
use rustls::crypto::{ring as rustls_ring, CryptoProvider};
use rustls::server::danger::{ClientCertVerified, ClientCertVerifier};
use rustls::server::{NoServerSessionStorage, WebPkiClientVerifier};
use rustls::version::TLS13;
use rustls::{
    CertificateError, ClientConfig, DigitallySignedStruct, DistinguishedName, Error as RustlsError,
    RootCertStore, ServerConfig, SignatureScheme,
};
use rustls_pki_types::{
    CertificateDer, CertificateRevocationListDer, PrivateKeyDer, ServerName, UnixTime,
};
use std::collections::{HashMap, HashSet};
use std::fmt;
use std::fs::File;
use std::io::BufReader;
use std::path::{Path, PathBuf};
use std::sync::atomic::Ordering;
use std::sync::{Arc, Mutex, RwLock};
use std::time::{SystemTime, UNIX_EPOCH};
use tokio::sync::watch;
use x509_parser::prelude::*;

pub fn load_certs(path: &Path) -> Result<Vec<CertificateDer<'static>>> {
    let f =
        File::open(path).with_context(|| format!("failed to open cert file {}", path.display()))?;
    let mut reader = BufReader::new(f);
    let certs: Vec<CertificateDer<'static>> = rustls_pemfile::certs(&mut reader)
        .collect::<std::result::Result<Vec<_>, _>>()
        .with_context(|| format!("failed to parse PEM certificates from {}", path.display()))?;
    if certs.is_empty() {
        bail!("no certificates found in {}", path.display());
    }
    Ok(certs)
}

pub fn load_private_key(path: &Path) -> Result<PrivateKeyDer<'static>> {
    let f =
        File::open(path).with_context(|| format!("failed to open key file {}", path.display()))?;
    let mut reader = BufReader::new(f);
    let key = rustls_pemfile::private_key(&mut reader)
        .with_context(|| format!("failed to parse private key from {}", path.display()))?
        .ok_or_else(|| anyhow!("no private key found in {}", path.display()))?;
    Ok(key)
}

pub fn load_root_store(ca_certs: &[CertificateDer<'static>]) -> Result<Arc<RootCertStore>> {
    let mut store = RootCertStore::empty();
    let (added, _) = store.add_parsable_certificates(ca_certs.iter().cloned());
    if added == 0 {
        bail!("no valid CA certificates loaded");
    }
    Ok(Arc::new(store))
}

pub fn extract_host_from_remote(remote: &str) -> Result<String> {
    if let Some(rest) = remote.strip_prefix('[') {
        if let Some((host, _)) = rest.split_once(']') {
            if !host.is_empty() {
                return Ok(host.to_string());
            }
        }
        bail!("invalid IPv6 remote address: {remote}");
    }
    if let Some((host, port)) = remote.rsplit_once(':') {
        if host.is_empty() || port.parse::<u16>().is_err() {
            bail!("invalid remote host:port: {remote}");
        }
        return Ok(host.to_string());
    }
    bail!("remote must be host:port, got: {remote}")
}

pub fn parse_leaf_identity(cert: &CertificateDer<'_>) -> Result<(Vec<u8>, String)> {
    let (_, parsed) = X509Certificate::from_der(cert.as_ref())
        .map_err(|e| anyhow!("invalid leaf X.509 certificate: {e}"))?;
    let serial = parsed.raw_serial().to_vec();
    let cn = parsed
        .subject()
        .iter_common_name()
        .next()
        .and_then(|attr| attr.as_str().ok())
        .unwrap_or("")
        .to_string();
    Ok((serial, cn))
}

#[derive(Clone)]
pub struct CrlState {
    pub sha256: [u8; 32],
    pub revoked_serials: HashSet<Vec<u8>>,
    pub next_update: Option<i64>,
    pub verifier: Arc<dyn ClientCertVerifier>,
    pub error: Option<String>,
}

#[allow(deprecated)]
fn ring_provider() -> Arc<CryptoProvider> {
    Arc::new(rustls_ring::default_provider())
}

fn now_unix_secs() -> i64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs() as i64)
        .unwrap_or(0)
}

fn load_and_validate_crl(
    crl_path: &Path,
    roots: &Arc<RootCertStore>,
    ca_certs: &[CertificateDer<'static>],
) -> Result<CrlState> {
    let raw_bytes = std::fs::read(crl_path)
        .with_context(|| format!("failed to read CRL {}", crl_path.display()))?;
    let sum_digest = digest(&SHA256, &raw_bytes);
    let mut sha256 = [0u8; 32];
    sha256.copy_from_slice(sum_digest.as_ref());

    let mut cursor = std::io::Cursor::new(&raw_bytes);
    let crls: Vec<CertificateRevocationListDer<'static>> = rustls_pemfile::crls(&mut cursor)
        .collect::<std::result::Result<Vec<_>, _>>()
        .with_context(|| format!("failed to parse PEM CRL from {}", crl_path.display()))?;
    if crls.is_empty() {
        bail!("no CRL found in {}", crl_path.display());
    }

    let mut parsed_cas = Vec::with_capacity(ca_certs.len());
    for ca in ca_certs {
        let (_, x509) = X509Certificate::from_der(ca.as_ref())
            .map_err(|e| anyhow!("invalid CA X.509 cert: {e}"))?;
        parsed_cas.push(x509);
    }

    let now = now_unix_secs();
    let mut revoked_serials = HashSet::new();
    let mut min_next_update: Option<i64> = None;

    for crl_der in &crls {
        let (_, parsed_crl) = CertificateRevocationList::from_der(crl_der.as_ref())
            .map_err(|e| anyhow!("invalid X.509 CRL DER: {e}"))?;

        let sig_ok = parsed_cas
            .iter()
            .any(|ca| parsed_crl.verify_signature(ca.public_key()).is_ok());
        if !sig_ok {
            bail!("CRL signature verification against CA failed");
        }

        let this_update = parsed_crl.last_update().timestamp();
        let next_update = parsed_crl
            .next_update()
            .ok_or_else(|| anyhow!("CRL missing nextUpdate"))?
            .timestamp();
        if now < this_update || now >= next_update {
            bail!(
                "CRL outside validity window (now={now}, thisUpdate={this_update}, nextUpdate={next_update})"
            );
        }
        min_next_update = Some(match min_next_update {
            Some(cur) => cur.min(next_update),
            None => next_update,
        });

        for entry in parsed_crl.iter_revoked_certificates() {
            revoked_serials.insert(entry.raw_serial().to_vec());
        }
    }

    let provider = ring_provider();
    let verifier = WebPkiClientVerifier::builder_with_provider(Arc::clone(roots), provider)
        .with_crls(crls)
        .build()
        .context("failed to build WebPkiClientVerifier with CRL")?;

    Ok(CrlState {
        sha256,
        revoked_serials,
        next_update: min_next_update,
        verifier,
        error: None,
    })
}

#[derive(Clone)]
struct SessionEntry {
    serial: Vec<u8>,
    device_key: String,
    cancel_tx: watch::Sender<bool>,
}

#[derive(Default)]
pub struct SessionRegistry {
    next_id: u64,
    sessions: HashMap<u64, SessionEntry>,
    per_device: HashMap<String, usize>,
}

impl SessionRegistry {
    pub fn try_register(
        &mut self,
        serial: Vec<u8>,
        device_key: String,
        max_per_device: usize,
    ) -> Option<(u64, watch::Receiver<bool>)> {
        if max_per_device > 0 {
            let count = self.per_device.get(&device_key).copied().unwrap_or(0);
            if count >= max_per_device {
                return None;
            }
            self.per_device.insert(device_key.clone(), count + 1);
        }
        self.next_id += 1;
        let id = self.next_id;
        let (tx, rx) = watch::channel(false);
        self.sessions.insert(
            id,
            SessionEntry {
                serial,
                device_key,
                cancel_tx: tx,
            },
        );
        Some((id, rx))
    }

    pub fn unregister(&mut self, id: u64) {
        if let Some(entry) = self.sessions.remove(&id) {
            if let Some(count) = self.per_device.get_mut(&entry.device_key) {
                if *count <= 1 {
                    self.per_device.remove(&entry.device_key);
                } else {
                    *count -= 1;
                }
            }
        }
    }

    pub fn revoke_serials(&self, revoked: &HashSet<Vec<u8>>, revoke_all: bool) {
        for entry in self.sessions.values() {
            if revoke_all || revoked.contains(&entry.serial) {
                let _ = entry.cancel_tx.send(true);
            }
        }
    }
}

pub struct ReloadableClientVerifier {
    base_verifier: Arc<dyn ClientCertVerifier>,
    root_hints: Vec<DistinguishedName>,
    roots: Arc<RootCertStore>,
    ca_certs: Vec<CertificateDer<'static>>,
    crl_path: Option<PathBuf>,
    peer_name: Option<String>,
    peer_cn_regex: Option<Regex>,
    state: RwLock<Arc<CrlState>>,
    metrics: Arc<Metrics>,
}

impl fmt::Debug for ReloadableClientVerifier {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("ReloadableClientVerifier")
            .field("crl_path", &self.crl_path)
            .field("peer_name", &self.peer_name)
            .finish()
    }
}

impl ReloadableClientVerifier {
    pub fn new(
        roots: Arc<RootCertStore>,
        ca_certs: Vec<CertificateDer<'static>>,
        crl_path: Option<PathBuf>,
        peer_name: Option<String>,
        peer_cn_regex: Option<Regex>,
        metrics: Arc<Metrics>,
    ) -> Result<Self> {
        let provider = ring_provider();
        let base_verifier =
            WebPkiClientVerifier::builder_with_provider(Arc::clone(&roots), provider)
                .build()
                .context("failed to build base WebPkiClientVerifier")?;
        let root_hints = base_verifier.root_hint_subjects().to_vec();

        let initial_state = if let Some(ref p) = crl_path {
            load_and_validate_crl(p, &roots, &ca_certs)?
        } else {
            CrlState {
                sha256: [0u8; 32],
                revoked_serials: HashSet::new(),
                next_update: None,
                verifier: Arc::clone(&base_verifier),
                error: None,
            }
        };

        Ok(Self {
            base_verifier,
            root_hints,
            roots,
            ca_certs,
            crl_path,
            peer_name,
            peer_cn_regex,
            state: RwLock::new(Arc::new(initial_state)),
            metrics,
        })
    }

    pub fn reload_crl(&self, registry: &Mutex<SessionRegistry>) -> Result<bool> {
        let Some(ref path) = self.crl_path else {
            return Ok(false);
        };
        let current_sha = self.state.read().unwrap().sha256;
        match load_and_validate_crl(path, &self.roots, &self.ca_certs) {
            Ok(new_state) => {
                let changed =
                    new_state.sha256 != current_sha || self.state.read().unwrap().error.is_some();
                let revoked = new_state.revoked_serials.clone();
                *self.state.write().unwrap() = Arc::new(new_state);
                if changed {
                    self.metrics.crl_reloads.fetch_add(1, Ordering::Relaxed);
                }
                registry.lock().unwrap().revoke_serials(&revoked, false);
                Ok(changed)
            }
            Err(err) => {
                let msg = format!("{err:#}");
                let failed = CrlState {
                    sha256: [0u8; 32],
                    revoked_serials: HashSet::new(),
                    next_update: None,
                    verifier: Arc::clone(&self.base_verifier),
                    error: Some(msg.clone()),
                };
                *self.state.write().unwrap() = Arc::new(failed);
                // Fail closed: terminate active sessions if CRL becomes invalid/expired.
                registry
                    .lock()
                    .unwrap()
                    .revoke_serials(&HashSet::new(), true);
                Err(err)
            }
        }
    }
}

impl ClientCertVerifier for ReloadableClientVerifier {
    fn root_hint_subjects(&self) -> &[DistinguishedName] {
        &self.root_hints
    }

    fn verify_client_cert(
        &self,
        end_entity: &CertificateDer<'_>,
        intermediates: &[CertificateDer<'_>],
        now: UnixTime,
    ) -> std::result::Result<ClientCertVerified, RustlsError> {
        let snapshot = Arc::clone(&self.state.read().unwrap());
        if let Some(ref err) = snapshot.error {
            self.metrics.crl_rejections.fetch_add(1, Ordering::Relaxed);
            return Err(RustlsError::General(format!("crl_fail_closed: {err}")));
        }
        if let Some(next_upd) = snapshot.next_update {
            if now_unix_secs() >= next_upd {
                self.metrics.crl_rejections.fetch_add(1, Ordering::Relaxed);
                return Err(RustlsError::General("crl_expired".to_string()));
            }
        }

        // Re-check CRL expiry on each handshake if --crl is enabled
        snapshot
            .verifier
            .verify_client_cert(end_entity, intermediates, now)
            .inspect_err(|e| {
                if matches!(
                    e,
                    RustlsError::InvalidCertificate(CertificateError::Revoked)
                ) {
                    self.metrics.crl_rejections.fetch_add(1, Ordering::Relaxed);
                }
            })?;

        let (serial, cn) = parse_leaf_identity(end_entity)
            .map_err(|_| RustlsError::InvalidCertificate(CertificateError::BadEncoding))?;

        if snapshot.revoked_serials.contains(&serial) {
            self.metrics.crl_rejections.fetch_add(1, Ordering::Relaxed);
            return Err(RustlsError::InvalidCertificate(CertificateError::Revoked));
        }
        if let Some(ref expected) = self.peer_name {
            if &cn != expected {
                return Err(RustlsError::InvalidCertificate(
                    CertificateError::NotValidForName,
                ));
            }
        }
        if let Some(ref re) = self.peer_cn_regex {
            if !re.is_match(&cn) {
                return Err(RustlsError::InvalidCertificate(
                    CertificateError::NotValidForName,
                ));
            }
        }

        Ok(ClientCertVerified::assertion())
    }

    fn verify_tls12_signature(
        &self,
        message: &[u8],
        cert: &CertificateDer<'_>,
        dss: &DigitallySignedStruct,
    ) -> std::result::Result<rustls::client::danger::HandshakeSignatureValid, RustlsError> {
        self.base_verifier
            .verify_tls12_signature(message, cert, dss)
    }

    fn verify_tls13_signature(
        &self,
        message: &[u8],
        cert: &CertificateDer<'_>,
        dss: &DigitallySignedStruct,
    ) -> std::result::Result<rustls::client::danger::HandshakeSignatureValid, RustlsError> {
        self.base_verifier
            .verify_tls13_signature(message, cert, dss)
    }

    fn supported_verify_schemes(&self) -> Vec<SignatureScheme> {
        self.base_verifier.supported_verify_schemes()
    }
}

#[allow(clippy::too_many_arguments)]
pub fn build_server_config(
    cert_path: &Path,
    key_path: &Path,
    ca_path: &Path,
    crl_path: Option<PathBuf>,
    peer_name: Option<String>,
    peer_cn_regex: Option<Regex>,
    alpn: AlpnMode,
    metrics: Arc<Metrics>,
) -> Result<(Arc<ServerConfig>, Arc<ReloadableClientVerifier>)> {
    let certs = load_certs(cert_path)?;
    let key = load_private_key(key_path)?;
    let ca_certs = load_certs(ca_path)?;
    let roots = load_root_store(&ca_certs)?;

    let verifier = Arc::new(ReloadableClientVerifier::new(
        roots,
        ca_certs,
        crl_path,
        peer_name,
        peer_cn_regex,
        metrics,
    )?);

    let provider = ring_provider();
    let mut cfg = ServerConfig::builder_with_provider(provider)
        .with_protocol_versions(&[&TLS13])
        .context("failed to configure TLS 1.3")?
        .with_client_cert_verifier(Arc::clone(&verifier) as Arc<dyn ClientCertVerifier>)
        .with_single_cert(certs, key)
        .context("invalid server cert/key pair")?;

    cfg.alpn_protocols = alpn.protocols();
    cfg.session_storage = Arc::new(NoServerSessionStorage {});
    cfg.send_tls13_tickets = 0;

    Ok((Arc::new(cfg), verifier))
}

pub fn build_client_config(
    cert_path: &Path,
    key_path: &Path,
    ca_path: &Path,
    remote: &str,
    server_name_override: Option<&str>,
    alpn: AlpnMode,
) -> Result<(Arc<ClientConfig>, ServerName<'static>)> {
    let certs = load_certs(cert_path)?;
    let key = load_private_key(key_path)?;
    let ca_certs = load_certs(ca_path)?;
    let roots = load_root_store(&ca_certs)?;

    let sni_str = match server_name_override {
        Some(s) if !s.trim().is_empty() => s.trim().to_string(),
        _ => extract_host_from_remote(remote)?,
    };
    let server_name = ServerName::try_from(sni_str.clone())
        .map_err(|_| anyhow!("invalid TLS server name: {sni_str}"))?;

    let provider = ring_provider();
    let mut cfg = ClientConfig::builder_with_provider(provider)
        .with_protocol_versions(&[&TLS13])
        .context("failed to configure TLS 1.3 client")?
        .with_root_certificates(roots)
        .with_client_auth_cert(certs, key)
        .context("invalid client cert/key pair")?;

    cfg.alpn_protocols = alpn.protocols();
    cfg.resumption = Resumption::disabled();

    Ok((Arc::new(cfg), server_name))
}
