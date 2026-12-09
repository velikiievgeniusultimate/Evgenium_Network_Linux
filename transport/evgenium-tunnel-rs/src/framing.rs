use anyhow::{bail, Result};
use bytes::{BufMut, Bytes, BytesMut};
use tokio::io::{AsyncRead, AsyncReadExt};

pub const PREAMBLE_V1: &[u8; 8] = b"EVGT\x00\x01\x00\x00";
pub const PREAMBLE_V2: &[u8; 8] = b"EVGT\x00\x02\x00\x00";

pub const HEADER_SIZE: usize = 11;
pub const KIND_DATA: u8 = 1;
pub const KIND_PING: u8 = 2;
pub const KIND_PONG: u8 = 3;

pub const MAX_PAYLOAD_V1: usize = 4096;
pub const MAX_PAYLOAD_V2: usize = 65507;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ProtocolVersion {
    V1,
    V2,
}

impl ProtocolVersion {
    pub fn from_alpn(alpn: &[u8]) -> Result<Self> {
        match alpn {
            b"evgenium/2" => Ok(ProtocolVersion::V2),
            b"evgenium/1" => Ok(ProtocolVersion::V1),
            _ => bail!("unsupported_alpn"),
        }
    }

    pub fn preamble(self) -> &'static [u8; 8] {
        match self {
            ProtocolVersion::V1 => PREAMBLE_V1,
            ProtocolVersion::V2 => PREAMBLE_V2,
        }
    }

    pub fn max_payload(self) -> usize {
        match self {
            ProtocolVersion::V1 => MAX_PAYLOAD_V1,
            ProtocolVersion::V2 => MAX_PAYLOAD_V2,
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Frame {
    pub kind: u8,
    pub seq: u64,
    pub data: Bytes,
}

pub fn validate_header(kind: u8, len: usize, max_payload: usize) -> Result<()> {
    match kind {
        KIND_DATA => {
            if len == 0 || len > max_payload {
                bail!("invalid_data_frame_length");
            }
        }
        KIND_PING | KIND_PONG => {
            if len != 8 {
                bail!("invalid_control_frame_length");
            }
        }
        _ => bail!("invalid_frame_kind"),
    }
    Ok(())
}

impl Frame {
    pub fn data(seq: u64, data: Bytes) -> Self {
        Self {
            kind: KIND_DATA,
            seq,
            data,
        }
    }

    pub fn ping(ts_bytes: [u8; 8]) -> Self {
        Self {
            kind: KIND_PING,
            seq: 0,
            data: Bytes::copy_from_slice(&ts_bytes),
        }
    }

    pub fn pong(ts_bytes: [u8; 8]) -> Self {
        Self {
            kind: KIND_PONG,
            seq: 0,
            data: Bytes::copy_from_slice(&ts_bytes),
        }
    }

    pub fn encode_into(&self, dst: &mut BytesMut, max_payload: usize) -> Result<()> {
        validate_header(self.kind, self.data.len(), max_payload)?;
        dst.reserve(HEADER_SIZE + self.data.len());
        dst.put_u8(self.kind);
        dst.put_u16(self.data.len() as u16);
        dst.put_u64(self.seq);
        dst.extend_from_slice(&self.data);
        Ok(())
    }

    pub async fn decode_from<R: AsyncRead + Unpin>(
        reader: &mut R,
        max_payload: usize,
    ) -> Result<Self> {
        let mut hdr = [0u8; HEADER_SIZE];
        reader.read_exact(&mut hdr).await?;
        let kind = hdr[0];
        let len = u16::from_be_bytes([hdr[1], hdr[2]]) as usize;
        let seq = u64::from_be_bytes([
            hdr[3], hdr[4], hdr[5], hdr[6], hdr[7], hdr[8], hdr[9], hdr[10],
        ]);
        // Validate kind and len BEFORE allocating payload buffer.
        validate_header(kind, len, max_payload)?;
        let mut payload = vec![0u8; len];
        reader.read_exact(&mut payload).await?;
        Ok(Self {
            kind,
            seq,
            data: Bytes::from(payload),
        })
    }
}

#[derive(Debug, Default)]
pub struct SeqTracker {
    last_rx_seq: u64,
}

impl SeqTracker {
    pub fn check_data_seq(&mut self, seq: u64) -> Result<()> {
        if seq == 0 || seq <= self.last_rx_seq {
            bail!("sequence_replay");
        }
        self.last_rx_seq = seq;
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::Cursor;

    #[tokio::test]
    async fn frame_roundtrip_v1_and_v2() {
        for max_p in [MAX_PAYLOAD_V1, MAX_PAYLOAD_V2] {
            let f = Frame::data(42, Bytes::from_static(b"hello-evgenium"));
            let mut buf = BytesMut::new();
            f.encode_into(&mut buf, max_p).unwrap();
            assert_eq!(buf.len(), HEADER_SIZE + 14);
            let mut cur = Cursor::new(buf.freeze());
            let decoded = Frame::decode_from(&mut cur, max_p).await.unwrap();
            assert_eq!(decoded, f);
        }
    }

    #[tokio::test]
    async fn reject_invalid_length_before_alloc() {
        let mut raw = BytesMut::new();
        raw.put_u8(KIND_DATA);
        raw.put_u16(5000);
        raw.put_u64(1);
        // No payload bytes needed: must fail on header check for V1 (max 4096)
        let mut cur = Cursor::new(raw.freeze());
        let err = Frame::decode_from(&mut cur, MAX_PAYLOAD_V1).await;
        assert!(err.is_err());

        // Zero-length DATA rejected
        let mut raw_zero = BytesMut::new();
        raw_zero.put_u8(KIND_DATA);
        raw_zero.put_u16(0);
        raw_zero.put_u64(1);
        let mut cur_zero = Cursor::new(raw_zero.freeze());
        assert!(Frame::decode_from(&mut cur_zero, MAX_PAYLOAD_V2)
            .await
            .is_err());

        // Control frame with length != 8 rejected
        let mut raw_ping = BytesMut::new();
        raw_ping.put_u8(KIND_PING);
        raw_ping.put_u16(4);
        raw_ping.put_u64(0);
        let mut cur_ping = Cursor::new(raw_ping.freeze());
        assert!(Frame::decode_from(&mut cur_ping, MAX_PAYLOAD_V2)
            .await
            .is_err());
    }

    #[tokio::test]
    async fn reject_truncated_payload() {
        let mut raw = BytesMut::new();
        raw.put_u8(KIND_DATA);
        raw.put_u16(100);
        raw.put_u64(1);
        raw.extend_from_slice(b"short");
        let mut cur = Cursor::new(raw.freeze());
        assert!(Frame::decode_from(&mut cur, MAX_PAYLOAD_V2).await.is_err());
    }

    #[test]
    fn sequence_monotonicity_enforced() {
        let mut t = SeqTracker::default();
        assert!(t.check_data_seq(0).is_err());
        assert!(t.check_data_seq(1).is_ok());
        assert!(t.check_data_seq(5).is_ok());
        assert!(t.check_data_seq(5).is_err());
        assert!(t.check_data_seq(4).is_err());
    }
}
