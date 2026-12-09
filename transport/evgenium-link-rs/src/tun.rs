use anyhow::{anyhow, bail, Context, Result};
use std::ffi::CString;
use std::fs::OpenOptions;
use std::net::Ipv4Addr;
use std::os::fd::{AsRawFd, FromRawFd, OwnedFd, RawFd};
use std::os::unix::fs::OpenOptionsExt;

const TUNSETIFF: libc::c_ulong = 0x4004_54ca;
const IFF_TUN: i16 = 0x0001;
const IFF_MULTI_QUEUE: i16 = 0x0100;
const IFF_NO_PI: i16 = 0x1000;
const CLONE_NEWNET: libc::c_int = 0x4000_0000;

const SIOCGIFFLAGS: libc::c_ulong = 0x8913;
const SIOCSIFFLAGS: libc::c_ulong = 0x8914;
const SIOCSIFADDR: libc::c_ulong = 0x8916;
const SIOCSIFNETMASK: libc::c_ulong = 0x891c;
const SIOCSIFMTU: libc::c_ulong = 0x8922;
const SIOCSIFTXQLEN: libc::c_ulong = 0x8943;

#[repr(C)]
struct IfReqFlags {
    ifr_name: [u8; 16],
    ifr_flags: i16,
    _pad: [u8; 22],
}

#[repr(C)]
struct IfReqInt {
    ifr_name: [u8; 16],
    ifr_ivalue: libc::c_int,
    _pad: [u8; 20],
}

#[repr(C)]
struct IfReqAddr {
    ifr_name: [u8; 16],
    ifr_addr: libc::sockaddr_in,
    _pad: [u8; 8],
}

pub struct TunQueue {
    fd: OwnedFd,
}

impl TunQueue {
    pub fn as_raw_fd(&self) -> RawFd {
        self.fd.as_raw_fd()
    }

    pub fn read(&self, buf: &mut [u8]) -> std::io::Result<usize> {
        let rc = unsafe { libc::read(self.fd.as_raw_fd(), buf.as_mut_ptr().cast(), buf.len()) };
        if rc < 0 {
            Err(std::io::Error::last_os_error())
        } else {
            Ok(rc as usize)
        }
    }

    pub fn write(&self, buf: &[u8]) -> std::io::Result<usize> {
        let rc = unsafe { libc::write(self.fd.as_raw_fd(), buf.as_ptr().cast(), buf.len()) };
        if rc < 0 {
            Err(std::io::Error::last_os_error())
        } else {
            Ok(rc as usize)
        }
    }
}

pub struct TunConfig<'a> {
    pub name: &'a str,
    pub netns: Option<&'a str>,
    pub queues: usize,
    pub mtu: u16,
    pub txqueuelen: i32,
    pub cidr: Option<(Ipv4Addr, u8)>,
}

pub fn parse_cidr(s: &str) -> Result<(Ipv4Addr, u8)> {
    let (ip_str, prefix_str) = s
        .trim()
        .split_once('/')
        .ok_or_else(|| anyhow!("expected IPv4 CIDR like 10.203.200.2/30, got '{s}'"))?;
    let ip: Ipv4Addr = ip_str.parse().context("invalid IPv4 address in CIDR")?;
    let prefix: u8 = prefix_str
        .parse()
        .context("invalid prefix length in CIDR")?;
    if prefix > 32 {
        bail!("prefix length {prefix} > 32");
    }
    Ok((ip, prefix))
}

fn make_ifr_name(name: &str) -> Result<[u8; 16]> {
    let bytes = name.as_bytes();
    if bytes.is_empty() || bytes.len() >= 16 {
        bail!("TUN device name '{name}' must be 1..=15 bytes");
    }
    let mut out = [0u8; 16];
    out[..bytes.len()].copy_from_slice(bytes);
    Ok(out)
}

fn open_netns_fd(name: &str) -> Result<OwnedFd> {
    let candidates = [
        format!("/run/netns/{name}"),
        format!("/var/run/netns/{name}"),
    ];
    for p in &candidates {
        if let Ok(f) = OpenOptions::new().read(true).open(p) {
            return Ok(OwnedFd::from(f));
        }
    }
    bail!("netns '{name}' not found under /run/netns or /var/run/netns")
}

fn enter_netns(fd: RawFd) -> Result<()> {
    let rc = unsafe { libc::setns(fd, CLONE_NEWNET) };
    if rc != 0 {
        return Err(std::io::Error::last_os_error()).context("setns(CLONE_NEWNET) failed");
    }
    Ok(())
}

pub fn open_tun_queues(cfg: &TunConfig<'_>) -> Result<Vec<TunQueue>> {
    let ifr_name = make_ifr_name(cfg.name)?;
    let queues = cfg.queues.clamp(1, 16);

    let orig_ns = if cfg.netns.is_some() {
        Some(OwnedFd::from(
            OpenOptions::new()
                .read(true)
                .open("/proc/self/ns/net")
                .context("failed to open /proc/self/ns/net")?,
        ))
    } else {
        None
    };

    if let Some(ns_name) = cfg.netns {
        let target_ns = open_netns_fd(ns_name)?;
        enter_netns(target_ns.as_raw_fd())?;
    }

    let result = open_tun_in_current_netns(cfg, ifr_name, queues);

    if let Some(ref orig) = orig_ns {
        let _ = enter_netns(orig.as_raw_fd());
    }

    result
}

fn open_tun_in_current_netns(
    cfg: &TunConfig<'_>,
    ifr_name: [u8; 16],
    queues: usize,
) -> Result<Vec<TunQueue>> {
    let mut out = Vec::with_capacity(queues);
    let flags = if queues > 1 {
        IFF_TUN | IFF_NO_PI | IFF_MULTI_QUEUE
    } else {
        IFF_TUN | IFF_NO_PI
    };

    for q in 0..queues {
        let f = OpenOptions::new()
            .read(true)
            .write(true)
            .custom_flags(libc::O_NONBLOCK | libc::O_CLOEXEC)
            .open("/dev/net/tun")
            .context("open /dev/net/tun failed")?;
        let mut req = IfReqFlags {
            ifr_name,
            ifr_flags: flags,
            _pad: [0u8; 22],
        };
        let rc = unsafe { libc::ioctl(f.as_raw_fd(), TUNSETIFF, &mut req) };
        if rc < 0 {
            return Err(std::io::Error::last_os_error())
                .with_context(|| format!("ioctl(TUNSETIFF) failed on queue {q}"));
        }
        out.push(TunQueue {
            fd: OwnedFd::from(f),
        });
    }

    configure_tun_interface(ifr_name, cfg)?;
    Ok(out)
}

fn configure_tun_interface(ifr_name: [u8; 16], cfg: &TunConfig<'_>) -> Result<()> {
    let sock_raw = unsafe { libc::socket(libc::AF_INET, libc::SOCK_DGRAM | libc::SOCK_CLOEXEC, 0) };
    if sock_raw < 0 {
        return Err(std::io::Error::last_os_error()).context("socket(AF_INET, SOCK_DGRAM) failed");
    }
    let sock = unsafe { OwnedFd::from_raw_fd(sock_raw) };

    let mut mtu_req = IfReqInt {
        ifr_name,
        ifr_ivalue: cfg.mtu as libc::c_int,
        _pad: [0u8; 20],
    };
    if unsafe { libc::ioctl(sock.as_raw_fd(), SIOCSIFMTU, &mut mtu_req) } < 0 {
        return Err(std::io::Error::last_os_error()).context("SIOCSIFMTU failed");
    }

    let mut qlen_req = IfReqInt {
        ifr_name,
        ifr_ivalue: cfg.txqueuelen,
        _pad: [0u8; 20],
    };
    if unsafe { libc::ioctl(sock.as_raw_fd(), SIOCSIFTXQLEN, &mut qlen_req) } < 0 {
        let err = std::io::Error::last_os_error();
        if err.raw_os_error() != Some(libc::EPERM) {
            return Err(err).context("SIOCSIFTXQLEN failed");
        }
        eprintln!(
            "warn: SIOCSIFTXQLEN({}) returned EPERM (unprivileged userns); continuing with kernel default txqueuelen",
            cfg.txqueuelen
        );
    }

    if let Some((ip, prefix)) = cfg.cidr {
        let mut addr_req = IfReqAddr {
            ifr_name,
            ifr_addr: ipv4_to_sockaddr(ip),
            _pad: [0u8; 8],
        };
        if unsafe { libc::ioctl(sock.as_raw_fd(), SIOCSIFADDR, &mut addr_req) } < 0 {
            return Err(std::io::Error::last_os_error()).context("SIOCSIFADDR failed");
        }

        let mask_u32 = if prefix == 0 {
            0u32
        } else {
            !0u32 << (32 - prefix)
        };
        let mask_ip = Ipv4Addr::from(mask_u32);
        let mut mask_req = IfReqAddr {
            ifr_name,
            ifr_addr: ipv4_to_sockaddr(mask_ip),
            _pad: [0u8; 8],
        };
        if unsafe { libc::ioctl(sock.as_raw_fd(), SIOCSIFNETMASK, &mut mask_req) } < 0 {
            return Err(std::io::Error::last_os_error()).context("SIOCSIFNETMASK failed");
        }
    }

    let mut flags_req = IfReqFlags {
        ifr_name,
        ifr_flags: 0,
        _pad: [0u8; 22],
    };
    if unsafe { libc::ioctl(sock.as_raw_fd(), SIOCGIFFLAGS, &mut flags_req) } < 0 {
        return Err(std::io::Error::last_os_error()).context("SIOCGIFFLAGS failed");
    }
    flags_req.ifr_flags |= (libc::IFF_UP | libc::IFF_RUNNING) as i16;
    if unsafe { libc::ioctl(sock.as_raw_fd(), SIOCSIFFLAGS, &mut flags_req) } < 0 {
        return Err(std::io::Error::last_os_error()).context("SIOCSIFFLAGS failed");
    }

    let _ = CString::new(cfg.name);
    Ok(())
}

fn ipv4_to_sockaddr(ip: Ipv4Addr) -> libc::sockaddr_in {
    libc::sockaddr_in {
        sin_family: libc::AF_INET as libc::sa_family_t,
        sin_port: 0,
        sin_addr: libc::in_addr {
            s_addr: u32::from_ne_bytes(ip.octets()),
        },
        sin_zero: [0; 8],
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parse_cidr_valid_and_invalid() {
        assert_eq!(
            parse_cidr("10.203.200.2/30").unwrap(),
            (Ipv4Addr::new(10, 203, 200, 2), 30)
        );
        assert!(parse_cidr("10.203.200.2").is_err());
        assert!(parse_cidr("10.203.200.2/33").is_err());
    }
}
