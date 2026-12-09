use std::net::Ipv4Addr;

pub const MAGIC: [u8; 2] = *b"EL";
pub const VERSION_MASK: u8 = 0xF0;
pub const VERSION_V1: u8 = 0x10;
pub const KIND_MASK: u8 = 0x0F;

pub const KIND_DATA: u8 = 0x01;
pub const KIND_FEC: u8 = 0x02;
pub const KIND_HELLO: u8 = 0x03;
pub const KIND_HELLO_ACK: u8 = 0x04;
pub const KIND_KEEPALIVE: u8 = 0x05;
pub const KIND_PROBE: u8 = 0x06;
pub const KIND_PROBE_ACK: u8 = 0x07;

pub const WIRE_HDR_LEN: usize = 16;

/// Sequence-number namespace high-bit tags so DATA, KEEPALIVE, FEC, and CONTROL
/// never collide on the 12-byte AEAD nonce `[epoch_id(4B) || seq(8B)]`.
pub const SEQ_TAG_DATA: u64 = 0x0000_0000_0000_0000;
pub const SEQ_TAG_KEEPALIVE: u64 = 0x4000_0000_0000_0000;
pub const SEQ_TAG_FEC: u64 = 0x8000_0000_0000_0000;
pub const SEQ_TAG_CONTROL: u64 = 0xC000_0000_0000_0000;
pub const SEQ_TAG_MASK: u64 = 0xC000_0000_0000_0000;
pub const SEQ_VALUE_MASK: u64 = 0x3FFF_FFFF_FFFF_FFFF;

/// Protocols reserved by active production R3 infrastructure on HSVDS & Estonia:
/// 47 = GRE (`evg-gre-wan`), 253/254 = `evg-aead-user`.
pub const RESERVED_R3_PROTOCOLS: &[u8] = &[47, 253, 254];

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct WireHeader {
    pub ver_flags: u8,
    pub proto_slot: u8,
    pub epoch_id: u32,
    pub seq: u64,
}

impl WireHeader {
    #[inline]
    pub fn new(kind: u8, proto_slot: u8, epoch_id: u32, seq: u64) -> Self {
        Self {
            ver_flags: VERSION_V1 | (kind & KIND_MASK),
            proto_slot,
            epoch_id,
            seq,
        }
    }

    #[inline]
    pub fn kind(self) -> u8 {
        self.ver_flags & KIND_MASK
    }

    #[inline]
    pub fn queue_id(self) -> usize {
        (self.epoch_id & 0x0F) as usize
    }

    #[inline]
    pub fn encode(self, out: &mut [u8]) {
        debug_assert!(out.len() >= WIRE_HDR_LEN);
        out[0] = MAGIC[0];
        out[1] = MAGIC[1];
        out[2] = self.ver_flags;
        out[3] = self.proto_slot;
        out[4..8].copy_from_slice(&self.epoch_id.to_be_bytes());
        out[8..16].copy_from_slice(&self.seq.to_be_bytes());
    }

    #[inline]
    pub fn decode(buf: &[u8]) -> Option<Self> {
        if buf.len() < WIRE_HDR_LEN {
            return None;
        }
        if buf[0] != MAGIC[0] || buf[1] != MAGIC[1] {
            return None;
        }
        if (buf[2] & VERSION_MASK) != VERSION_V1 {
            return None;
        }
        let ver_flags = buf[2];
        let proto_slot = buf[3];
        let epoch_id = u32::from_be_bytes([buf[4], buf[5], buf[6], buf[7]]);
        let seq = u64::from_be_bytes([
            buf[8], buf[9], buf[10], buf[11], buf[12], buf[13], buf[14], buf[15],
        ]);
        Some(Self {
            ver_flags,
            proto_slot,
            epoch_id,
            seq,
        })
    }
}

#[inline]
pub fn valid_ipv4_packet(pkt: &[u8], max_mtu: usize) -> bool {
    if pkt.len() < 20 || pkt.len() > max_mtu {
        return false;
    }
    if (pkt[0] >> 4) != 4 {
        return false;
    }
    let ihl = ((pkt[0] & 0x0F) as usize) * 4;
    if ihl < 20 || ihl > pkt.len() {
        return false;
    }
    let tot_len = u16::from_be_bytes([pkt[2], pkt[3]]) as usize;
    tot_len == pkt.len()
}

/// Strip outer IPv4 header delivered by `AF_INET, SOCK_RAW` `recvmmsg` and verify source IP.
#[inline]
pub fn strip_outer_ipv4(raw_rx: &[u8], expected_src: Ipv4Addr) -> Option<&[u8]> {
    if raw_rx.len() < 20 {
        return None;
    }
    if (raw_rx[0] >> 4) != 4 {
        return None;
    }
    let ihl = ((raw_rx[0] & 0x0F) as usize) * 4;
    if ihl < 20 || ihl > raw_rx.len() {
        return None;
    }
    let tot_len = u16::from_be_bytes([raw_rx[2], raw_rx[3]]) as usize;
    if tot_len < ihl || tot_len > raw_rx.len() {
        return None;
    }
    let src = Ipv4Addr::new(raw_rx[12], raw_rx[13], raw_rx[14], raw_rx[15]);
    if src != expected_src {
        return None;
    }
    Some(&raw_rx[ihl..tot_len])
}

/// Fast 5-tuple FNV-1a + avalanche hash for inner IPv4 packet (`per-flow` striping).
#[inline]
pub fn ipv4_flow_hash(pkt: &[u8]) -> u64 {
    if pkt.len() < 20 || (pkt[0] >> 4) != 4 {
        return 0;
    }
    let ihl = ((pkt[0] & 0x0F) as usize) * 4;
    let proto = pkt[9];
    let mut h: u64 = 0xcbf2_9ce4_8422_2325;
    let mix = |h: &mut u64, b: u8| {
        *h ^= b as u64;
        *h = h.wrapping_mul(0x0000_0100_0000_01b3);
    };
    mix(&mut h, proto);
    for &b in &pkt[12..20] {
        mix(&mut h, b);
    }
    if (proto == 6 || proto == 17) && ihl >= 20 && pkt.len() >= ihl + 4 {
        for &b in &pkt[ihl..ihl + 4] {
            mix(&mut h, b);
        }
    }
    h ^= h >> 33;
    h = h.wrapping_mul(0xff51_afd7_ed55_8ccd);
    h ^= h >> 33;
    h
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn wire_header_roundtrip() {
        let hdr = WireHeader::new(KIND_DATA, 3, 0x1234_5678, 999_999);
        let mut buf = [0u8; WIRE_HDR_LEN];
        hdr.encode(&mut buf);
        assert_eq!(&buf[0..2], b"EL");
        let parsed = WireHeader::decode(&buf).expect("valid header");
        assert_eq!(parsed, hdr);
        assert_eq!(parsed.kind(), KIND_DATA);
        assert_eq!(parsed.queue_id(), 8);
    }

    #[test]
    fn wire_header_rejects_bad_magic_or_version() {
        let mut buf = [0u8; WIRE_HDR_LEN];
        WireHeader::new(KIND_DATA, 0, 1, 1).encode(&mut buf);
        buf[0] = b'X';
        assert!(WireHeader::decode(&buf).is_none());

        WireHeader::new(KIND_DATA, 0, 1, 1).encode(&mut buf);
        buf[2] = 0x20 | KIND_DATA;
        assert!(WireHeader::decode(&buf).is_none());
        assert!(WireHeader::decode(&buf[..15]).is_none());
    }

    #[test]
    fn strip_outer_ipv4_validates_len_and_src() {
        let mut pkt = vec![0u8; 40];
        pkt[0] = 0x45;
        pkt[2..4].copy_from_slice(&40u16.to_be_bytes());
        pkt[12..16].copy_from_slice(&[38, 180, 164, 67]);
        pkt[20..22].copy_from_slice(b"EL");

        let payload = strip_outer_ipv4(&pkt, Ipv4Addr::new(38, 180, 164, 67)).unwrap();
        assert_eq!(payload.len(), 20);
        assert_eq!(&payload[0..2], b"EL");

        assert!(strip_outer_ipv4(&pkt, Ipv4Addr::new(1, 2, 3, 4)).is_none());
    }

    #[test]
    fn flow_hash_is_stable_per_5tuple_and_varies_across_ports() {
        let make_tcp = |sport: u16, dport: u16| {
            let mut p = vec![0u8; 40];
            p[0] = 0x45;
            p[2..4].copy_from_slice(&40u16.to_be_bytes());
            p[9] = 6;
            p[12..16].copy_from_slice(&[10, 203, 200, 2]);
            p[16..20].copy_from_slice(&[10, 203, 200, 1]);
            p[20..22].copy_from_slice(&sport.to_be_bytes());
            p[22..24].copy_from_slice(&dport.to_be_bytes());
            p
        };
        let a1 = make_tcp(41000, 19000);
        let a2 = make_tcp(41000, 19000);
        let b = make_tcp(41001, 19000);
        assert_eq!(ipv4_flow_hash(&a1), ipv4_flow_hash(&a2));
        assert_ne!(ipv4_flow_hash(&a1), ipv4_flow_hash(&b));
    }
}
