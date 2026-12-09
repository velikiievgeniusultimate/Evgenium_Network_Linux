use anyhow::{anyhow, bail, Result};
use ring::aead::{
    Aad, Algorithm, LessSafeKey, Nonce, UnboundKey, AES_128_GCM, AES_256_GCM, CHACHA20_POLY1305,
};
use ring::digest;
use ring::hkdf;
use ring::hmac;
use ring::rand::{SecureRandom, SystemRandom};
use std::net::Ipv4Addr;

pub const AEAD_TAG_LEN: usize = 16;
pub const CONTROL_HMAC_LEN: usize = 32;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CipherKind {
    Aes128Gcm = 1,
    Aes256Gcm = 2,
    ChaCha20Poly1305 = 3,
}

impl CipherKind {
    pub fn parse(s: &str) -> Result<Self> {
        match s.trim().to_ascii_lowercase().as_str() {
            "aes-128-gcm" | "aes128" => Ok(Self::Aes128Gcm),
            "aes-256-gcm" | "aes256" => Ok(Self::Aes256Gcm),
            "chacha20-poly1305" | "chacha20" => Ok(Self::ChaCha20Poly1305),
            other => bail!("unsupported cipher '{other}', expected aes-128-gcm | aes-256-gcm | chacha20-poly1305"),
        }
    }

    pub fn from_id(id: u8) -> Option<Self> {
        match id {
            1 => Some(Self::Aes128Gcm),
            2 => Some(Self::Aes256Gcm),
            3 => Some(Self::ChaCha20Poly1305),
            _ => None,
        }
    }

    pub fn algorithm(self) -> &'static Algorithm {
        match self {
            Self::Aes128Gcm => &AES_128_GCM,
            Self::Aes256Gcm => &AES_256_GCM,
            Self::ChaCha20Poly1305 => &CHACHA20_POLY1305,
        }
    }

    pub fn as_str(self) -> &'static str {
        match self {
            Self::Aes128Gcm => "aes-128-gcm",
            Self::Aes256Gcm => "aes-256-gcm",
            Self::ChaCha20Poly1305 => "chacha20-poly1305",
        }
    }
}

pub fn parse_psk(input: &str) -> Result<Vec<u8>> {
    let trimmed = input.trim();
    if trimmed.is_empty() {
        bail!("PSK must not be empty");
    }
    if trimmed.len() >= 32
        && trimmed.len() % 2 == 0
        && trimmed.bytes().all(|b| b.is_ascii_hexdigit())
    {
        let mut out = Vec::with_capacity(trimmed.len() / 2);
        let bytes = trimmed.as_bytes();
        for i in (0..bytes.len()).step_by(2) {
            let s = std::str::from_utf8(&bytes[i..i + 2])?;
            out.push(u8::from_str_radix(s, 16)?);
        }
        Ok(out)
    } else {
        Ok(digest::digest(&digest::SHA256, trimmed.as_bytes())
            .as_ref()
            .to_vec())
    }
}

pub fn random_bytes(out: &mut [u8]) -> Result<()> {
    SystemRandom::new()
        .fill(out)
        .map_err(|_| anyhow!("SystemRandom failed"))
}

pub fn random_base_epoch() -> Result<u32> {
    let mut b = [0u8; 4];
    loop {
        random_bytes(&mut b)?;
        let val = u32::from_be_bytes(b) & 0xFFFF_FFF0;
        if val != 0 {
            return Ok(val);
        }
    }
}

pub fn sign_control(
    psk: &[u8],
    src_ip: Ipv4Addr,
    dst_ip: Ipv4Addr,
    header_and_body: &[u8],
) -> [u8; CONTROL_HMAC_LEN] {
    let key = hmac::Key::new(hmac::HMAC_SHA256, psk);
    let mut ctx = hmac::Context::with_key(&key);
    ctx.update(&src_ip.octets());
    ctx.update(&dst_ip.octets());
    ctx.update(header_and_body);
    let tag = ctx.sign();
    let mut out = [0u8; CONTROL_HMAC_LEN];
    out.copy_from_slice(tag.as_ref());
    out
}

pub fn verify_control(
    psk: &[u8],
    src_ip: Ipv4Addr,
    dst_ip: Ipv4Addr,
    header_and_body: &[u8],
    tag: &[u8],
) -> bool {
    if tag.len() != CONTROL_HMAC_LEN {
        return false;
    }
    let key = hmac::Key::new(hmac::HMAC_SHA256, psk);
    let mut ctx = hmac::Context::with_key(&key);
    ctx.update(&src_ip.octets());
    ctx.update(&dst_ip.octets());
    ctx.update(header_and_body);
    let computed = ctx.sign();
    // Constant-time comparison via ring::hmac::verify
    let mut msg = Vec::with_capacity(8 + header_and_body.len());
    msg.extend_from_slice(&src_ip.octets());
    msg.extend_from_slice(&dst_ip.octets());
    msg.extend_from_slice(header_and_body);
    let _ = computed;
    hmac::verify(&key, &msg, tag).is_ok()
}

pub struct DirectionalKey {
    key: LessSafeKey,
    pub cipher: CipherKind,
}

impl DirectionalKey {
    pub fn seal_append_tag(
        &self,
        epoch_id: u32,
        seq: u64,
        aad: &[u8],
        buf: &mut Vec<u8>,
    ) -> Result<()> {
        let nonce = make_nonce(epoch_id, seq);
        self.key
            .seal_in_place_append_tag(nonce, Aad::from(aad), buf)
            .map_err(|_| anyhow!("AEAD seal failed"))
    }

    /// Encrypts `frame[hdr_len..]` in-place using `frame[..hdr_len]` as AAD and appends the 16-byte tag.
    pub fn seal_frame_in_place(
        &self,
        epoch_id: u32,
        seq: u64,
        hdr_len: usize,
        frame: &mut Vec<u8>,
    ) -> Result<()> {
        let nonce = make_nonce(epoch_id, seq);
        let mut aad_buf = [0u8; 32];
        if hdr_len > aad_buf.len() {
            bail!("header len {hdr_len} exceeds max AAD buffer");
        }
        aad_buf[..hdr_len].copy_from_slice(&frame[..hdr_len]);
        let tag = self
            .key
            .seal_in_place_separate_tag(
                nonce,
                Aad::from(&aad_buf[..hdr_len]),
                &mut frame[hdr_len..],
            )
            .map_err(|_| anyhow!("AEAD seal failed"))?;
        frame.extend_from_slice(tag.as_ref());
        Ok(())
    }

    pub fn open_in_place<'a>(
        &self,
        epoch_id: u32,
        seq: u64,
        aad: &[u8],
        in_out: &'a mut [u8],
    ) -> Result<&'a mut [u8]> {
        let nonce = make_nonce(epoch_id, seq);
        self.key
            .open_in_place(nonce, Aad::from(aad), in_out)
            .map_err(|_| anyhow!("AEAD auth failed"))
    }
}

#[inline]
pub fn make_nonce(epoch_id: u32, seq: u64) -> Nonce {
    let mut n = [0u8; 12];
    n[0..4].copy_from_slice(&epoch_id.to_be_bytes());
    n[4..12].copy_from_slice(&seq.to_be_bytes());
    Nonce::assume_unique_for_key(n)
}

#[derive(Clone, Copy)]
struct HkdfKeyLen(usize);

impl hkdf::KeyType for HkdfKeyLen {
    fn len(&self) -> usize {
        self.0
    }
}

#[allow(clippy::too_many_arguments)]
pub fn derive_directional_key(
    psk: &[u8],
    sender_ip: Ipv4Addr,
    receiver_ip: Ipv4Addr,
    sender_nonce: &[u8; 16],
    receiver_nonce: &[u8; 16],
    sender_epoch: u32,
    receiver_epoch: u32,
    cipher: CipherKind,
) -> Result<DirectionalKey> {
    let salt = hkdf::Salt::new(hkdf::HKDF_SHA256, b"evgenium-link-rs-hkdf-v1");
    let prk = salt.extract(psk);
    let mut info = Vec::with_capacity(64);
    info.extend_from_slice(b"evg-link-dir-v1");
    info.extend_from_slice(&sender_ip.octets());
    info.extend_from_slice(&receiver_ip.octets());
    info.extend_from_slice(sender_nonce);
    info.extend_from_slice(receiver_nonce);
    info.extend_from_slice(&sender_epoch.to_be_bytes());
    info.extend_from_slice(&receiver_epoch.to_be_bytes());
    info.push(cipher as u8);

    let alg = cipher.algorithm();
    let info_slices = [info.as_slice()];
    let okm = prk
        .expand(&info_slices, HkdfKeyLen(alg.key_len()))
        .map_err(|_| anyhow!("HKDF expand failed"))?;
    let mut raw_key = vec![0u8; alg.key_len()];
    okm.fill(&mut raw_key)
        .map_err(|_| anyhow!("HKDF fill failed"))?;
    let unbound = UnboundKey::new(alg, &raw_key).map_err(|_| anyhow!("UnboundKey failed"))?;
    Ok(DirectionalKey {
        key: LessSafeKey::new(unbound),
        cipher,
    })
}

/// 4096-bit sliding bitmap anti-replay window.
/// Only mutates state via `accept()` AFTER AEAD authentication succeeds.
pub struct ReplayWindow {
    words: [u64; 64],
    highest: u64,
    initialized: bool,
    pub evicted_losses: u64,
}

impl Default for ReplayWindow {
    fn default() -> Self {
        Self::new()
    }
}

impl ReplayWindow {
    pub const WINDOW_BITS: u64 = 4096;

    pub fn new() -> Self {
        Self {
            words: [0u64; 64],
            highest: 0,
            initialized: false,
            evicted_losses: 0,
        }
    }

    pub fn reset(&mut self) {
        self.words.fill(0);
        self.highest = 0;
        self.initialized = false;
        self.evicted_losses = 0;
    }

    /// Fast pre-check before AEAD decrypt (read-only; never advances window).
    #[inline]
    pub fn can_accept(&self, seq: u64) -> bool {
        if !self.initialized {
            return true;
        }
        if seq > self.highest {
            return true;
        }
        let diff = self.highest - seq;
        if diff >= Self::WINDOW_BITS {
            return false;
        }
        let idx = ((seq >> 6) & 63) as usize;
        let bit = 1u64 << (seq & 63);
        (self.words[idx] & bit) == 0
    }

    /// Commit `seq` into the sliding window AFTER AEAD verification succeeds.
    /// Returns `false` if duplicate/too-old (should not occur if `can_accept` ran,
    /// except under concurrent check or FEC recovery).
    #[inline]
    pub fn accept(&mut self, seq: u64) -> bool {
        if !self.initialized {
            self.initialized = true;
            self.highest = seq;
            let idx = ((seq >> 6) & 63) as usize;
            self.words[idx] |= 1u64 << (seq & 63);
            return true;
        }
        if seq > self.highest {
            let advance = seq - self.highest;
            if advance >= Self::WINDOW_BITS {
                // Count any unset bits in the old window as lost?
                // When jumping > 4096, count unseen packets in the cleared window.
                let set_bits: u64 = self.words.iter().map(|w| w.count_ones() as u64).sum();
                let covered = (self.highest + 1).min(Self::WINDOW_BITS);
                self.evicted_losses += covered.saturating_sub(set_bits);
                self.evicted_losses += advance - Self::WINDOW_BITS;
                self.words.fill(0);
            } else {
                for s in (self.highest + 1)..=seq {
                    if s >= Self::WINDOW_BITS {
                        let evict = s - Self::WINDOW_BITS;
                        let e_idx = ((evict >> 6) & 63) as usize;
                        let e_bit = 1u64 << (evict & 63);
                        if (self.words[e_idx] & e_bit) == 0 && evict >= 1 {
                            self.evicted_losses += 1;
                        }
                        self.words[e_idx] &= !e_bit;
                    }
                    let idx = ((s >> 6) & 63) as usize;
                    let bit = 1u64 << (s & 63);
                    self.words[idx] &= !bit;
                }
            }
            self.highest = seq;
            let idx = ((seq >> 6) & 63) as usize;
            self.words[idx] |= 1u64 << (seq & 63);
            true
        } else {
            let diff = self.highest - seq;
            if diff >= Self::WINDOW_BITS {
                return false;
            }
            let idx = ((seq >> 6) & 63) as usize;
            let bit = 1u64 << (seq & 63);
            if (self.words[idx] & bit) != 0 {
                return false;
            }
            self.words[idx] |= bit;
            true
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::wire::{WireHeader, KIND_DATA};

    #[test]
    fn directional_hkdf_and_aead_roundtrip() {
        let psk = parse_psk("test-shared-secret-key-2026").unwrap();
        let ip_a = Ipv4Addr::new(195, 209, 211, 163);
        let ip_b = Ipv4Addr::new(38, 180, 164, 67);
        let nonce_a = [0x11u8; 16];
        let nonce_b = [0x22u8; 16];
        let epoch_a = 0x1000_2000u32;
        let epoch_b = 0x3000_4000u32;

        for cipher in [
            CipherKind::Aes128Gcm,
            CipherKind::Aes256Gcm,
            CipherKind::ChaCha20Poly1305,
        ] {
            let tx_a = derive_directional_key(
                &psk, ip_a, ip_b, &nonce_a, &nonce_b, epoch_a, epoch_b, cipher,
            )
            .unwrap();
            let rx_b = derive_directional_key(
                &psk, ip_a, ip_b, &nonce_a, &nonce_b, epoch_a, epoch_b, cipher,
            )
            .unwrap();

            let mut aad = [0u8; 16];
            WireHeader::new(KIND_DATA, 0, epoch_a, 42).encode(&mut aad);
            let mut data = b"hello encrypted ipv4 packet payload".to_vec();
            let orig = data.clone();
            tx_a.seal_append_tag(epoch_a, 42, &aad, &mut data).unwrap();
            assert_eq!(data.len(), orig.len() + AEAD_TAG_LEN);

            let pt = rx_b.open_in_place(epoch_a, 42, &aad, &mut data).unwrap();
            assert_eq!(pt, orig.as_slice());

            // Tampering AAD fails authentication
            aad[3] ^= 1;
            assert!(rx_b.open_in_place(epoch_a, 42, &aad, &mut data).is_err());

            // Verify seal_frame_in_place preserves header and authenticates as AAD
            let mut frame = Vec::with_capacity(16 + orig.len() + AEAD_TAG_LEN);
            frame.resize(16, 0);
            WireHeader::new(KIND_DATA, 2, epoch_a, 43).encode(&mut frame);
            frame.extend_from_slice(&orig);
            tx_a.seal_frame_in_place(epoch_a, 43, 16, &mut frame)
                .unwrap();
            assert_eq!(frame.len(), 16 + orig.len() + AEAD_TAG_LEN);
            let hdr_decoded = WireHeader::decode(&frame[..16]).unwrap();
            assert_eq!(hdr_decoded.seq, 43);
            let (aad_slice, ct_slice) = frame.split_at_mut(16);
            let pt2 = rx_b
                .open_in_place(epoch_a, 43, aad_slice, ct_slice)
                .unwrap();
            assert_eq!(pt2, orig.as_slice());
        }
    }

    #[test]
    fn control_hmac_verifies_and_rejects_spoofed_ip() {
        let psk = parse_psk("0123456789abcdef0123456789abcdef").unwrap();
        let src = Ipv4Addr::new(195, 209, 211, 163);
        let dst = Ipv4Addr::new(38, 180, 164, 67);
        let body = b"control-hello-body";
        let tag = sign_control(&psk, src, dst, body);
        assert!(verify_control(&psk, src, dst, body, &tag));
        assert!(!verify_control(
            &psk,
            Ipv4Addr::new(1, 2, 3, 4),
            dst,
            body,
            &tag
        ));
    }

    #[test]
    fn replay_window_4096_handles_ooo_and_rejects_duplicates() {
        let mut w = ReplayWindow::new();
        assert!(w.accept(1));
        assert!(!w.accept(1));
        assert!(w.accept(10));
        assert!(w.accept(5)); // out of order within window
        assert!(!w.accept(5)); // duplicate OOO rejected

        // Advance past 4096
        assert!(w.accept(5000));
        assert!(!w.can_accept(100)); // outside 4096 window
        assert!(!w.accept(100));
        assert!(w.can_accept(4096));
        assert!(w.accept(4096));
        assert!(!w.accept(4096));
    }
}
