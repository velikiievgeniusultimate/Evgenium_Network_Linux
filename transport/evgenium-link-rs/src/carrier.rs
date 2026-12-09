use crate::wire::strip_outer_ipv4;
use anyhow::{bail, Context, Result};
use std::net::Ipv4Addr;
use std::os::fd::{AsRawFd, FromRawFd, OwnedFd, RawFd};

const SO_SNDBUFFORCE: libc::c_int = 32;
const SO_RCVBUFFORCE: libc::c_int = 33;
pub const MAX_BATCH: usize = 64;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum TransportMode {
    Raw,
    Udp,
}

impl TransportMode {
    pub fn parse(s: &str) -> Result<Self> {
        match s.trim().to_ascii_lowercase().as_str() {
            "raw" => Ok(Self::Raw),
            "udp" => Ok(Self::Udp),
            other => bail!("unsupported transport '{other}', expected raw | udp"),
        }
    }
}

pub struct CarrierSocket {
    fd: OwnedFd,
    pub mode: TransportMode,
    pub proto_id: u8,
    pub local_port: u16,
    pub peer_ip: Ipv4Addr,
    peer_addr: libc::sockaddr_in,
    pub actual_rcvbuf: i32,
    pub actual_sndbuf: i32,
}

impl CarrierSocket {
    pub fn open_raw(
        proto: u8,
        local_ip: Ipv4Addr,
        peer_ip: Ipv4Addr,
        buf_mb: usize,
    ) -> Result<Self> {
        let raw = unsafe {
            libc::socket(
                libc::AF_INET,
                libc::SOCK_RAW | libc::SOCK_NONBLOCK | libc::SOCK_CLOEXEC,
                proto as libc::c_int,
            )
        };
        if raw < 0 {
            return Err(std::io::Error::last_os_error())
                .with_context(|| format!("socket(AF_INET, SOCK_RAW, {proto}) failed"));
        }
        let fd = unsafe { OwnedFd::from_raw_fd(raw) };

        let hdrincl: libc::c_int = 0;
        if unsafe {
            libc::setsockopt(
                fd.as_raw_fd(),
                libc::IPPROTO_IP,
                libc::IP_HDRINCL,
                (&hdrincl as *const libc::c_int).cast(),
                std::mem::size_of::<libc::c_int>() as libc::socklen_t,
            )
        } < 0
        {
            return Err(std::io::Error::last_os_error()).context("setsockopt(IP_HDRINCL=0) failed");
        }

        let (actual_rcvbuf, actual_sndbuf) = apply_socket_buffers(fd.as_raw_fd(), buf_mb);
        bind_ipv4(fd.as_raw_fd(), local_ip, 0)
            .with_context(|| format!("bind raw proto {proto} to {local_ip} failed"))?;

        Ok(Self {
            fd,
            mode: TransportMode::Raw,
            proto_id: proto,
            local_port: 0,
            peer_ip,
            peer_addr: make_sockaddr_in(peer_ip, 0),
            actual_rcvbuf,
            actual_sndbuf,
        })
    }

    pub fn open_udp(
        proto_label: u8,
        local_ip: Ipv4Addr,
        local_port: u16,
        peer_ip: Ipv4Addr,
        peer_port: u16,
        buf_mb: usize,
    ) -> Result<Self> {
        let raw = unsafe {
            libc::socket(
                libc::AF_INET,
                libc::SOCK_DGRAM | libc::SOCK_NONBLOCK | libc::SOCK_CLOEXEC,
                0,
            )
        };
        if raw < 0 {
            return Err(std::io::Error::last_os_error())
                .context("socket(AF_INET, SOCK_DGRAM) failed");
        }
        let fd = unsafe { OwnedFd::from_raw_fd(raw) };
        let (actual_rcvbuf, actual_sndbuf) = apply_socket_buffers(fd.as_raw_fd(), buf_mb);
        bind_ipv4(fd.as_raw_fd(), local_ip, local_port)
            .with_context(|| format!("bind udp {local_ip}:{local_port} failed"))?;
        let bound_port = getsockname_port(fd.as_raw_fd()).unwrap_or(local_port);

        Ok(Self {
            fd,
            mode: TransportMode::Udp,
            proto_id: proto_label,
            local_port: bound_port,
            peer_ip,
            peer_addr: make_sockaddr_in(peer_ip, peer_port),
            actual_rcvbuf,
            actual_sndbuf,
        })
    }

    pub fn set_peer_port(&mut self, peer_port: u16) {
        self.peer_addr = make_sockaddr_in(self.peer_ip, peer_port);
    }

    pub fn as_raw_fd(&self) -> RawFd {
        self.fd.as_raw_fd()
    }

    pub fn send_one(&self, payload: &[u8]) -> std::io::Result<usize> {
        let rc = unsafe {
            libc::sendto(
                self.fd.as_raw_fd(),
                payload.as_ptr().cast(),
                payload.len(),
                libc::MSG_DONTWAIT,
                (&self.peer_addr as *const libc::sockaddr_in).cast(),
                std::mem::size_of::<libc::sockaddr_in>() as libc::socklen_t,
            )
        };
        if rc < 0 {
            Err(std::io::Error::last_os_error())
        } else {
            Ok(rc as usize)
        }
    }

    /// Sends up to `MAX_BATCH` payloads in a single `sendmmsg` syscall.
    /// Returns `(sent_count, err_count)`.
    pub fn send_batch(&self, payloads: &[&[u8]]) -> (usize, usize) {
        if payloads.is_empty() {
            return (0, 0);
        }
        let mut sent_total = 0usize;
        let mut err_total = 0usize;

        for chunk in payloads.chunks(MAX_BATCH) {
            let mut iovs: [libc::iovec; MAX_BATCH] = unsafe { std::mem::zeroed() };
            let mut msgs: [libc::mmsghdr; MAX_BATCH] = unsafe { std::mem::zeroed() };
            let mut peer = self.peer_addr;
            let addr_len = std::mem::size_of::<libc::sockaddr_in>() as libc::socklen_t;

            for (i, p) in chunk.iter().enumerate() {
                iovs[i] = libc::iovec {
                    iov_base: p.as_ptr() as *mut libc::c_void,
                    iov_len: p.len(),
                };
                msgs[i].msg_hdr.msg_name = (&mut peer as *mut libc::sockaddr_in).cast();
                msgs[i].msg_hdr.msg_namelen = addr_len;
                msgs[i].msg_hdr.msg_iov = &mut iovs[i];
                msgs[i].msg_hdr.msg_iovlen = 1;
            }

            let rc = unsafe {
                libc::sendmmsg(
                    self.fd.as_raw_fd(),
                    msgs.as_mut_ptr(),
                    chunk.len() as libc::c_uint,
                    libc::MSG_DONTWAIT,
                )
            };
            if rc < 0 {
                err_total += chunk.len();
            } else {
                let n = rc as usize;
                sent_total += n;
                err_total += chunk.len().saturating_sub(n);
            }
        }
        (sent_total, err_total)
    }

    /// Receives up to `bufs.len().min(MAX_BATCH)` packets via `recvmmsg`.
    /// Populates `lens[i]` and `srcs[i]` and returns count received, or `WouldBlock`.
    pub fn recv_batch(
        &self,
        bufs: &mut [Vec<u8>],
        lens: &mut [usize],
        srcs: &mut [Ipv4Addr],
    ) -> std::io::Result<usize> {
        let count = bufs.len().min(lens.len()).min(srcs.len()).min(MAX_BATCH);
        if count == 0 {
            return Ok(0);
        }
        let mut iovs: [libc::iovec; MAX_BATCH] = unsafe { std::mem::zeroed() };
        let mut addrs: [libc::sockaddr_in; MAX_BATCH] = unsafe { std::mem::zeroed() };
        let mut msgs: [libc::mmsghdr; MAX_BATCH] = unsafe { std::mem::zeroed() };
        let addr_len = std::mem::size_of::<libc::sockaddr_in>() as libc::socklen_t;

        for i in 0..count {
            iovs[i] = libc::iovec {
                iov_base: bufs[i].as_mut_ptr().cast(),
                iov_len: bufs[i].len(),
            };
            msgs[i].msg_hdr.msg_name = (&mut addrs[i] as *mut libc::sockaddr_in).cast();
            msgs[i].msg_hdr.msg_namelen = addr_len;
            msgs[i].msg_hdr.msg_iov = &mut iovs[i];
            msgs[i].msg_hdr.msg_iovlen = 1;
        }

        let rc = unsafe {
            libc::recvmmsg(
                self.fd.as_raw_fd(),
                msgs.as_mut_ptr(),
                count as libc::c_uint,
                libc::MSG_DONTWAIT,
                std::ptr::null_mut(),
            )
        };
        if rc < 0 {
            return Err(std::io::Error::last_os_error());
        }
        let n = rc as usize;
        for i in 0..n {
            lens[i] = msgs[i].msg_len as usize;
            srcs[i] = Ipv4Addr::from(addrs[i].sin_addr.s_addr.to_ne_bytes());
        }
        Ok(n)
    }

    #[inline]
    pub fn extract_payload<'a>(&self, raw: &'a [u8], msg_src: Ipv4Addr) -> Option<&'a [u8]> {
        match self.mode {
            TransportMode::Raw => strip_outer_ipv4(raw, self.peer_ip),
            TransportMode::Udp => {
                if msg_src == self.peer_ip {
                    Some(raw)
                } else {
                    None
                }
            }
        }
    }
}

fn make_sockaddr_in(ip: Ipv4Addr, port: u16) -> libc::sockaddr_in {
    libc::sockaddr_in {
        sin_family: libc::AF_INET as libc::sa_family_t,
        sin_port: port.to_be(),
        sin_addr: libc::in_addr {
            s_addr: u32::from_ne_bytes(ip.octets()),
        },
        sin_zero: [0; 8],
    }
}

fn bind_ipv4(fd: RawFd, ip: Ipv4Addr, port: u16) -> std::io::Result<()> {
    let sa = make_sockaddr_in(ip, port);
    let rc = unsafe {
        libc::bind(
            fd,
            (&sa as *const libc::sockaddr_in).cast(),
            std::mem::size_of::<libc::sockaddr_in>() as libc::socklen_t,
        )
    };
    if rc < 0 {
        Err(std::io::Error::last_os_error())
    } else {
        Ok(())
    }
}

fn apply_socket_buffers(fd: RawFd, buf_mb: usize) -> (i32, i32) {
    let want: libc::c_int = (buf_mb.clamp(1, 128) * 1024 * 1024) as libc::c_int;
    unsafe {
        if libc::setsockopt(
            fd,
            libc::SOL_SOCKET,
            SO_RCVBUFFORCE,
            (&want as *const libc::c_int).cast(),
            4,
        ) != 0
        {
            libc::setsockopt(
                fd,
                libc::SOL_SOCKET,
                libc::SO_RCVBUF,
                (&want as *const libc::c_int).cast(),
                4,
            );
        }
        if libc::setsockopt(
            fd,
            libc::SOL_SOCKET,
            SO_SNDBUFFORCE,
            (&want as *const libc::c_int).cast(),
            4,
        ) != 0
        {
            libc::setsockopt(
                fd,
                libc::SOL_SOCKET,
                libc::SO_SNDBUF,
                (&want as *const libc::c_int).cast(),
                4,
            );
        }
    }
    (
        getsockopt_i32(fd, libc::SO_RCVBUF),
        getsockopt_i32(fd, libc::SO_SNDBUF),
    )
}

fn getsockname_port(fd: RawFd) -> Option<u16> {
    let mut sa: libc::sockaddr_in = unsafe { std::mem::zeroed() };
    let mut len = std::mem::size_of::<libc::sockaddr_in>() as libc::socklen_t;
    let rc = unsafe { libc::getsockname(fd, (&mut sa as *mut libc::sockaddr_in).cast(), &mut len) };
    if rc == 0 {
        Some(u16::from_be(sa.sin_port))
    } else {
        None
    }
}

fn getsockopt_i32(fd: RawFd, opt: libc::c_int) -> i32 {
    let mut val: libc::c_int = 0;
    let mut len: libc::socklen_t = 4;
    let rc = unsafe {
        libc::getsockopt(
            fd,
            libc::SOL_SOCKET,
            opt,
            (&mut val as *mut libc::c_int).cast(),
            &mut len,
        )
    };
    if rc == 0 {
        val
    } else {
        -1
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn udp_carrier_sendmmsg_recvmmsg_loopback() {
        let lo = Ipv4Addr::new(127, 0, 0, 1);
        let mut a = CarrierSocket::open_udp(142, lo, 0, lo, 0, 4).unwrap();
        let b = CarrierSocket::open_udp(142, lo, 0, lo, a.local_port, 4).unwrap();
        a.set_peer_port(b.local_port);

        let msgs: Vec<&[u8]> = vec![b"pkt-zero", b"pkt-one", b"pkt-two", b"pkt-three"];
        let (sent, errs) = a.send_batch(&msgs);
        assert_eq!(sent, 4);
        assert_eq!(errs, 0);

        let mut bufs = vec![vec![0u8; 256]; 8];
        let mut lens = [0usize; 8];
        let mut srcs = [Ipv4Addr::UNSPECIFIED; 8];

        let mut total = 0usize;
        for _ in 0..20 {
            match b.recv_batch(&mut bufs[total..], &mut lens[total..], &mut srcs[total..]) {
                Ok(n) => {
                    total += n;
                    if total == 4 {
                        break;
                    }
                }
                Err(e) if e.kind() == std::io::ErrorKind::WouldBlock => {
                    std::thread::sleep(std::time::Duration::from_millis(5));
                }
                Err(e) => panic!("recv_batch err: {e}"),
            }
        }
        assert_eq!(total, 4);
        for (i, expected) in msgs.iter().enumerate() {
            let p = b.extract_payload(&bufs[i][..lens[i]], srcs[i]).unwrap();
            assert_eq!(p, *expected);
        }
    }
}
