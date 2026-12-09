use crate::wire::valid_ipv4_packet;
use std::collections::VecDeque;
use std::time::{Duration, Instant};

pub const MAX_FEC_K: usize = 32;
pub const FEC_HDR_LEN: usize = 10; // [base_seq: u64][k: u8][count: u8]
const DATA_RING_SIZE: usize = 512;
const PENDING_FEC_RING: usize = 64;

/// Fast aligned XOR slice helper (`u128` chunks auto-vectorized to SSE2/AVX2).
#[inline]
pub fn xor_into(dst: &mut [u8], src: &[u8]) {
    let n = dst.len().min(src.len());
    let mut i = 0;
    while i + 16 <= n {
        let a = u128::from_ne_bytes(dst[i..i + 16].try_into().unwrap());
        let b = u128::from_ne_bytes(src[i..i + 16].try_into().unwrap());
        dst[i..i + 16].copy_from_slice(&(a ^ b).to_ne_bytes());
        i += 16;
    }
    while i + 8 <= n {
        let a = u64::from_ne_bytes(dst[i..i + 8].try_into().unwrap());
        let b = u64::from_ne_bytes(src[i..i + 8].try_into().unwrap());
        dst[i..i + 8].copy_from_slice(&(a ^ b).to_ne_bytes());
        i += 8;
    }
    while i < n {
        dst[i] ^= src[i];
        i += 1;
    }
}

#[inline]
fn xor_len_prefixed_into(dst: &mut [u8], pkt: &[u8]) {
    let len_bytes = (pkt.len() as u16).to_be_bytes();
    dst[0] ^= len_bytes[0];
    dst[1] ^= len_bytes[1];
    xor_into(&mut dst[2..], pkt);
}

pub struct FecEncoder {
    k: usize,
    flush_deadline: Duration,
    base_seq: u64,
    count: usize,
    max_len: usize,
    group_started: Option<Instant>,
    parity: Vec<u8>,
}

impl FecEncoder {
    pub fn new(k: usize, flush_deadline: Duration) -> Self {
        Self {
            k: k.min(MAX_FEC_K),
            flush_deadline,
            base_seq: 0,
            count: 0,
            max_len: 0,
            group_started: None,
            parity: vec![0u8; 2048],
        }
    }

    pub fn is_enabled(&self) -> bool {
        self.k >= 2
    }

    pub fn has_pending(&self) -> bool {
        self.count > 0
    }

    pub fn push_packet(&mut self, data_seq: u64, pkt: &[u8], now: Instant) -> Option<Vec<u8>> {
        if !self.is_enabled() {
            return None;
        }
        if self.count == 0 {
            self.base_seq = data_seq;
            self.group_started = Some(now);
            self.max_len = 0;
        } else if data_seq != self.base_seq + self.count as u64 {
            // Unexpected gap in TX sequence; reset group cleanly
            self.parity[..self.max_len].fill(0);
            self.base_seq = data_seq;
            self.count = 0;
            self.max_len = 0;
            self.group_started = Some(now);
        }

        let need_len = 2 + pkt.len();
        if need_len > self.parity.len() {
            self.parity.resize(need_len, 0);
        }
        if need_len > self.max_len {
            self.max_len = need_len;
        }
        xor_len_prefixed_into(&mut self.parity[..self.max_len], pkt);
        self.count += 1;

        if self.count >= self.k {
            Some(self.emit_and_reset())
        } else {
            None
        }
    }

    pub fn poll_flush(&mut self, now: Instant) -> Option<Vec<u8>> {
        if !self.is_enabled() || self.count == 0 {
            return None;
        }
        if let Some(started) = self.group_started {
            if now.duration_since(started) >= self.flush_deadline {
                return Some(self.emit_and_reset());
            }
        }
        None
    }

    fn emit_and_reset(&mut self) -> Vec<u8> {
        let mut out = Vec::with_capacity(FEC_HDR_LEN + self.max_len);
        out.extend_from_slice(&self.base_seq.to_be_bytes());
        out.push(self.k as u8);
        out.push(self.count as u8);
        out.extend_from_slice(&self.parity[..self.max_len]);

        self.parity[..self.max_len].fill(0);
        self.count = 0;
        self.max_len = 0;
        self.group_started = None;
        out
    }
}

struct PendingFec {
    base_seq: u64,
    count: u8,
    parity: Vec<u8>,
    completed: bool,
}

enum GroupOutcome {
    AlreadyComplete,
    Waiting,
    Recovered(u64, Vec<u8>),
    StaleOrInvalid,
}

pub struct FecDecoder {
    k: usize,
    max_mtu: usize,
    highest_seq: u64,
    data_ring: Vec<Option<(u64, Vec<u8>)>>,
    pending_fec: VecDeque<PendingFec>,
}

impl FecDecoder {
    pub fn new(k: usize, max_mtu: usize) -> Self {
        Self {
            k: k.min(MAX_FEC_K),
            max_mtu,
            highest_seq: 0,
            data_ring: vec![None; DATA_RING_SIZE],
            pending_fec: VecDeque::with_capacity(PENDING_FEC_RING),
        }
    }

    pub fn is_enabled(&self) -> bool {
        self.k >= 2
    }

    pub fn reset(&mut self) {
        self.highest_seq = 0;
        self.data_ring.fill(None);
        self.pending_fec.clear();
    }

    fn record_data(&mut self, seq: u64, pkt: &[u8]) {
        if seq == 0 {
            return;
        }
        if seq > self.highest_seq {
            self.highest_seq = seq;
        } else if self.highest_seq - seq >= DATA_RING_SIZE as u64 {
            return;
        }
        let idx = (seq as usize) % DATA_RING_SIZE;
        if let Some((existing_seq, _)) = &self.data_ring[idx] {
            if *existing_seq >= seq {
                return;
            }
        }
        self.data_ring[idx] = Some((seq, pkt.to_vec()));
    }

    fn mark_or_insert_pending(
        &mut self,
        base_seq: u64,
        count: u8,
        parity: Vec<u8>,
        completed: bool,
    ) {
        if let Some(existing) = self
            .pending_fec
            .iter_mut()
            .find(|g| g.base_seq == base_seq && g.count == count)
        {
            existing.completed = completed;
            if !completed && existing.parity.is_empty() {
                existing.parity = parity;
            }
            return;
        }
        if self.pending_fec.len() >= PENDING_FEC_RING {
            self.pending_fec.pop_front();
        }
        self.pending_fec.push_back(PendingFec {
            base_seq,
            count,
            parity,
            completed,
        });
    }

    pub fn on_data(&mut self, seq: u64, pkt: &[u8]) -> Option<(u64, Vec<u8>)> {
        if !self.is_enabled() || seq == 0 {
            return None;
        }
        self.record_data(seq, pkt);

        let mut recovered_out: Option<(u64, Vec<u8>)> = None;
        for grp in &mut self.pending_fec {
            if grp.completed {
                continue;
            }
            let end_seq = grp.base_seq.saturating_add(grp.count as u64);
            if seq < grp.base_seq || seq >= end_seq {
                continue;
            }
            match Self::try_recover_group(
                grp.base_seq,
                grp.count,
                &grp.parity,
                &self.data_ring,
                self.highest_seq,
                self.max_mtu,
            ) {
                GroupOutcome::Recovered(rec_seq, rec_pkt) => {
                    grp.completed = true;
                    recovered_out = Some((rec_seq, rec_pkt));
                    break;
                }
                GroupOutcome::AlreadyComplete | GroupOutcome::StaleOrInvalid => {
                    grp.completed = true;
                }
                GroupOutcome::Waiting => {}
            }
        }
        if let Some((rec_seq, ref rec_pkt)) = recovered_out {
            self.record_data(rec_seq, rec_pkt);
        }
        recovered_out
    }

    pub fn on_fec(&mut self, fec_payload: &[u8]) -> Option<(u64, Vec<u8>)> {
        if fec_payload.len() < FEC_HDR_LEN + 22 {
            return None;
        }
        let base_seq = u64::from_be_bytes(fec_payload[0..8].try_into().unwrap());
        let k_wire = fec_payload[8] as usize;
        let count = fec_payload[9] as usize;
        let parity = &fec_payload[FEC_HDR_LEN..];
        if base_seq == 0
            || base_seq.checked_add(count as u64).is_none()
            || !(2..=MAX_FEC_K).contains(&k_wire)
            || !(1..=MAX_FEC_K).contains(&count)
            || count > k_wire
            || parity.len() < 22
            || parity.len() > 2 + self.max_mtu
        {
            return None;
        }
        if !self.is_enabled() {
            self.k = k_wire;
        } else if k_wire != self.k {
            return None;
        }

        if let Some(existing) = self
            .pending_fec
            .iter()
            .find(|g| g.base_seq == base_seq && g.count == count as u8)
        {
            if existing.completed {
                return None;
            }
        }

        match Self::try_recover_group(
            base_seq,
            count as u8,
            parity,
            &self.data_ring,
            self.highest_seq,
            self.max_mtu,
        ) {
            GroupOutcome::Recovered(rec_seq, rec_pkt) => {
                self.record_data(rec_seq, &rec_pkt);
                self.mark_or_insert_pending(base_seq, count as u8, Vec::new(), true);
                Some((rec_seq, rec_pkt))
            }
            GroupOutcome::AlreadyComplete => {
                self.mark_or_insert_pending(base_seq, count as u8, Vec::new(), true);
                None
            }
            GroupOutcome::Waiting => {
                self.mark_or_insert_pending(base_seq, count as u8, parity.to_vec(), false);
                None
            }
            GroupOutcome::StaleOrInvalid => None,
        }
    }

    fn try_recover_group(
        base_seq: u64,
        count: u8,
        parity: &[u8],
        data_ring: &[Option<(u64, Vec<u8>)>],
        highest_seq: u64,
        max_mtu: usize,
    ) -> GroupOutcome {
        let count_u64 = count as u64;
        let Some(end_seq) = base_seq.checked_add(count_u64) else {
            return GroupOutcome::StaleOrInvalid;
        };
        if highest_seq >= DATA_RING_SIZE as u64 && base_seq <= highest_seq - DATA_RING_SIZE as u64 {
            return GroupOutcome::StaleOrInvalid;
        }

        let mut missing_seq: Option<u64> = None;
        let mut missing_count: usize = 0;
        for s in base_seq..end_seq {
            let idx = (s as usize) % DATA_RING_SIZE;
            let present = matches!(&data_ring[idx], Some((stored, _)) if *stored == s);
            if !present {
                missing_seq = Some(s);
                missing_count += 1;
                if missing_count >= 2 {
                    return GroupOutcome::Waiting;
                }
            }
        }
        let Some(target_seq) = missing_seq else {
            return GroupOutcome::AlreadyComplete;
        };

        let mut recovered = parity.to_vec();
        for s in base_seq..end_seq {
            if s != target_seq {
                let idx = (s as usize) % DATA_RING_SIZE;
                let Some((stored, slot_pkt)) = &data_ring[idx] else {
                    return GroupOutcome::StaleOrInvalid;
                };
                if *stored != s || 2 + slot_pkt.len() > recovered.len() {
                    return GroupOutcome::StaleOrInvalid;
                }
                xor_len_prefixed_into(&mut recovered, slot_pkt);
            }
        }
        if recovered.len() < 22 {
            return GroupOutcome::StaleOrInvalid;
        }
        let pkt_len = u16::from_be_bytes([recovered[0], recovered[1]]) as usize;
        if pkt_len < 20 || pkt_len > max_mtu || 2 + pkt_len > recovered.len() {
            return GroupOutcome::StaleOrInvalid;
        }
        let pkt = recovered[2..2 + pkt_len].to_vec();
        if !valid_ipv4_packet(&pkt, max_mtu) {
            return GroupOutcome::StaleOrInvalid;
        }
        GroupOutcome::Recovered(target_seq, pkt)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn dummy_ipv4(id: u16, payload_len: usize) -> Vec<u8> {
        let total = 20 + payload_len;
        let mut pkt = vec![0u8; total];
        pkt[0] = 0x45;
        pkt[2..4].copy_from_slice(&(total as u16).to_be_bytes());
        pkt[4..6].copy_from_slice(&id.to_be_bytes());
        pkt[9] = 17;
        pkt[12..16].copy_from_slice(&[10, 203, 200, 2]);
        pkt[16..20].copy_from_slice(&[10, 203, 200, 1]);
        for (i, b) in pkt[20..].iter_mut().enumerate() {
            *b = (i as u8).wrapping_add(id as u8);
        }
        pkt
    }

    #[test]
    fn fec_recovers_single_dropped_packet_of_varying_lengths() {
        let now = Instant::now();
        let mut enc = FecEncoder::new(8, Duration::from_millis(2));
        let mut dec = FecDecoder::new(8, 1500);

        let pkts: Vec<Vec<u8>> = (1..=8).map(|i| dummy_ipv4(i as u16, 30 + i * 71)).collect();
        let mut fec_frame = None;
        for (idx, p) in pkts.iter().enumerate() {
            let out = enc.push_packet((idx + 1) as u64, p, now);
            if idx < 7 {
                assert!(out.is_none());
            } else {
                fec_frame = out;
            }
        }
        let fec_frame = fec_frame.expect("fec emitted on 8th packet");

        // Drop packet #4 (seq=4), deliver the other 7
        for (idx, p) in pkts.iter().enumerate() {
            if idx != 3 {
                assert!(dec.on_data((idx + 1) as u64, p).is_none());
            }
        }
        let (rec_seq, rec_pkt) = dec.on_fec(&fec_frame).expect("recovers dropped pkt 4");
        assert_eq!(rec_seq, 4);
        assert_eq!(rec_pkt, pkts[3]);
    }

    #[test]
    fn fec_recovers_when_fec_arrives_before_last_data_packet() {
        let now = Instant::now();
        let mut enc = FecEncoder::new(4, Duration::from_millis(2));
        let mut dec = FecDecoder::new(4, 1500);
        let pkts: Vec<Vec<u8>> = (1..=4)
            .map(|i| dummy_ipv4(i as u16, 100 + i * 17))
            .collect();

        let mut fec_frame = None;
        for (idx, p) in pkts.iter().enumerate() {
            if let Some(f) = enc.push_packet((idx + 1) as u64, p, now) {
                fec_frame = Some(f);
            }
        }
        let fec_frame = fec_frame.unwrap();

        assert!(dec.on_data(1, &pkts[0]).is_none());
        assert!(dec.on_data(3, &pkts[2]).is_none());
        assert!(dec.on_fec(&fec_frame).is_none()); // missing 2 and 4 -> cannot recover yet
        let (rec_seq, rec_pkt) = dec.on_data(4, &pkts[3]).expect("recovers seq 2");
        assert_eq!(rec_seq, 2);
        assert_eq!(rec_pkt, pkts[1]);
    }

    #[test]
    fn fec_deadline_flush_handles_partial_group() {
        let t0 = Instant::now();
        let mut enc = FecEncoder::new(8, Duration::from_millis(2));
        let p1 = dummy_ipv4(1, 64);
        let p2 = dummy_ipv4(2, 128);
        assert!(enc.push_packet(1, &p1, t0).is_none());
        assert!(enc.push_packet(2, &p2, t0).is_none());
        assert!(enc.poll_flush(t0 + Duration::from_millis(1)).is_none());
        let fec = enc
            .poll_flush(t0 + Duration::from_millis(3))
            .expect("flushes partial group after 2ms");

        let mut dec = FecDecoder::new(8, 1500);
        assert!(dec.on_data(1, &p1).is_none());
        let (seq, rec) = dec
            .on_fec(&fec)
            .expect("recovers seq 2 from partial 2-pkt group");
        assert_eq!(seq, 2);
        assert_eq!(rec, p2);
    }

    #[test]
    fn fec_recovers_full_group_after_partial_poll_flush() {
        let t0 = Instant::now();
        let mut enc = FecEncoder::new(8, Duration::from_millis(2));
        let mut dec = FecDecoder::new(8, 1500);

        let burst1: Vec<Vec<u8>> = (1..=3).map(|i| dummy_ipv4(i as u16, 40 + i * 19)).collect();
        for (idx, p) in burst1.iter().enumerate() {
            assert!(enc.push_packet((idx + 1) as u64, p, t0).is_none());
        }
        let fec1 = enc
            .poll_flush(t0 + Duration::from_millis(3))
            .expect("partial flush after 3 packets");
        for (idx, p) in burst1.iter().enumerate() {
            assert!(dec.on_data((idx + 1) as u64, p).is_none());
        }
        assert!(dec.on_fec(&fec1).is_none());

        // Subsequent full group seq=4..=11 (base_seq=4, (4-1)%8 != 0), drop seq=6
        let t1 = t0 + Duration::from_millis(5);
        let burst2: Vec<Vec<u8>> = (4..=11)
            .map(|i| dummy_ipv4(i as u16, 60 + i * 31))
            .collect();
        let mut fec2 = None;
        for (idx, p) in burst2.iter().enumerate() {
            let seq = (idx + 4) as u64;
            if let Some(f) = enc.push_packet(seq, p, t1) {
                fec2 = Some(f);
            }
        }
        let fec2 = fec2.expect("full group emitted on seq=11");

        for (idx, p) in burst2.iter().enumerate() {
            let seq = (idx + 4) as u64;
            if seq != 6 {
                assert!(dec.on_data(seq, p).is_none());
            }
        }
        let (rec_seq, rec_pkt) = dec
            .on_fec(&fec2)
            .expect("recovers seq=6 in unaligned group after partial poll_flush");
        assert_eq!(rec_seq, 6);
        assert_eq!(rec_pkt, burst2[2]);

        // Duplicate FEC or late arrival of seq=6 must not recover twice
        assert!(dec.on_fec(&fec2).is_none());
        assert!(dec.on_data(6, &burst2[2]).is_none());
    }

    #[test]
    fn fec_recovers_unaligned_group_when_fec_arrives_before_last_data() {
        let t0 = Instant::now();
        let mut enc = FecEncoder::new(8, Duration::from_millis(2));
        let mut dec = FecDecoder::new(8, 1500);

        // Partial flush of 1 packet (seq=1) -> drop seq=1, recover via FEC count=1
        let p1 = dummy_ipv4(1, 52);
        assert!(enc.push_packet(1, &p1, t0).is_none());
        let fec1 = enc
            .poll_flush(t0 + Duration::from_millis(3))
            .expect("single-packet partial flush");
        let (rec1_seq, rec1_pkt) = dec.on_fec(&fec1).expect("recovers seq=1 from count=1 FEC");
        assert_eq!(rec1_seq, 1);
        assert_eq!(rec1_pkt, p1);

        // Subsequent group seq=2..=9 (unaligned base_seq=2), drop seq=5, deliver FEC before seq=9
        let t1 = t0 + Duration::from_millis(5);
        let pkts: Vec<Vec<u8>> = (2..=9).map(|i| dummy_ipv4(i as u16, 80 + i * 23)).collect();
        let mut fec2 = None;
        for (idx, p) in pkts.iter().enumerate() {
            if let Some(f) = enc.push_packet((idx + 2) as u64, p, t1) {
                fec2 = Some(f);
            }
        }
        let fec2 = fec2.expect("emits group 2..=9");

        for (idx, p) in pkts.iter().enumerate() {
            let seq = (idx + 2) as u64;
            if seq != 5 && seq != 9 {
                assert!(dec.on_data(seq, p).is_none());
            }
        }
        assert!(dec.on_fec(&fec2).is_none()); // missing 5 and 9 -> buffered
        let (rec_seq, rec_pkt) = dec
            .on_data(9, &pkts[7])
            .expect("on_data(9) triggers recovery of seq=5");
        assert_eq!(rec_seq, 5);
        assert_eq!(rec_pkt, pkts[3]);
    }
}
