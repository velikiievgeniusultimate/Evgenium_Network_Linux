"""Token IKEv2 client: isolated transport and guarded full-device Estonia egress."""
import concurrent.futures
import contextlib
import errno
import fcntl
import hashlib
import http.client
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import socket
import platform
import urllib.error
import urllib.parse
import urllib.request
import ssl
import stat
import subprocess
import tempfile
import time
import sys
from typing import NamedTuple

class Layout(NamedTuple):
    root: Path
    runtime: Path
    state: Path
    unit: str
    recovery: str
    guard: str
    namespace: str
    host: str
    peer: str
    host_table: str
    namespace_table: str
    guard_table: str
    command_prefix: str
    ike: str


CURRENT = Layout(Path('/etc/vpn-manager/tunnel'), Path('/run/evgenium-vpn'),
                 Path('/var/lib/vpn-manager/tunnel.json'),
                 'evgenium-vpn.service', 'evgenium-vpn-recovery.service', 'evgenium-vpn-killswitch.service',
                 'evn-vpn', 'evn-vpn-host', 'evn-vpn-peer', 'evgenium_vpn_host',
                 'evgenium_vpn_namespace', 'evgenium_vpn_guard', 'internal-vpn', 'evgenium-vpn')
# Versions through 0.5.8 used the former ingress host's name for local resources.
LEGACY = Layout(Path('/etc/vpn-manager/starfive-tunnel'), Path('/run/evgenium-starfive-tunnel'),
                Path('/var/lib/vpn-manager/starfive-tunnel.json'),
                'evgenium-starfive-tunnel.service', 'evgenium-starfive-tunnel-recover.service',
                'evgenium-starfive-full-guard.service', 'evn-starfive', 'evn-sf-host', 'evn-sf-peer',
                'evgenium_starfive_lab_host', 'evn_starfive_guard', 'evn_starfive_full', 'internal-starfive', 'starfive')
UNIT_DIR = Path('/etc/systemd/system')
LAYOUT_TRANSACTION = Path('/var/lib/vpn-manager/tunnel-layout-transition')


def use_layout(layout):
    global LAYOUT, ROOT, RUNTIME, STATE, UNIT, RECOVERY_UNIT, GUARD_UNIT, NS, HOST, PEER, NFT, NAMESPACE_GUARD, FULL_GUARD
    LAYOUT = layout
    ROOT, RUNTIME, STATE = layout.root, layout.runtime, layout.state
    UNIT, RECOVERY_UNIT, GUARD_UNIT = layout.unit, layout.recovery, layout.guard
    NS, HOST, PEER = layout.namespace, layout.host, layout.peer
    NFT, NAMESPACE_GUARD, FULL_GUARD = layout.host_table, layout.namespace_table, layout.guard_table


use_layout(CURRENT)
NETWORK = '172.29.246.0/30'
CLIENT = '172.29.246.2'
GATEWAY = '172.29.246.1'
TABLE = 51824
PRIORITY = 75
SERVER = '195.209.211.163'
IKE_PORT = 24550
ENDPOINTS = (SERVER, '38.180.164.67')
CANDIDATES = (
 {'id':'ru-udp','address':SERVER,'identity':SERVER,'port':24550,'tls':False,'label':'HSVDS → Эстония'},
 {'id':'ee-tls','address':'38.180.164.67','identity':'38.180.164.67','port':443,'tls':True,'label':'Эстония через TLS'},
 {'id':'ee-evgt','address':'38.180.164.67','identity':'38.180.164.67','port':443,'tls':False,'evgt':True,'label':'Эстония через EvgeniumTunnel'},
 {'id':'ee-evgt-ru','address':'38.180.164.67','identity':'38.180.164.67','port':443,'tls':False,'evgt':True,'transport_address':SERVER,'transport_port':24579,'label':'EvgeniumTunnel · HSVDS → Эстония'},
)
ACTIVE = CANDIDATES[0]
rank_api = None
support_api = None
tls_api = None
TLS_PROCESS = None
# Kept only for removing routes installed by pre-migration versions.
LEGACY_ENDPOINTS = ('109.194.67.159', '192.168.0.163')
HEALTH = '10.77.0.1'
REQID = 177
TOKEN_PATTERN = r'EVN1-[A-Za-z0-9_-]{43}'
STOP = False
DNS_PROCESS = None
policy = None
PINNED_CA = '-----BEGIN CERTIFICATE-----\nMIIEODCCAqCgAwIBAgIUbkJ+8SaqAgwY1RDAjZRTjcqQ9eMwDQYJKoZIhvcNAQEL\nBQAwIjEgMB4GA1UEAwwXRXZnZW5pdW0gcHJpdmF0ZSBWUE4gQ0EwHhcNMjYxMDA3\nMTkxMzQxWhcNMzYxMDA0MTkxMzQxWjAiMSAwHgYDVQQDDBdFdmdlbml1bSBwcml2\nYXRlIFZQTiBDQTCCAaIwDQYJKoZIhvcNAQEBBQADggGPADCCAYoCggGBAOZ+nviE\n2OrF7Pdtkk/XIaFVIvJlvC11VZf9rljCBIvBykbsrArGryQHGnuuXLNaaS8NtLxY\nNeSBDK6MdgYJAejsP4wITub3nMjSG2umIIVU6mE+GDozGPlNMNJ+bhkKaVhaPjFE\nyYLYrdPe5VA4w+5p0NZOD6CBHD3tEXWBNRIeVSWbtMITsOES1Pe/aAL7v3oNIVkV\n8nDw9j7+wG2y5dhbp7KUJHbrDB024r7cYrQ3axYF6gykjmztpKXsbkxQv27BvhSB\ne0EktJ/jCS6R9IImYgIQrCraWZmVScnGF/Aq4TNw1H4OzFCkR+7JUlYnSYUvMRi1\nLzKekUC+2/0WFmhnCoDtdjcoYbxpLpKDelGiS3RsNCvxnslMaPz5hCcF64Y7RijX\nj6DuCYpFYWlr13B20qAnRoUas+AjX7PXCkR4xOhH+kW8/HmFHiHkohWE0wllISBX\nVBo7KBOZd8SVewybd2rB4soXouTtjXs/jTge+HWxQDGPP1umfz8cFLR/uQIDAQAB\no2YwZDAdBgNVHQ4EFgQUoQfTif77xWt06haXh3ha890qkT8wHwYDVR0jBBgwFoAU\noQfTif77xWt06haXh3ha890qkT8wEgYDVR0TAQH/BAgwBgEB/wIBADAOBgNVHQ8B\nAf8EBAMCAQYwDQYJKoZIhvcNAQELBQADggGBAI7GKnmfJjuL1QvyRtlw+Hr6AY/Z\nOxdDvECefoFL7Q41VZa+L7DI87kMLYHygRHush66oUv878TWMtasnbt/8wYg6jrw\nAygpg/F3VD24yTrnJ7OCdyGib6LGuusuTP4rUGsccWcznQXYFkzRVz1VeYMZUN+P\ntAViNl4ERS1fh+cGzT4OqXQkJDkReqH/HCTE8kUQUUgXaSXphKjGa8pR2HVeFukX\n+0pp1iR+6di4aCKapkaTiVR3r62tRBUwbxoFYRyxNXynTK9EhnM25WEpn/qu0lsD\noXrFVmj0AQfAUHRN/2rPL//w6RPEpHgUcrt7zuSgoXJZh0DT30VEIK9NNbuKSFd9\nIiWvrxbVQS6mQgtEZN4Lc2Hm1pvY+WrI+H03u8042+cpLIsCnxPm9Wvi7dMXxqob\no2/aL2xDG5G/8WVR/W5EAfvKdxdrk3H602occov7+Jg1voxi00IbdMExoMxd5aeh\nfXRiJhTEFouIpmESCF4vVMlWFr3mqlQ3GKSPVA==\n-----END CERTIFICATE-----\n'


FULL_HOST = 'evn-full-host'
FULL_PEER = 'evn-full-peer'
FULL_NET = '172.29.247.0/30'
FULL_TABLE = '51828'
ADMIN_TABLE = '51829'
def full_state():
    return ROOT/'full-network.json'


def charon_binary():
    candidates = ('/usr/sbin/charon-systemd', '/usr/bin/charon-systemd',
                  '/usr/lib/ipsec/charon-systemd', '/usr/libexec/ipsec/charon-systemd',
                  '/usr/lib/strongswan/charon-systemd', '/usr/libexec/strongswan/charon-systemd')
    return next((p for p in candidates if Path(p).is_file()), None)


EVGT_VERSION = '0.3.0'
EVGT_ASSETS = {
 'x86_64': ('amd64','fdcc94d65ea6c3da768f66660021783daa45c3656cc946bafd5111a86bb285a6'),
 'aarch64': ('arm64','4333c1a74badab6387e8a5bbf2f1e2f4f409da2037e94b32e8466b700688c02d'),
 'riscv64': ('riscv64','fc0c14c0fb4bd0aec22d771bad2131f7a5df059d6f7fb537c465f1f2ae25a21f'),
}

_OFFICIAL_ARCH_REPOS = frozenset({
    'core','extra','multilib','community',
    'core-testing','extra-testing','multilib-testing','community-testing',
    'core-staging','extra-staging','multilib-staging','testing','staging','alarm',
})


def ensure_evgt_binary():
    asset=EVGT_ASSETS.get(platform.machine())
    if asset is None:raise RuntimeError('evgt_arch_unsupported')
    arch,digest=asset
    path=ROOT/('evgenium-tunnel-'+EVGT_VERSION)
    if path.is_symlink():raise RuntimeError('evgt_binary_symlink')
    if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==digest:
        path.chmod(0o700);return path
    ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
    url='https://github.com/velikiievgeniusultimate/Evgenium_Network_Linux/releases/download/evgenium-tunnel-v'+EVGT_VERSION+'/evgenium-tunnel-linux-'+arch
    parsed=urllib.parse.urlsplit(url)
    if parsed.scheme!='https' or (parsed.hostname or '').lower() not in {'github.com','objects.githubusercontent.com','release-assets.githubusercontent.com'}:
        raise RuntimeError('evgt_binary_untrusted_origin')
    blob=None
    last_error=None
    for attempt in range(1,5):
        if STOP:raise RuntimeError('cancelled')
        try:
            with urllib.request.urlopen(url,timeout=30) as response:
                blob=response.read(16*1024*1024+1)
            break
        except urllib.error.HTTPError as exc:
            last_error=exc
            if int(exc.code) not in {408,425,429,500,502,503,504} or attempt>=4:
                raise
        except urllib.error.URLError as exc:
            if isinstance(getattr(exc,'reason',None),ssl.SSLCertVerificationError) or attempt>=4:
                raise
            last_error=exc
        except (TimeoutError,socket.timeout,ConnectionResetError,BrokenPipeError,OSError) as exc:
            last_error=exc
            if attempt>=4:
                raise
        delay=min(4,attempt)
        for _ in range(delay*10):
            if STOP:raise RuntimeError('cancelled')
            time.sleep(.1)
    if blob is None:
        raise RuntimeError('evgt_binary_download_failed') from last_error
    if len(blob)>16*1024*1024 or hashlib.sha256(blob).hexdigest()!=digest:
        raise RuntimeError('evgt_binary_checksum_failed')
    tmp=path.with_name(path.name+'.new')
    fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_NOFOLLOW,0o700)
    try:
        with os.fdopen(fd,'wb') as output:output.write(blob);output.flush();os.fsync(output.fileno())
        os.chmod(tmp,0o700);os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)
    return path


@contextlib.contextmanager
def arch_pacman_args(packages):
    base=['pacman','-S','--needed','--noconfirm',*packages]
    if not shutil.which('pacman-conf') or not Path('/var/lib/pacman/sync').is_dir():
        yield base
        return
    resolved=subprocess.run(['pacman-conf'],text=True,capture_output=True,check=False)
    db_cp=subprocess.run(['pacman-conf','DBPath'],text=True,capture_output=True,check=False)
    db_path=db_cp.stdout.strip()
    if resolved.returncode!=0 or db_cp.returncode!=0 or not db_path.startswith('/') or not Path(db_path).is_dir():
        yield base
        return
    filtered_lines=[]
    keep_section=True
    skipped_any=False
    for line in resolved.stdout.splitlines():
        m=re.fullmatch(r'\[([^]]+)\]',line.strip())
        if m:
            repo=m.group(1)
            keep_section=True
            if repo!='options' and not (Path(db_path)/'sync'/(repo+'.db')).is_file():
                if repo in _OFFICIAL_ARCH_REPOS:
                    raise RuntimeError(f'Нет базы официального репозитория {repo}. Выполните sudo pacman -Syu.')
                keep_section=False
                skipped_any=True
        if keep_section:
            filtered_lines.append(line)
    if not skipped_any:
        yield base
        return
    with tempfile.TemporaryDirectory(prefix='evg-pacman-') as td:
        conf=Path(td)/'pacman.conf'
        conf.write_text('\n'.join(filtered_lines)+'\n')
        yield ['pacman','--config',str(conf),'-S','--needed','--noconfirm',*packages]


def ensure_dependencies():
    if charon_binary() and all(shutil.which(p) for p in ('swanctl','ip','nft','curl','openssl','conntrack')):
        ensure_evgt_binary()
        return
    stage('dependencies', 'Устанавливаю необходимые системные компоненты VPN.', 3, active=False)
    if shutil.which('pacman'):
        pkgs=['strongswan','iproute2','nftables','curl','openssl','ca-certificates','conntrack-tools']
        with arch_pacman_args(pkgs) as args:
            command(args, timeout=300)
    elif shutil.which('dnf'):
        args = ['dnf','install','-y','--setopt=install_weak_deps=False','strongswan','iproute','nftables','curl','openssl','ca-certificates','conntrack-tools']
        command(args, timeout=300)
    elif shutil.which('apt-get'):
        command(['apt-get','update'],timeout=300)
        args = ['apt-get','install','-y','--no-install-recommends','charon-systemd','strongswan-swanctl','libstrongswan-standard-plugins','libcharon-extra-plugins','iproute2','nftables','curl','openssl','ca-certificates','conntrack']
        command(args, timeout=300)
    else:
        raise RuntimeError('Автоматическая установка клиента поддерживает Arch, Fedora и Debian/Ubuntu.')
    if not charon_binary() or not all(shutil.which(p) for p in ('swanctl','conntrack')):
        raise RuntimeError('Пакет strongSwan не предоставил необходимые программы.')
    ensure_evgt_binary()


def clear_dns_mappings(previous_vpn=False):
    """Forget only this manager's obsolete DNS NAT, never flush all connections.

    Removing an nft NAT chain does not remove existing conntrack translations.
    A running resolver can reuse its UDP socket indefinitely after a VPN switch.
    """
    filters = (['--reply-port-src','18553'] if previous_vpn else
               ['--reply-port-src','53','--dst-nat','1.1.1.1'])
    for protocol in ('udp','tcp'):
        result = command(['conntrack','-D','-f','ipv4','-p',protocol,
                          '--dport','53',*filters], check=False,
                         env={**os.environ,'LC_ALL':'C'})
        empty = result.returncode == 1 and '0 flow entries have been deleted' in result.stderr
        if result.returncode != 0 and not empty:
            raise RuntimeError('dns_transition_cleanup_failed')


def full_guard_active():
    return command(['nft','list','table','inet',FULL_GUARD],check=False).returncode == 0


def full_firewall():
    if policy is not None:
        settings=policy.api.load_settings()
        return policy.firewall(policy.load(),policy.local_networks(physical_route()),int(settings["xray_uid"]))
    # Minimal guard used by isolated protocol tests.
    # Keep local stub DNS on loopback. DNAT of 127/8 onto a veth fails Linux's
    # loopback route checks; upstream resolver traffic still obeys the full guard.
    return f'''table inet {FULL_GUARD} {{
 chain dns {{ type nat hook output priority -101; policy accept;
  ip daddr 127.0.0.0/8 return
  ip daddr {{ 1.1.1.1, 9.9.9.9 }} return
  meta nfproto ipv4 meta l4proto {{ tcp, udp }} th dport 53 dnat ip to 1.1.1.1
 }}
 chain source {{ type nat hook postrouting priority srcnat; policy accept;
  meta nfproto ipv4 oifname "{FULL_HOST}" snat ip to 172.29.247.1
 }}
 chain output {{ type filter hook output priority -30; policy drop;
  oifname "lo" accept
  meta nfproto ipv4 oifname "{FULL_HOST}" accept
  ip daddr 255.255.255.255 udp sport 68 udp dport 67 accept
 }}
 chain forward {{ type filter hook forward priority -30; policy drop;
  iifname "{HOST}" ip saddr {CLIENT} ip daddr {{ {SERVER} }} udp dport {IKE_PORT} accept
  iifname "{HOST}" ip saddr {CLIENT} ip daddr 38.180.164.67 udp dport 443 accept
  iifname "{HOST}" ip saddr {CLIENT} ip daddr 38.180.164.67 tcp dport {{ 24571, 24578 }} accept
  iifname "{HOST}" ip saddr {CLIENT} ip daddr 195.209.211.163 tcp dport 24579 accept
  iifname "{HOST}" ip saddr {CLIENT} ip daddr {{ {SERVER} }} tcp dport 8443 accept
  oifname "{HOST}" ip daddr {CLIENT} ct state established,related accept
  meta nfproto ipv4 oifname "{FULL_HOST}" accept
  meta nfproto ipv4 iifname "{FULL_HOST}" ct state established,related accept
 }}
}}'''



def refresh_retained_guard():
    """Move only the VPN transport exception when an ingress endpoint changes."""
    if not full_guard_active():
        return
    rules = full_firewall()
    replacement = 'delete table inet '+FULL_GUARD+'\n'+rules
    command(['nft','-c','-f','-'],data=replacement)
    # Persist the closed guard before changing the active exception; a crash stays closed.
    write(ROOT/'full-guard.nft',rules)
    command(['nft','-f','-'],data=replacement)


def virtual_ip():
    data = json.loads(inside(['ip','-j','-4','addr']).stdout)
    ips = [a['local'] for link in data for a in link.get('addr_info', [])
           if ipaddress.ip_address(a['local']) in ipaddress.ip_network('10.77.0.0/24')]
    if len(ips) != 1:
        raise RuntimeError('virtual_ip_missing')
    return ips[0]


def full_namespace(address):
    vip = virtual_ip()
    if not Path('/sys/class/net/'+FULL_HOST).exists():
        command(['ip','link','add',FULL_HOST,'type','veth','peer','name',FULL_PEER])
        command(['ip','link','set',FULL_PEER,'netns',NS])
    command(['ip','addr','replace','172.29.247.1/30','dev',FULL_HOST])
    command(['ip','link','set',FULL_HOST,'mtu','1400','up'])
    command(['ip','link','set',FULL_HOST,'txqueuelen','4096'],check=False)
    command(['tc','qdisc','replace','dev',FULL_HOST,'root','fq'],check=False)
    inside(['ip','addr','replace','172.29.247.2/30','dev',FULL_PEER])
    inside(['ip','link','set',FULL_PEER,'mtu','1400','up'])
    inside(['ip','link','set',FULL_PEER,'txqueuelen','4096'],check=False)
    inside(['tc','qdisc','replace','dev',FULL_PEER,'root','fq'],check=False)
    inside(['sysctl','-qw','net.ipv4.conf.all.forwarding=1','net.ipv4.conf.all.rp_filter=0'])
    # StrongSwan's catch-all route must not capture replies to the host-facing interface.
    inside(['ip','rule','del','priority','90','to',FULL_NET,'lookup','main'],check=False)
    inside(['ip','rule','add','priority','90','to',FULL_NET,'lookup','main'])
    deletions = ''
    for family,table in [('inet','evn_full_forward'),('netdev','evn_full_wire')]:
        if inside(['nft','list','table',family,table],check=False).returncode == 0:
            deletions += f'delete table {family} {table}\n'
    rules = deletions + f'''table inet evn_full_forward {{
 chain forward {{ type filter hook forward priority -5; policy drop;
  iifname "{FULL_PEER}" oifname "{PEER}" ip saddr 172.29.247.1 accept
  iifname {{ "{PEER}", "lo" }} oifname "{FULL_PEER}" ip daddr 172.29.247.1 ipsec in reqid {REQID} ct state established,related accept
 }}
 chain nat {{ type nat hook postrouting priority srcnat; policy accept;
  ip saddr 172.29.247.1 oifname "{PEER}" snat ip to {vip}
 }}
}}
table netdev evn_full_wire {{
 chain egress {{ type filter hook egress device "{PEER}" priority 0; policy drop;
  ether type arp accept
  ip daddr {address} udp dport {ACTIVE['port']} accept
  ip daddr 38.180.164.67 tcp dport {{ 24571, 24578 }} accept
  ip daddr 195.209.211.163 tcp dport 24579 accept
  ip daddr {{ {', '.join(dict.fromkeys((SERVER, address)))} }} tcp dport 8443 accept
 }}
}}'''
    inside(['nft','-c','-f','-'],data=rules)
    inside(['nft','-f','-'],data=rules)
    # Replace the original lab forward drop; host ingress remains constrained by full_forward.
    inside(['nft','flush','chain','inet',NAMESPACE_GUARD,'forward'])
    inside(['nft','add','rule','inet',NAMESPACE_GUARD,'forward','iifname',FULL_PEER,'meta','nfproto','ipv4','accept'])
    inside(['nft','add','rule','inet',NAMESPACE_GUARD,'forward','oifname',FULL_PEER,'ipsec','in','reqid',str(REQID),'ct','state','established,related','accept'])


_EGRESS_PROBES = ('https://1.1.1.1/cdn-cgi/trace', 'https://api.ipify.org')
_egress_preferred = 0


def parse_exit(body, trace):
    values = [line[3:] for line in body.splitlines() if line.startswith('ip=')] if trace else [body.strip()]
    if len(values) != 1:
        return None
    try:
        return str(ipaddress.IPv4Address(values[0]))
    except ipaddress.AddressValueError:
        return None


def probe_egress(run, order, proxy_args=()):
    """Return the first verified IP, including a wrong exit, and its probe index."""
    def lookup(index):
        url = _EGRESS_PROBES[index]
        try:
            result = run(['curl','-4',*proxy_args,'--fail','--silent','--show-error',
                          '--connect-timeout','3','--max-time','5','--max-filesize','32768',url],timeout=7,check=False)
        except (OSError,subprocess.TimeoutExpired):
            return None, None
        if result.returncode != 0:
            return None, None
        observed = parse_exit(result.stdout, index == 0)
        return (observed, index) if observed is not None else (None, None)

    # Keep both requests inside the same guarded route. Join before namespace
    # cleanup and reject conflicting results, even if the expected IP won.
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        primary = pool.submit(lookup, order[0])
        concurrent.futures.wait([primary], timeout=.35)
        if primary.done() and primary.result()[0] is not None:
            return primary.result()
        second = pool.submit(lookup, order[1])
        verified = None
        for result in concurrent.futures.as_completed([primary, second]):
            address, index = result.result()
            if address is not None:
                if address != '38.180.164.67':
                    return address, index
                if verified is None:
                    verified = address, index
        if verified:
            return verified
    return None, None


def egress_health():
    global _egress_preferred
    observed, index = probe_egress(inside, (_egress_preferred, 1-_egress_preferred), ('--noproxy','*'))
    if observed != '38.180.164.67':
        return False
    _egress_preferred = index
    return True


def selected_host_egress():
    # Check the host classifier and VPN route with a numeric HTTPS endpoint first.
    # SOCKS resolves the fallback hostname itself, independently of resolv.conf.
    observed, _ = probe_egress(command, (0, 1),
                               ('--noproxy','','--socks5-hostname','127.0.0.1:18554'))
    return observed


def path_healthy(daemon, check_egress=True):
    # The private diagnostic HTTP collector is not part of the VPN data plane.
    # Its outage/restart must not discard a working route's three-loss budget.
    return (daemon.poll() is None and installed()
            and (TLS_PROCESS is None or TLS_PROCESS.poll() is None)
            and (not check_egress or egress_health()))


def retire_previous_connections(addresses):
    # The firewall already blocks old non-exempt flows. Do not kill all sockets
    # sharing a physical source address: that destroys SSH, LAN and app exclusions.
    # Only this manager's DNS translations need explicit retirement (handled above).
    return


def system_dns_health(resolv_conf=Path('/etc/resolv.conf')):
    # getaddrinfo/curl may use nss-resolve over a Unix socket and miss a broken
    # UDP stub used by other applications. Exercise resolv.conf independently.
    try:
        lines = resolv_conf.read_text().splitlines()
    except (OSError, UnicodeError):
        return False
    servers = [line.split()[1] for line in lines
               if line.split()[:1] == ['nameserver'] and len(line.split()) >= 2][:3]
    for server in servers:
        try:
            family = socket.AF_INET6 if ipaddress.ip_address(server).version == 6 else socket.AF_INET
            transaction = secrets.token_bytes(2)
            query = transaction+b'\x01\x00\x00\x01\x00\x00\x00\x00\x00\x00'
            query += b'\x03api\x05ipify\x03org\x00\x00\x01\x00\x01'
            with socket.socket(family, socket.SOCK_DGRAM) as resolver:
                resolver.settimeout(2)
                resolver.connect((server, 53))
                resolver.send(query)
                answer = resolver.recv(4096)
            if (len(answer) >= 12 and answer[:2] == transaction and
                    answer[2] & 0x80 and answer[3] & 15 == 0 and
                    int.from_bytes(answer[6:8], 'big') > 0):
                return True
        except (OSError, ValueError):
            continue
    return False


def start_namespace_dns():
    """A private DNS endpoint reachable only over the host/namespace veth."""
    global DNS_PROCESS
    if DNS_PROCESS is not None and DNS_PROCESS.poll() is None:return
    cfg = {'log':{'loglevel':'warning','access':'none'},
      'inbounds':[{'tag':'dns-in','listen':'172.29.247.2','port':53,'protocol':'dokodemo-door',
                   'settings':{'address':'1.1.1.1','port':53,'network':'tcp,udp'}}],
      'dns':{'servers':['1.1.1.1','tcp://9.9.9.9','https://1.0.0.1/dns-query'],
             'queryStrategy':'UseIPv4','tag':'dns-engine','enableParallelQuery':True},
      'outbounds':[{'tag':'wire','protocol':'freedom'},
                   {'tag':'dns','protocol':'dns','settings':{'rules':[{'qType':'1,28','action':'hijack'},{'action':'direct'}]}}],
      'routing':{'rules':[{'type':'field','inboundTag':['dns-in'],'outboundTag':'dns'},
                          {'type':'field','inboundTag':['dns-engine'],'outboundTag':'wire'}]}}
    path=ROOT/'namespace-dns.json';write(path,json.dumps(cfg))
    binary='/opt/vpn-manager/bin/xray'
    inside([binary,'run','-test','-config',path])
    DNS_PROCESS=subprocess.Popen(['ip','netns','exec',NS,binary,'run','-config',str(path)],
        stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    for _ in range(30):
        if DNS_PROCESS.poll() is not None:raise RuntimeError('private_dns_stopped')
        if '172.29.247.2:53' in inside(['ss','-lnu'],check=False).stdout:
            write(Path('/etc/netns')/NS/'resolv.conf','nameserver 172.29.247.2\noptions timeout:3 attempts:2\n')
            return
        time.sleep(.1)
    raise RuntimeError('private_dns_not_ready')


def use_resolver_file(path=Path('/etc/resolv.conf')):
    data=json.loads(full_state().read_text())
    target=ROOT/'resolv-vpn.conf'
    if 'resolver_original' not in data:
        data['resolver_original']={'link':os.readlink(path) if path.is_symlink() else None,
                                   'text':path.read_text() if path.exists() else '',
                                   'existed':path.exists() or path.is_symlink()}
    data['dns_fallback']=True
    write(full_state(),json.dumps(data))
    write(target,'nameserver 172.29.247.2\noptions timeout:3 attempts:2\n')
    target.chmod(0o644)
    # The parent must be traversable by applications. Secrets remain root-only.
    # Put only this public resolver file outside the credential directory.
    public=Path('/run/evgenium-resolv.conf')
    public.parent.mkdir(parents=True,exist_ok=True)
    write(public,target.read_text(),mode=0o644)
    temporary=path.with_name('.evgenium-resolv.new')
    temporary.unlink(missing_ok=True);temporary.symlink_to(public)
    os.replace(temporary,path)


def restore_resolver_file(data,path=Path('/etc/resolv.conf')):
    saved=data.get('resolver_original')
    if saved and path.is_symlink() and os.readlink(path)=='/run/evgenium-resolv.conf':
        temporary=path.with_name('.evgenium-resolv.restore')
        temporary.unlink(missing_ok=True)
        if saved['link'] is not None:temporary.symlink_to(saved['link'])
        else:temporary.write_text(saved['text']);temporary.chmod(0o644)
        if saved.get('existed',True):os.replace(temporary,path)
        else:path.unlink();temporary.unlink()
    elif not saved and 'dns_backup' in data:
        path.write_text(data['dns_backup'])


def recover_system_dns():
    for _ in range(2):
        if system_dns_health():return True
        if STOP:return False
        time.sleep(.3)
    if not full_state().exists():return False
    if policy is not None and policy.inclusive(policy.load()):return False
    # Switch only the resolver file we own; never stop another VPN or resolver.
    stage('repairing','Переключаю неисправный системный DNS на защищённый резерв.',90,active=False,error_code='system_dns_failed')
    use_resolver_file()
    return system_dns_health()


def check_system_dns():
    if policy is not None and policy.inclusive(policy.load()):
        if not system_dns_health():
            return 'Системный DNS недоступен. Приложения могут не открывать сайты по имени.'
    elif not recover_system_dns():
        raise RuntimeError('system_dns_failed')
    return ''


def connected_message(label, dns_warning):
    message = 'Подключено: '+label+'.'
    return message+' '+dns_warning if dns_warning else message


TUNNEL_SERVICE = '''[Unit]
Description=Evgenium full-device Estonia VPN
After=network.target
StartLimitIntervalSec=180
StartLimitBurst=3
[Service]
Type=simple
ExecStart=/usr/local/sbin/vpnctl {prefix}-tunnel
ExecStopPost=/usr/local/sbin/vpnctl {prefix}-tunnel-cleanup
TimeoutStopSec=20
KillMode=mixed
UMask=0077
MemoryMax=512M
Restart=on-failure
RestartSec=3
'''

RECOVERY_SERVICE = '''[Unit]
Description=Recover interrupted Evgenium VPN tunnel resources
DefaultDependencies=no
After=local-fs.target
Before=network-pre.target vpn-xray.service
[Service]
Type=oneshot
ExecStart=/usr/local/sbin/vpnctl {prefix}-tunnel-cleanup
[Install]
WantedBy=multi-user.target
'''

GUARD_SERVICE = '''[Unit]
Description=Evgenium full-device kill switch
DefaultDependencies=no
After=local-fs.target
Before=network-pre.target
[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart={nft} -f {root}/full-guard.nft
[Install]
WantedBy=multi-user.target
'''


UNIT_TEMPLATES = {'unit': TUNNEL_SERVICE, 'recovery': RECOVERY_SERVICE, 'guard': GUARD_SERVICE}


BOOT_TARGET = '[Install]\nWantedBy=multi-user.target\n'


def unit_text(layout, role, nft='/usr/bin/nft', *, panic=False):
    template = UNIT_TEMPLATES[role]
    if layout == LEGACY and role == 'recovery':
        template = template.replace('interrupted Evgenium VPN tunnel', 'only interrupted Evgenium tunnel test')
    if panic and role == 'unit':
        template = (template.replace('StartLimitIntervalSec=180', 'StartLimitIntervalSec=0')
                    .replace('Restart=on-failure', 'Restart=always')
                    .replace('RestartSec=3', 'RestartSec=5') + BOOT_TARGET)
    return template.format(prefix=layout.command_prefix, root=layout.root, nft=nft)


def known_unit(layout, role, data):
    if role == 'unit':
        current = unit_text(layout, role)
        current_panic = unit_text(layout, role, panic=True)
        legacy = current.replace('MemoryMax=512M', 'MemoryMax=256M')
        legacy_panic = current_panic.replace('MemoryMax=512M', 'MemoryMax=256M')
        return data in (
            current.encode(),
            current_panic.encode(),
            (current + BOOT_TARGET).encode(),
            legacy.encode(),
            legacy_panic.encode(),
            (legacy + BOOT_TARGET).encode(),  # 0.6.1 / 0.5.8
        )
    binaries = ('/usr/bin/nft', '/usr/sbin/nft', '/sbin/nft', shutil.which('nft'))
    return any(data == unit_text(layout, role, nft).encode() for nft in binaries if nft)


def has_layout(layout):
    paths = (layout.root, layout.state, layout.runtime, *(UNIT_DIR / getattr(layout, role) for role in UNIT_TEMPLATES))
    return any(os.path.lexists(path) for path in paths)


def transition_layouts():
    try:
        direction = LAYOUT_TRANSACTION.read_text().strip()
    except FileNotFoundError:
        return None
    if direction == 'upgrade':
        return LEGACY, CURRENT
    if direction == 'rollback':
        return CURRENT, LEGACY
    raise RuntimeError('Некорректная запись о переносе файлов VPN.')


def select_installed_layout():
    # Also works between the old updater swapping "current" and starting our finalizer.
    pending = transition_layouts()
    if pending:
        source, target = pending
        use_layout(target if target.root.is_dir() and not source.root.exists() else source)
    else:
        if not LEGACY.root.exists() and CURRENT.root.is_dir():
            use_layout(CURRENT)
        else:
            use_layout(LEGACY if has_layout(LEGACY) else CURRENT)


def unit_links(name):
    for kind in ('wants', 'requires', 'upholds'):
        yield from UNIT_DIR.glob('*.' + kind + '/' + name)


def layout_in_use(layout, *, check_destination=False):
    """Keep live workers and retained fail-closed configurations with their original names."""
    if ((layout.root / 'network.json').exists() or (layout.root / 'full-network.json').exists()
            or (Path('/run/netns') / layout.namespace).exists()
            or (Path('/etc/netns') / layout.namespace).exists()
            or (Path('/sys/class/net') / layout.host).exists()
            or any(unit_links(layout.guard)) or any(unit_links(layout.unit))):
        return True
    if not has_layout(layout) and not check_destination:
        return False
    for name in (layout.unit, layout.guard, layout.recovery):
        result = command(['systemctl', 'show', '-p', 'ActiveState', '--value', name], check=False)
        state = result.stdout.strip()
        if not state:
            raise RuntimeError('Не удалось определить состояние служб VPN для обновления. Повторите vpn update.')
        if state not in ('inactive', 'failed'):
            return True
    if not shutil.which('nft'):
        return (UNIT_DIR / layout.guard).exists()
    result = command(['nft', '-j', 'list', 'tables'], check=False)
    if result.returncode:
        raise RuntimeError('Не удалось проверить сохранённые правила VPN. Повторите vpn update.')
    try:
        tables = [record['table'] for record in json.loads(result.stdout or '{"nftables":[]}')['nftables'] if 'table' in record]
    except (ValueError, KeyError, TypeError) as error:
        raise RuntimeError('Не удалось прочитать список таблиц VPN для обновления.') from error
    return any(t.get('family') == 'inet' and t.get('name') in (layout.guard_table, layout.host_table) for t in tables)


def managed_unit(path, layout, role):
    info = path.lstat()
    return (stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid() and info.st_nlink == 1
            and info.st_size < 4096 and known_unit(layout, role, path.read_bytes()))


def can_move_files(source, target, resuming):
    for old, new in ((source.root, target.root), (source.runtime, target.runtime), (source.state, target.state)):
        if old.is_symlink() or new.is_symlink() or (old.exists() and new.exists()):
            return False
        if new.exists() and not resuming:
            return False
        for path in (old, new):
            if not path.exists():
                continue
            info = path.lstat()
            if info.st_uid != os.geteuid():
                return False
            if old == source.state:
                if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                    return False
            elif not stat.S_ISDIR(info.st_mode):
                return False
    for role in UNIT_TEMPLATES:
        old = UNIT_DIR / getattr(source, role)
        new = UNIT_DIR / getattr(target, role)
        if any(os.path.lexists(unit.with_name(unit.name + '.d')) for unit in (old, new)):
            return False
        if os.path.lexists(old) and not managed_unit(old, source, role):
            return False
        if os.path.lexists(new) and not (resuming and managed_unit(new, target, role)):
            return False
        for link in unit_links(old.name):
            replacement = link.with_name(new.name)
            if not link.is_symlink() or link.resolve() != old:
                return False
            if os.path.lexists(replacement) and not (resuming and replacement.is_symlink() and replacement.resolve() == new):
                return False
        if not resuming and any(unit_links(new.name)):
            return False
    return True


def update_generated_paths(root, source, target):
    # These three private files are generated by this client. Identity and credential files move unchanged.
    replacements = {
        'strongswan.conf': [(str(source.runtime) + '/', str(target.runtime) + '/')],
        'connection.conf': [(str(source.root) + '/', str(target.root) + '/'),
                            ('\n ' + source.ike + ' {', '\n ' + target.ike + ' {'),
                            ('\n   ' + source.ike + '-net {', '\n   ' + target.ike + '-net {')],
        'full-guard.nft': [('table inet ' + source.guard_table + ' {', 'table inet ' + target.guard_table + ' {'),
                           ('"' + source.host + '"', '"' + target.host + '"')],
    }
    for name, changes in replacements.items():
        path = root / name
        if path.is_symlink() or not path.is_file():
            continue
        before = path.read_text()
        after = before
        for old, new in changes:
            after = after.replace(old, new)
        if after != before:
            write(path, after)


def move_idle_layout(source, target):
    """Called under the CLI operation lock. Each disk step can resume after interruption."""
    pending = transition_layouts()
    if pending and pending != (source, target):
        raise RuntimeError('Уже выполняется другой перенос файлов VPN.')
    if not pending and not has_layout(source):
        use_layout(target)
        return True
    if layout_in_use(source) or layout_in_use(target, check_destination=True):
        return False
    if not can_move_files(source, target, bool(pending)):
        if pending:
            raise RuntimeError('Перенос приостановлен из-за конфликта файлов VPN.')
        return False
    if not pending:
        write(LAYOUT_TRANSACTION, 'upgrade' if target == CURRENT else 'rollback')

    for role in UNIT_TEMPLATES:
        old = UNIT_DIR / getattr(source, role)
        new = UNIT_DIR / getattr(target, role)
        if not old.exists():
            continue
        if not new.exists():
            nft = shutil.which('nft') or '/usr/sbin/nft'
            current_panic = unit_text(source, role, panic=True)
            legacy_panic = current_panic.replace('MemoryMax=512M', 'MemoryMax=256M')
            panic = role == 'unit' and old.read_bytes() in (current_panic.encode(), legacy_panic.encode())
            write(new, unit_text(target, role, nft, panic=panic), mode=0o644)
        for link in unit_links(old.name):
            replacement = link.with_name(new.name)
            if not replacement.is_symlink():
                replacement.symlink_to(os.path.relpath(new, link.parent))
            link.unlink()
        old.unlink()
    for old, new in ((source.state, target.state), (source.runtime, target.runtime), (source.root, target.root)):
        if old.exists():
            old.rename(new)
    update_generated_paths(target.root, source, target)
    command(['systemctl', 'daemon-reload'])
    LAYOUT_TRANSACTION.unlink()
    use_layout(target)
    return True


def finish_name_transition():
    pending = transition_layouts()
    if pending:
        if not move_idle_layout(*pending):
            raise RuntimeError('Перенос имён VPN ещё не завершён.')
    elif LAYOUT == LEGACY:
        move_idle_layout(LEGACY, CURRENT)


def migrate_unit_modes():
    """Make earlier generated service descriptions readable, including on idle clients."""
    for role in UNIT_TEMPLATES:
        name = getattr(LAYOUT, role)
        try:
            fd = os.open(UNIT_DIR / name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        except OSError as error:
            if error.errno in (errno.ENOENT, errno.ELOOP):
                continue
            raise
        try:
            info = os.fstat(fd)
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                    or info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o600):
                continue
            # A local replacement may contain credentials. Only migrate our own templates.
            if info.st_size < 4096 and known_unit(LAYOUT, role, os.read(fd, 4096)):
                os.fchmod(fd, 0o644)
        finally:
            os.close(fd)


def persist_guard(rules):
    # Guard persistence precedes switching. Cleanup after a crash never opens the Internet.
    nft = shutil.which('nft')
    if not nft:
        raise FileNotFoundError('nft')
    write(ROOT/'full-guard.nft',rules)
    write(UNIT_DIR / GUARD_UNIT, unit_text(LAYOUT, 'guard', nft), mode=0o644)
    command(['systemctl','daemon-reload'])
    command(['systemctl','enable',GUARD_UNIT])


def configure_system_dns():
    if not full_state().exists():return
    data=json.loads(full_state().read_text())
    if policy is not None and policy.inclusive(policy.load()):
        restore_resolver_file(data)
        if data.get('dns_mode')=='resolved_link':
            command(['resolvectl','revert',FULL_HOST],check=False)
        data['dns_mode']='direct'
        write(full_state(),json.dumps(data))
        return
    if shutil.which('resolvectl') and command(['systemctl','is-active','--quiet','systemd-resolved'],check=False).returncode == 0:
        data['dns_mode']='resolved_link'
        write(full_state(),json.dumps(data))
        command(['resolvectl','dns',FULL_HOST,'172.29.247.2'])
        command(['resolvectl','domain',FULL_HOST,'~.'])
        command(['resolvectl','default-route',FULL_HOST,'yes'])
        command(['resolvectl','flush-caches'],check=False)
    else:
        use_resolver_file()


def activate_full(address):
    old_addresses = [a['local'] for link in json.loads(command(['ip','-j','-4','addr','show','scope','global']).stdout)
                     if link.get('ifname') not in (HOST,FULL_HOST)
                     for a in link.get('addr_info',[]) if a.get('scope') == 'global']
    if not full_state().exists():
        if Path('/sys/class/net/'+FULL_HOST).exists():
            raise RuntimeError('full_interface_collision')
        if command(['ip','route','show','table',FULL_TABLE],check=False).stdout.strip():
            raise RuntimeError('full_table_collision')
        if command(['ip','route','show','table',ADMIN_TABLE],check=False).stdout.strip():
            raise RuntimeError('admin_table_collision')
        if any(r.get('priority') in (79,80) for r in json.loads(command(['ip','-j','-4','rule']).stdout)):
            raise RuntimeError('full_rule_collision')
        write(full_state(),json.dumps({'active':False}))
    full_namespace(address)
    start_namespace_dns()
    # Validate the egress filter before interrupting the previous VPN.
    if not egress_health():
        raise RuntimeError('estonia_egress_failed')
    rules = full_firewall()
    # Repair may inherit a guard from an older version. Replace our table in
    # one nft transaction, so fixes apply without opening an unguarded window.
    replacement = ('delete table inet '+FULL_GUARD+'\n' if full_guard_active() else '')+rules
    command(['nft','-c','-f','-'],data=replacement)
    command(['nft','-f','-'],data=replacement)
    persist_guard(rules)
    # This command stops only this manager's previous Xray mode and removes its guard.
    command(['/usr/local/sbin/vpnctl',LAYOUT.command_prefix+'-pause-main'],timeout=40)
    command(['ip','route','replace','unreachable','default','metric','32760','table',FULL_TABLE])
    # Inclusion mode never installs an interim full-device VPN route, even
    # during reconnect. The classifier retains its TUN default or fails closed.
    if policy is None or not policy.inclusive(policy.load()):
        command(['ip','route','replace','default','via','172.29.247.2','dev',FULL_HOST,'metric','10','table',FULL_TABLE])
    command(['ip','rule','del','priority','80','lookup',FULL_TABLE],check=False)
    for rule in (['priority','79','to',CLIENT+'/32','lookup','main'],
                 ['priority','79','iif',FULL_HOST,'lookup','main']):
        command(['ip','rule','del',*rule],check=False)
        command(['ip','rule','add',*rule])
    command(['ip','rule','add','priority','80','lookup',FULL_TABLE])
    configure_system_dns()
    clear_dns_mappings(previous_vpn=True)
    retire_previous_connections(old_addresses)
    if policy is not None:
        policy.apply()
    dns_warning = check_system_dns()
    # Test the actual host path as well as namespace probes before announcing connected.
    if policy is not None and policy.inclusive(policy.load()):
        observed = selected_host_egress()
    else:
        check = command(['curl','-4','--noproxy','' if policy is not None else '*','--fail','--silent','--max-time','10',*(['--socks5-hostname','127.0.0.1:18554'] if policy is not None else []),'https://api.ipify.org'],timeout=12)
        observed = check.stdout.strip()
    if observed != '38.180.164.67':
        raise RuntimeError('host_egress_failed')
    data=json.loads(full_state().read_text())
    data['active']=True
    write(full_state(),json.dumps(data))
    return dns_warning


def cleanup_full(release=False):
    global DNS_PROCESS
    if DNS_PROCESS is not None and DNS_PROCESS.poll() is None:
        DNS_PROCESS.terminate()
        try:DNS_PROCESS.wait(timeout=3)
        except subprocess.TimeoutExpired:DNS_PROCESS.kill();DNS_PROCESS.wait()
    DNS_PROCESS=None
    keep_direct = not release and policy is not None and policy.inclusive(policy.load())
    if policy is not None and not keep_direct:
        policy.stop(release=release)
    if not full_state().exists():
        return
    data=json.loads(full_state().read_text())
    if not keep_direct:command(['ip','route','del','default','metric','10','table',FULL_TABLE],check=False)
    command(['ip','link','del',FULL_HOST],check=False)
    # On failure: retain routing, DNS and the persistent guard until explicit disconnect.
    if not release:
        return
    restore_resolver_file(data)
    command(['ip','rule','del','priority','80','lookup',FULL_TABLE],check=False)
    command(['ip','rule','del','priority','79','to',CLIENT+'/32','lookup','main'],check=False)
    command(['ip','rule','del','priority','79','iif',FULL_HOST,'lookup','main'],check=False)
    command(['ip','route','flush','table',FULL_TABLE],check=False)
    for server in ('192.168.0.163', '38.180.164.67'):
        command(['ip','rule','del','priority','79','to',server,'ipproto','tcp','dport','22','lookup',ADMIN_TABLE],check=False)
    command(['systemctl','disable','--now',GUARD_UNIT],check=False)
    command(['nft','delete','table','inet',FULL_GUARD],check=False)
    clear_dns_mappings()
    clear_dns_mappings(previous_vpn=True)
    command(['ip','route','flush','table',ADMIN_TABLE],check=False)
    full_state().unlink()
    command(['resolvectl','flush-caches'],check=False) if shutil.which('resolvectl') else None


def command(args, check=True, timeout=20, data=None, env=None):
    cp = subprocess.run([str(x) for x in args], input=data, text=True, capture_output=True,
                        timeout=timeout, env=env, check=False)
    if check and cp.returncode:
        # Arguments may contain a CSR path; do not propagate process output to GUI/logs.
        raise RuntimeError('command_failed')
    return cp


def inside(args, **kwargs):
    return command(['ip', 'netns', 'exec', NS, *args], **kwargs)


def write(path, value, *, mode=0o600):
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.' + path.name + '.', dir=path.parent)
    try:
        with os.fdopen(fd, 'w') as stream:
            stream.write(value)
            stream.flush()
            os.fchmod(fd, mode)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def saved():
    try:
        return json.loads(STATE.read_text())
    except (OSError, ValueError):
        return {}


def stage(phase, message, progress, **fields):
    data = {**saved(), 'phase': phase, 'message': message, 'progress': progress,
            'updated': int(time.time()), 'heartbeat': time.monotonic(), **fields}
    write(STATE, json.dumps(data, ensure_ascii=False))
    if support_api is not None:
        try:support_api.record(ROOT,write,data)
        except (OSError,ValueError,TypeError):pass


def selected_route():
    try:value=json.loads((ROOT/'selection.json').read_text()).get('route','auto')
    except (OSError,ValueError,AttributeError):value='auto'
    return value if value in {'auto',*(c['id'] for c in CANDIDATES)} else 'auto'


def select_route(value):
    if value not in {'auto',*(c['id'] for c in CANDIDATES)}:raise ValueError('Неизвестный маршрут.')
    write(ROOT/'selection.json',json.dumps({'route':value}))


def route_choices():
    ranking=rank_api.Ranking(ROOT/'ranking.json',[c['id'] for c in CANDIDATES]) if rank_api else None
    order=ranking.candidates() if ranking and ranking.load() else []
    return {'selected':selected_route(),'choices':[{'id':c['id'],'label':c['label']} for c in CANDIDATES],
            'order':order,'entries':ranking.data['entries'] if order else {}}


def status():
    data = saved()
    running = command(['systemctl', 'is-active', '--quiet', UNIT], check=False, timeout=2).returncode == 0
    if data.get('phase') == 'connected' and (not running or time.monotonic()-data.get('heartbeat', 0) > 90):
        data.update(phase='interrupted', message='Соединение остановилось. Проверьте состояние защиты и нажмите «Починить».', active=False)
    public = {key: data[key] for key in ('phase', 'message', 'progress', 'active', 'updated', 'metrics',
                                        'scope', 'since', 'retry', 'error_code', 'path') if key in data}
    token_info = token_status()
    return {'phase': 'off', 'message': ('Токен сохранён. Нажмите «Подключить».' if token_info['has_token'] else 'Введите и подтвердите токен клиента.'),
            'progress': 0, 'active': False, **public, 'running': running, 'panic':panic_enabled(),
            **token_info, **device_status(), 'billing': billing_status(), 'routes':route_choices(), 'isolated': False, 'full_device': policy is None or not policy.inclusive(policy.load()), 'guard': full_guard_active(), 'protocol': 'IKEv2 → Эстония'}


@contextlib.contextmanager
def namespace():
    before = os.open('/proc/self/ns/net', os.O_RDONLY)
    target = os.open('/run/netns/'+NS, os.O_RDONLY)
    try:
        os.setns(target, os.CLONE_NEWNET)
        yield
    finally:
        os.setns(before, os.CLONE_NEWNET)
        os.close(target)
        os.close(before)


def physical_route():
    routes = json.loads(command(['ip', '-j', '-4', 'route', 'show', 'table', 'main', 'default']).stdout)
    candidates = [r for r in routes if r.get('dev') and
                  not r['dev'].startswith(('tun', 'xray', 'wg', 'evn-'))]
    if not candidates:
        raise RuntimeError('no_physical_route')
    route = min(candidates, key=lambda r: (0 if r.get('gateway') else 1, r.get('metric', 0)))
    if not re.fullmatch(r'[A-Za-z0-9_.:-]{1,15}', route['dev']):
        raise RuntimeError('invalid_interface')
    if route.get('gateway'):
        ipaddress.IPv4Address(route['gateway'])
    return route


def host_rules(iface, previous_forward=True):
    # Scope every new forwarding/NAT rule to our one interface and the configured ingress address.
    preserve_disabled = '' if previous_forward else '''  iifname "waydroid0" meta nfproto ipv4 accept
  oifname "waydroid0" meta nfproto ipv4 ct state established,related accept
  meta nfproto ipv4 drop'''
    return f'''table inet {NFT} {{
 chain forward {{
  type filter hook forward priority -20; policy accept;
  iifname "{HOST}" ip daddr {{ {SERVER} }} udp dport {IKE_PORT} accept
  iifname "{HOST}" ip saddr {CLIENT} ip daddr 38.180.164.67 udp dport 443 accept
  iifname "{HOST}" ip saddr {CLIENT} ip daddr 38.180.164.67 tcp dport {{ 24571, 24578 }} accept
  iifname "{HOST}" ip saddr {CLIENT} ip daddr 195.209.211.163 tcp dport 24579 accept
  iifname "{HOST}" ip daddr {{ {SERVER} }} tcp dport 8443 accept
  iifname "{HOST}" drop
  oifname "{HOST}" ip saddr {{ {SERVER}, 38.180.164.67 }} ct state established,related accept
  oifname "{HOST}" drop
{preserve_disabled}
 }}
 chain nat {{
  type nat hook postrouting priority srcnat; policy accept;
  ip saddr {CLIENT} oifname "{iface}" masquerade
 }}
}}'''


def setup_network():
    route = physical_route()
    # Refuse name/address collisions rather than repurposing another application's resources.
    if Path('/run/netns/'+NS).exists() or Path('/sys/class/net/'+HOST).exists() or (Path('/etc/netns')/NS).exists():
        raise RuntimeError('test_namespace_exists')
    if command(['ip', '-4', 'route', 'show', 'table', str(TABLE)], check=False).stdout.strip():
        raise RuntimeError('test_table_in_use')
    if any(NETWORK in line for line in command(['ip', '-4', 'route', 'show', 'table', 'all']).stdout.splitlines()):
        raise RuntimeError('test_network_in_use')
    old_forward = Path('/proc/sys/net/ipv4/ip_forward').read_text().strip()
    # Record ownership before creating anything: cleanup is valid after every partial step.
    uplink = Path('/proc/sys/net/ipv4/conf')/route['dev']/'forwarding'
    write(ROOT/'network.json', json.dumps({'forward': old_forward, 'interface': route['dev'], 'uplink_forward': uplink.read_text().strip()}))
    command(['ip', 'netns', 'add', NS])
    write(Path('/etc/netns')/NS/'resolv.conf', 'nameserver 1.1.1.1\nnameserver 9.9.9.9\noptions timeout:2 attempts:2\n')
    # nss-resolve talks to the host daemon over a Unix socket even inside netns.
    nss=Path('/etc/nsswitch.conf').read_text()
    nss=re.sub(r'^hosts:.*$', 'hosts: files dns', nss, flags=re.M)
    write(Path('/etc/netns')/NS/'nsswitch.conf', nss)
    command(['ip', 'link', 'add', HOST, 'type', 'veth', 'peer', 'name', PEER])
    command(['ip', 'link', 'set', PEER, 'netns', NS])
    command(['ip', 'addr', 'add', GATEWAY+'/30', 'dev', HOST])
    command(['ip', 'link', 'set', HOST, 'up'])
    inside(['ip', 'addr', 'add', CLIENT+'/30', 'dev', PEER])
    inside(['ip', 'link', 'set', PEER, 'up'])
    inside(['ip', 'link', 'set', 'lo', 'up'])
    inside(['ip', 'route', 'add', 'default', 'via', GATEWAY])
    # A reconnect creates a NEW TCP socket after IKE installs its default route.
    # Keep the relay socket on the namespace uplink with the physical veth source;
    # otherwise source selection gives it the VPN VIP and tunnels it into itself.
    if ACTIVE.get('transport_address'):
        inside(['ip','rule','add','priority','89','to',ACTIVE['transport_address']+'/32',
                'ipproto','tcp','dport',str(ACTIVE['transport_port']),'lookup','main'])
    via_args = ['via', route['gateway']] if route.get('gateway') else []
    command(['ip', 'route', 'add', 'table', str(TABLE), 'default', *via_args, 'dev', route['dev']])
    for address in ENDPOINTS:
        command(['ip', 'rule', 'add', 'priority', str(PRIORITY), 'from', CLIENT+'/32',
                 'to', address+'/32', 'lookup', str(TABLE)])
    rules = host_rules(route['dev'], previous_forward=old_forward == '1')
    command(['nft', '-c', '-f', '-'], data=rules)
    command(['nft', '-f', '-'], data=rules)
    # Per-interface forwarding avoids ip_forward's global defaults reset.
    (Path('/proc/sys/net/ipv4/conf')/HOST/'forwarding').write_text('1\n')
    uplink.write_text('1\n')
    avail = Path('/proc/sys/net/ipv4/tcp_available_congestion_control')
    if avail.is_file() and 'bbr' in avail.read_text().split():
        inside(['sysctl','-qw','net.ipv4.tcp_congestion_control=bbr'],check=False)
    command(['ip','link','set',HOST,'txqueuelen','4096'],check=False)
    inside(['ip','link','set',PEER,'txqueuelen','4096'],check=False)
    inside(['tc','qdisc','replace','dev',PEER,'root','fq'],check=False)


def cleanup():
    cleanup_full()
    # An unowned namespace/table must never be deleted by a generic cleanup call.
    if not (ROOT/'network.json').exists():
        return
    data = json.loads((ROOT/'network.json').read_text())
    command(['nft', 'delete', 'table', 'inet', NFT], check=False)
    for address in (*ENDPOINTS, *LEGACY_ENDPOINTS):
        command(['ip', 'rule', 'del', 'priority', str(PRIORITY), 'from', CLIENT+'/32',
                 'to', address+'/32', 'lookup', str(TABLE)], check=False)
    for address in data.get('measurement_ips', []):
        if ipaddress.ip_address(address).is_global:
            command(['ip', 'rule', 'del', 'priority', '111', 'from', CLIENT+'/32', 'to', address+'/32', 'lookup', str(TABLE)], check=False)
    command(['ip', 'route', 'flush', 'table', str(TABLE)], check=False)
    command(['ip', 'netns', 'del', NS], check=False)
    command(['ip', 'link', 'del', HOST], check=False)
    if 'uplink_forward' in data:
        path = Path('/proc/sys/net/ipv4/conf')/data['interface']/'forwarding'
        if path.exists():
            path.write_text(data['uplink_forward']+'\n')
    elif data.get('forward') == '0' and Path('/proc/sys/net/ipv4/ip_forward').read_text().strip() == '1':
        Path('/proc/sys/net/ipv4/ip_forward').write_text('0\n')
    (Path('/etc/netns')/NS/'resolv.conf').unlink(missing_ok=True)
    (Path('/etc/netns')/NS/'nsswitch.conf').unlink(missing_ok=True)
    with contextlib.suppress(OSError):
        (Path('/etc/netns')/NS).rmdir()
    (ROOT/'network.json').unlink(missing_ok=True)




def tls_request(address, path, body=None, client=False, timeout=8, identity=SERVER):
    context = ssl.create_default_context(cadata=PINNED_CA)
    if client:
        context.load_cert_chain(str(ROOT/'client.pem'), str(ROOT/'client-key.pem'))
    sock = socket.create_connection((address, 8443), timeout=timeout)
    try:
        tls = context.wrap_socket(sock, server_hostname=identity)
    except BaseException:
        sock.close()
        raise
    connection = http.client.HTTPConnection(address, 8443, timeout=timeout)
    connection.sock = tls
    encoded = json.dumps(body, separators=(',', ':')).encode() if body is not None else None
    try:
        connection.request('POST' if body is not None else 'GET', path, body=encoded,
                           headers={'Content-Type': 'application/json', 'Connection': 'close'})
        response = connection.getresponse()
        raw = response.read(20001)
        if 500 <= response.status < 600:
            raise http.client.HTTPException(f'http_{response.status}')
        if response.status != 200 or len(raw) > 20000:
            raise RuntimeError('request_rejected')
        return json.loads(raw)
    finally:
        connection.close()


PORTAL_HOST = 'connect.velikiievgenius.com'


def _portal_billing_request(payload, timeout=5):
    context = ssl.create_default_context()
    session_conn = http.client.HTTPSConnection(PORTAL_HOST, 443, timeout=timeout, context=context)
    try:
        session_conn.request('GET', '/api/session', headers={'Accept': 'application/json', 'Connection': 'close'})
        session_resp = session_conn.getresponse()
        session_raw = session_resp.read(20001)
        if session_resp.status != 200 or len(session_raw) > 20000:
            raise http.client.HTTPException(f'http_{session_resp.status}')
        sid = ''
        for header in session_resp.headers.get_all('Set-Cookie') or ():
            pair = header.split(';', 1)[0].strip()
            name, sep, value = pair.partition('=')
            if sep and name.strip() == '__Host-evg_connect':
                sid = value.strip().strip('"')
                break
        session_data = json.loads(session_raw)
        csrf = session_data.get('csrf') if isinstance(session_data, dict) else None
        if not sid or not isinstance(csrf, str) or not csrf:
            raise ValueError('invalid_portal_session')
    finally:
        session_conn.close()

    body = json.dumps(payload, separators=(',', ':')).encode()
    billing_conn = http.client.HTTPSConnection(PORTAL_HOST, 443, timeout=timeout, context=context)
    try:
        billing_conn.request(
            'POST',
            '/api/billing',
            body=body,
            headers={
                'Content-Type': 'application/json',
                'Cookie': f'__Host-evg_connect={sid}',
                'X-CSRF-Token': csrf,
                'Connection': 'close',
            },
        )
        billing_resp = billing_conn.getresponse()
        billing_raw = billing_resp.read(20001)
        if billing_resp.status in (401, 403):
            raise RuntimeError('request_rejected')
        if billing_resp.status != 200 or len(billing_raw) > 20000:
            raise http.client.HTTPException(f'http_{billing_resp.status}')
        data = json.loads(billing_raw)
        if not isinstance(data, dict):
            raise ValueError('invalid_portal_response')
        return data
    finally:
        billing_conn.close()


def enroll():
    token = (ROOT/'token').read_text().strip()
    if not re.fullmatch(TOKEN_PATTERN, token):
        raise RuntimeError('invalid_token')
    try:
        cached = json.loads((ROOT/'profile.json').read_text())
        if (cached.get('ca') == PINNED_CA and cached.get('server') == SERVER and
            re.fullmatch(r'device-[a-f0-9]{24}', cached.get('identity', '')) and
            cached.get('endpoint') in ENDPOINTS and cached.get('physical_network') and
            command(['openssl', 'x509', '-in', ROOT/'client.pem', '-checkend', str(7*86400), '-noout'], check=False).returncode == 0):
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            context.load_cert_chain(str(ROOT/'client.pem'), str(ROOT/'client-key.pem'))
            route = physical_route()
            current = hashlib.sha256(json.dumps({key: route.get(key) for key in ('dev', 'gateway', 'prefsrc')}, sort_keys=True).encode()).hexdigest()
            address = cached['endpoint'] if cached.get('physical_network') == current else SERVER
            return cached['identity'], address
    except (OSError, ValueError, ssl.SSLError):
        pass
    stage('token', 'Получаю сертификат для этого устройства.', 25)
    if not (ROOT/'client-key.pem').exists():
        command(['openssl', 'genpkey', '-algorithm', 'RSA', '-pkeyopt', 'rsa_keygen_bits:3072',
                 '-out', ROOT/'client-key.pem'], timeout=30)
        (ROOT/'client-key.pem').chmod(0o600)
    if not (ROOT/'device').exists():
        write(ROOT/'device', secrets.token_hex(16))
    command(['openssl', 'req', '-new', '-key', ROOT/'client-key.pem', '-subj', '/CN=evgenium-device',
             '-out', ROOT/'request.pem'])
    payload = {'token': token, 'device': (ROOT/'device').read_text().strip(), 'csr': (ROOT/'request.pem').read_text()}
    last = None
    for address in (SERVER,):
        try:
            with namespace():
                reply = tls_request(address, '/enroll', payload, timeout=6)
            profile = reply.get('profile', {})
            if reply.get('ok') is not True or profile.get('ca') != PINNED_CA or profile.get('server') != SERVER:
                raise RuntimeError('invalid_profile')
            if not re.fullmatch(r'device-[a-f0-9]{24}', profile.get('identity', '')):
                raise RuntimeError('invalid_identity')
            write(ROOT/'client.pem', profile['certificate'])
            write(ROOT/'ca.pem', PINNED_CA)
            write(ROOT/'x509'/'client.pem', profile['certificate'])
            write(ROOT/'x509ca'/'ca.pem', PINNED_CA)
            write(ROOT/'private'/'client-key.pem', (ROOT/'client-key.pem').read_text())
            command(['openssl', 'verify', '-purpose', 'sslclient', '-CAfile', ROOT/'ca.pem', ROOT/'client.pem'])
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            ctx.load_cert_chain(str(ROOT/'client.pem'), str(ROOT/'client-key.pem'))
            billing_data = reply.get('billing') if isinstance(reply.get('billing'), dict) else profile.get('billing')
            if isinstance(billing_data, dict):
                with contextlib.suppress(OSError, ValueError, TypeError):
                    _cache_billing(billing_data)
            route = physical_route()
            fingerprint = hashlib.sha256(json.dumps({key: route.get(key) for key in ('dev', 'gateway', 'prefsrc')}, sort_keys=True).encode()).hexdigest()
            write(ROOT/'profile.json', json.dumps({**profile, 'endpoint': address, 'physical_network': fingerprint}))
            return profile['identity'], address
        except (OSError, ssl.SSLError, RuntimeError, http.client.HTTPException) as exc:
            last = exc
    raise RuntimeError('enrollment_unavailable') from last


def daemon_configs(identity, address):
    RUNTIME.mkdir(mode=0o700, parents=True, exist_ok=True)
    includes = '\n'.join('include '+str(p) for pattern in ('/etc/strongswan.d/charon/*.conf', '/etc/strongswan/strongswan.d/charon/*.conf')
                         for p in Path('/').glob(pattern.lstrip('/')))
    write(ROOT/'strongswan.conf', f'''charon {{
 load_modular = yes
 install_routes = yes
 routing_table = 51822
 routing_table_prio = 100
 plugins {{
{includes}
  vici {{ socket = unix://{RUNTIME}/charon.vici }}
  resolve {{ load = no }}
  kernel-libipsec {{ load = no }}
 }}
}}
charon-systemd {{ journal {{ default = 0; ike = 1 }} }}
''')
    esp_proposals = 'aes256gcm16,chacha20poly1305' if platform.machine().lower() in ('x86_64', 'amd64') else 'chacha20poly1305'
    # Absolute credentials are local to this device, not shared by the account token.
    write(ROOT/'connection.conf', f'''connections {{
 {LAYOUT.ike} {{
  version = 2
  remote_addrs = {address}
  remote_port = {ACTIVE['port']}
  local_port = 4500
  vips = 0.0.0.0
  proposals = aes256gcm16-prfsha384-ecp384
  encap = yes
  fragmentation = yes
  mobike = yes
  dpd_delay = 15s
  local {{ auth = eap-tls; id = {identity}; eap_id = {identity}; certs = {ROOT}/client.pem }}
  remote {{ auth = pubkey; id = {ACTIVE['identity']}; cacerts = {ROOT}/ca.pem }}
  children {{
   {LAYOUT.ike}-net {{
    local_ts = dynamic
    remote_ts = 0.0.0.0/0
    reqid = {REQID}
    esp_proposals = {esp_proposals}
    replay_window = 1024
    dpd_action = clear
    start_action = none
   }}
  }}
 }}
}}
secrets {{ private-client {{ file = {ROOT}/client-key.pem }} }}
''')
    # StrongSwan config uses newlines, not semicolon separators (normalize compact blocks).
    for name in ('strongswan.conf', 'connection.conf'):
        path = ROOT/name
        path.write_text(path.read_text().replace('; ', '\n').replace('{ ', '{\n').replace(' }', '\n}'))
    rules = f'''table inet {NAMESPACE_GUARD} {{
 chain output {{
  type filter hook output priority -10; policy drop;
  oifname "lo" accept
  ip daddr 127.0.0.1 udp dport 24573 accept
  oifname "{FULL_PEER}" ip daddr 172.29.247.1 meta l4proto {{ tcp, udp }} th sport 53 accept
  ip daddr {address} udp dport {ACTIVE['port']} accept
  ip daddr 38.180.164.67 tcp dport {{ 24571, 24578 }} accept
  ip daddr 195.209.211.163 tcp dport 24579 accept
  meta skuid 0 ip daddr {{ {', '.join(dict.fromkeys((SERVER, address)))} }} tcp dport 8443 accept
  meta nfproto ipv4 ipsec out reqid {REQID} accept
 }}
 chain forward {{ type filter hook forward priority -10; policy drop; }}
}}'''
    inside(['nft', '-c', '-f', '-'], data=rules)
    inside(['nft', '-f', '-'], data=rules)


def swan_command(*args):
    return ['ip', 'netns', 'exec', NS, 'swanctl', *args, '--uri', 'unix://' + str(RUNTIME / 'charon.vici')]


def swan(*args, timeout=15, check=True):
    return command(swan_command(*args), timeout=timeout, check=check)


def initiate_ike(timeout=35):
    # KillMode=mixed delivers SIGTERM to this worker first. Do not spend the
    # entire handshake deadline in swanctl after the worker has been stopped.
    if STOP:
        raise RuntimeError('cancelled')
    args = swan_command('--initiate', '--child', LAYOUT.ike + '-net')
    deadline = time.monotonic() + timeout
    request = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        while not STOP:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise subprocess.TimeoutExpired(args, timeout)
            try:
                result = request.wait(timeout=min(remaining, 0.2))
            except subprocess.TimeoutExpired:
                continue
            if STOP:
                break
            if result:
                raise RuntimeError('command_failed')
            return
        raise RuntimeError('cancelled')
    finally:
        # Only the synchronous request is owned here. start_candidate()
        # owns charon, and the worker retains the guard during its cleanup.
        stop_process(request, grace=1)


def installed():
    try:
        result = swan('--list-sas', '--raw', timeout=3, check=False)
        return result.returncode == 0 and 'state=ESTABLISHED' in result.stdout and 'state=INSTALLED' in result.stdout
    except (OSError, subprocess.TimeoutExpired):
        return False


def health():
    with namespace():
        return tls_request(HEALTH, '/health', client=True, identity=ACTIVE['identity'], timeout=3).get('service') in ('evgenium-vpn', 'evgenium-starfive')


def download(size=1048576):
    # A bounded integrity check, not a claim to have measured the ISP's maximum rate.
    # Protocol v1 uses this fixed seed on deployed collectors and earlier clients.
    block = hashlib.shake_256(b'evgenium-starfive-integrity-v1').digest(65536)
    expected = hashlib.sha256((block*(size//len(block)+1))[:size]).hexdigest()
    context = ssl.create_default_context(cadata=PINNED_CA)
    context.load_cert_chain(str(ROOT/'client.pem'), str(ROOT/'client-key.pem'))
    with namespace():
        sock = socket.create_connection((HEALTH, 8443), timeout=10)
        tls = context.wrap_socket(sock, server_hostname=ACTIVE['identity'])
        connection = http.client.HTTPConnection(HEALTH, 8443, timeout=10); connection.sock = tls
        try:
            start = time.monotonic()
            connection.request('GET', '/blob?size='+str(size))
            response = connection.getresponse()
            if response.status != 200:
                raise RuntimeError('transfer_http')
            digest = hashlib.sha256(); received = 0
            while received < size:
                data = response.read(min(65536, size-received))
                if not data:
                    break
                digest.update(data); received += len(data)
            elapsed = time.monotonic()-start
        finally:
            connection.close()
    if received != size or digest.hexdigest() != expected:
        raise RuntimeError('integrity_failed')
    return {'bytes': received, 'download_mbps': round(received*8/elapsed/1e6, 2),
            'elapsed_ms': round(elapsed*1000), 'integrity': True, 'limited_sample': True}


def _billing_cache_path():
    return ROOT / 'billing.json'


def _read_billing_cache():
    path = _billing_cache_path()
    if path.is_symlink() or not token_status()['has_token']:
        return {}
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    if 'tariff' in data or 'vpn_allowed' in data:
        clean = {k: v for k, v in data.items() if k not in ('token', 'available', 'cached')}
        sync_error = str(data.get('sync_error') or '')
        stale = bool(data.get('stale') or sync_error)
        return {**clean, 'available': True, 'cached': True, 'stale': stale, 'sync_error': sync_error}
    sync_error = data.get('sync_error')
    if isinstance(sync_error, str) and sync_error:
        return {'available': False, 'cached': False, 'stale': True, 'sync_error': sync_error}
    return {}


def _cache_billing(billing):
    if not isinstance(billing, dict) or ('tariff' not in billing and 'vpn_allowed' not in billing):
        return None
    record = {k: v for k, v in billing.items() if k not in ('token', 'stale', 'sync_error', 'available', 'cached')}
    record['fetched_at'] = int(time.time())
    write(_billing_cache_path(), json.dumps(record, ensure_ascii=False))
    return {**record, 'available': True, 'cached': False, 'stale': False, 'sync_error': ''}


def billing_status(refresh=False):
    if not refresh:
        return _read_billing_cache()
    if not token_status()['has_token']:
        raise ValueError('Сначала подтвердите токен клиента.')
    if not (ROOT / 'device').exists():
        write(ROOT / 'device', secrets.token_hex(16))
    payload = {'token': (ROOT / 'token').read_text().strip(), 'device': (ROOT / 'device').read_text().strip()}
    reply = None
    primary_exc = None
    try:
        with namespace() if Path('/run/netns/' + NS).exists() else contextlib.nullcontext():
            reply = tls_request(SERVER, '/billing', payload, timeout=5)
    except RuntimeError as exc:
        primary_exc = exc
    except (OSError, ssl.SSLError, ValueError, KeyError, http.client.HTTPException) as exc:
        primary_exc = exc
    if primary_exc is None:
        try:
            if not isinstance(reply, dict) or reply.get('ok') is not True or not isinstance(reply.get('billing'), dict):
                raise ValueError('invalid_billing')
            cached = _cache_billing(reply['billing'])
            if cached is None:
                raise ValueError('invalid_billing')
            return cached
        except (OSError, ValueError, KeyError, TypeError) as exc:
            primary_exc = exc
    if isinstance(primary_exc, RuntimeError):
        sync_error = 'request_rejected'
    else:
        try:
            portal_reply = _portal_billing_request(payload, timeout=5)
            if not isinstance(portal_reply, dict) or portal_reply.get('ok') is not True or not isinstance(portal_reply.get('billing'), dict):
                raise ValueError('invalid_billing')
            cached = _cache_billing(portal_reply['billing'])
            if cached is None:
                raise ValueError('invalid_billing')
            return cached
        except RuntimeError:
            sync_error = 'request_rejected'
        except (OSError, ssl.SSLError, ValueError, KeyError, TypeError, http.client.HTTPException, urllib.error.URLError):
            sync_error = 'unavailable'
    existing = _read_billing_cache()
    if existing.get('available') or 'tariff' in existing or 'vpn_allowed' in existing:
        clean = {k: v for k, v in existing.items() if k not in ('available', 'cached', 'token')}
        record = {**clean, 'stale': True, 'sync_error': sync_error}
        write(_billing_cache_path(), json.dumps(record, ensure_ascii=False))
        return {**clean, 'available': True, 'cached': True, 'stale': True, 'sync_error': sync_error}
    write(_billing_cache_path(), json.dumps({'stale': True, 'sync_error': sync_error, 'fetched_at': int(time.time())}, ensure_ascii=False))
    return {'available': False, 'cached': False, 'stale': True, 'sync_error': sync_error}


def device_status():
    try:
        info=json.loads((ROOT/'device-info.json').read_text())
        return {'device_name':info.get('name',''),'device_number':info.get('number'),
                'device_name_pending':bool(info.get('pending') or info.get('sync_error'))}
    except (OSError,ValueError):return {'device_name':'','device_number':None,'device_name_pending':False}


def sync_device_name(name=None):
    import unicodedata
    if not token_status()['has_token']:raise ValueError('Сначала подтвердите токен клиента.')
    if name is not None:
        name=unicodedata.normalize('NFC',str(name)).strip()
        if not 1<=len(name)<=64 or any(unicodedata.category(c).startswith('C') for c in name):
            raise ValueError('Имя должно содержать от 1 до 64 обычных символов.')
    if not (ROOT/'device').exists():write(ROOT/'device',secrets.token_hex(16))
    try:info=json.loads((ROOT/'device-info.json').read_text())
    except (OSError,ValueError):info={}
    if name is not None:info.update(name=name,pending=True)
    payload={'token':(ROOT/'token').read_text().strip(),'device':(ROOT/'device').read_text().strip()}
    if info.get('pending'):payload['name']=info['name']
    try:
        with namespace() if Path('/run/netns/'+NS).exists() else contextlib.nullcontext():
            reply=tls_request(SERVER,'/device',payload,timeout=5)
        if isinstance(reply,dict) and isinstance(reply.get('billing'),dict):
            with contextlib.suppress(OSError,ValueError,TypeError):
                _cache_billing(reply['billing'])
        value=reply['device'];number=int(value['number'])
        if not isinstance(value['name'],str) or not 1<=len(value['name'])<=64 or number<1:raise ValueError('invalid_device_metadata')
        info={'name':value['name'],'number':number,'pending':False,'sync_error':False}
        if isinstance(value,dict) and isinstance(value.get('billing'),dict) and not (isinstance(reply,dict) and isinstance(reply.get('billing'),dict)):
            with contextlib.suppress(OSError,ValueError,TypeError):
                _cache_billing(value['billing'])
    except (OSError,RuntimeError,ValueError,KeyError,http.client.HTTPException):
        info['sync_error']=True
    write(ROOT/'device-info.json',json.dumps(info,ensure_ascii=False))
    return device_status()


def token_status():
    try:
        token = (ROOT/'token').read_text().strip()
    except FileNotFoundError:
        token = ''
    valid = re.fullmatch(TOKEN_PATTERN, token) is not None
    return {'has_token': valid,
            'token_hint': 'EVN1-•••• · ID ' + hashlib.sha256(token.encode()).hexdigest()[:8] if valid else ''}


def save_token(token):
    token = token.strip()
    if not re.fullmatch(TOKEN_PATTERN, token):
        raise ValueError('Нужен токен клиента формата EVN1-…')
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    old = (ROOT/'token').read_text().strip() if (ROOT/'token').exists() else ''
    if old == token:
        sync_device_name();return
    if command(['systemctl', 'is-active', '--quiet', UNIT], check=False).returncode == 0:
        raise RuntimeError('Сначала отключите VPN-туннель перед сменой токена.')
    # A different account needs its own device credentials. Never reuse its certificate.
    for name in ('device-info.json', 'device', 'billing.json', 'client-key.pem', 'client.pem', 'profile.json', 'request.pem',
                 'private/client-key.pem', 'x509/client.pem', 'ranking.json', 'recalibrate', 'events.json', 'support-preview.json'):
        (ROOT/name).unlink(missing_ok=True)
    write(ROOT/'token', token)
    sync_device_name()
    stage('off', 'Токен сохранён. Нажмите «Подключить».', 0, active=False, metrics={})


def panic_enabled():
    try:return json.loads((ROOT/'panic.json').read_text()).get('enabled') is True
    except (OSError,ValueError,AttributeError):return False


def set_panic(enabled):
    if type(enabled) is not bool:raise ValueError('panic expects a boolean')
    write(ROOT/'panic.json',json.dumps({'enabled':enabled}))
    if enabled:
        connect(restart=True)
    else:
        command(['systemctl','disable',UNIT],check=False)
        if command(['systemctl','is-active','--quiet',UNIT],check=False).returncode==0:
            connect(restart=True)


def recovery_pause(seconds):
    # Keep SIGTERM responsive even during an indefinitely long outage.
    for _ in range(int(seconds*10)):
        if STOP:return
        time.sleep(.1)


def recovery_route(rank,current,selected,panic=False):
    if panic or selected=='auto':
        return rank.next_after(current) or next(iter(rank.candidates()),None)
    return current


# Runs as an isolated interpreter in the existing network namespace. Only the
# fixed VPN ingress sockets are opened. No identity, payload or user DNS.
_CHECK_INGRESS = """
import concurrent.futures, json, socket, sys
def ready(endpoint):
    name, host, port = endpoint
    try:
        with socket.create_connection((host, port), timeout=.65):
            return name
    except OSError:
        return None
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    print(json.dumps(list(pool.map(ready, json.load(sys.stdin)))))
"""


def recovery_order(rank, current):
    """One temporary rotation. Unanswered probes never exclude a route."""
    saved = rank.candidates()
    start = saved.index(current)+1
    others = saved[start:] + saved[:start-1]
    endpoints = [(c['id'], c.get('transport_address', c['address']),
                  c.get('transport_port', 24571 if c['tls'] else 24578))
                 for c in CANDIDATES if c['id'] in others and (c['tls'] or c.get('evgt'))]
    if len(others) > 1 and endpoints and not STOP:
        try:
            reply = inside([sys.executable, '-I', '-c', _CHECK_INGRESS],
                           data=json.dumps(endpoints), timeout=1.2)
            ready = set(json.loads(reply.stdout))
            # Native UDP cannot be assessed by a TCP handshake.
            if ready - {None}:
                others.sort(key=lambda i: i != 'ru-udp' and i not in ready)
        except (OSError, ValueError, RuntimeError, TypeError, subprocess.TimeoutExpired):
            pass
    return others + [current]


def connect(token='', repair=False, restart=False):
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    if token:
        save_token(token)
    if not token_status()['has_token']:
        raise ValueError('Введите и подтвердите токен клиента.')
    ensure_dependencies()
    if repair:
        write(ROOT/'recalibrate', '1')
    panic = panic_enabled()
    write(UNIT_DIR / UNIT, unit_text(LAYOUT, 'unit', panic=panic), mode=0o644)
    write(UNIT_DIR / RECOVERY_UNIT, unit_text(LAYOUT, 'recovery'), mode=0o644)
    command(['systemctl', 'daemon-reload'])
    command(['systemctl', 'enable', RECOVERY_UNIT])
    if panic:
        command(['systemctl', 'enable', UNIT])
    command(['systemctl','reset-failed',UNIT],check=False)
    stage('starting' , 'Готовлю подключение в Эстонию.', 2, active=False, retry=0, error_code='')
    command(['systemctl', 'restart' if repair or restart else 'start', UNIT])
    print('VPN запускается.',flush=True)


def disconnect():
    command(['systemctl','disable',UNIT],check=False)
    stopped = command(['systemctl', 'stop', UNIT], check=False, timeout=25)
    if stopped.returncode:
        # A first or repeated explicit disconnect may have no tunnel unit.
        # A failed stop of an installed worker must retain its guard.
        state = command(['systemctl', 'show', '-p', 'LoadState', '-p', 'ActiveState', UNIT], check=False, timeout=3)
        if state.returncode not in (0, 4) or set(state.stdout.splitlines()) != {'LoadState=not-found', 'ActiveState=inactive'}:
            raise RuntimeError('Не удалось остановить службу VPN. Защита сохранена.')
    cleanup()
    cleanup_full(release=True)
    stage('off', 'VPN выключен.', 0, active=False)
    print('VPN выключен.')


def start_daemon(env):
    (RUNTIME/'charon.vici').unlink(missing_ok=True)
    log = (ROOT/'charon.log').open('w')
    daemon = subprocess.Popen(['ip', 'netns', 'exec', NS, charon_binary()],
                              env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
    log.close()
    try:
        for _ in range(60):
            if STOP or daemon.poll() is not None:
                raise RuntimeError('daemon_stopped')
            if (RUNTIME/'charon.vici').exists() and swan('--stats', check=False, timeout=1).returncode == 0:
                break
            time.sleep(.1)
        swan('--load-creds', '--noprompt', '--file', ROOT/'connection.conf')
        swan('--load-conns', '--file', ROOT/'connection.conf')
        return daemon
    except BaseException:
        stop_process(daemon)
        raise


def stop_process(process, grace=5):
    if process is not None and process.poll() is None:
        process.terminate()
        try:process.wait(timeout=grace)
        except subprocess.TimeoutExpired:process.kill();process.wait(timeout=3)


def stop_candidate(daemon=None):
    global TLS_PROCESS
    stop_process(daemon)
    stop_process(TLS_PROCESS);TLS_PROCESS=None
    cleanup()


def prepare_data_plane(address):
    if not full_state().exists():
        if Path('/sys/class/net/'+FULL_HOST).exists():
            raise RuntimeError('full_interface_collision')
        if command(['ip','route','show','table',FULL_TABLE],check=False).stdout.strip():
            raise RuntimeError('full_table_collision')
        if command(['ip','route','show','table',ADMIN_TABLE],check=False).stdout.strip():
            raise RuntimeError('admin_table_collision')
        if any(r.get('priority') in (79,80) for r in json.loads(command(['ip','-j','-4','rule']).stdout)):
            raise RuntimeError('full_rule_collision')
        write(full_state(),json.dumps({'active':False,'measurement_only':True}))
    full_namespace(address)
    start_namespace_dns()


def start_candidate(candidate,identity,*,handshake_timeout=35):
    global ACTIVE,TLS_PROCESS
    ACTIVE=candidate
    write(ROOT/'active-path.json',json.dumps({'id':candidate['id']}))
    setup_network()
    daemon_configs(identity,candidate['address'])
    if candidate['tls'] or candidate.get('evgt'):
        if candidate.get('evgt'):
            binary=ensure_evgt_binary()
            carrier=[str(binary),'-mode','client','-server',candidate.get('transport_address',candidate['address'])+':'+str(candidate.get('transport_port',24578)),'-server-name',candidate['identity'],
                     '-udp-listen','127.0.0.1:24573','-udp-peer',CLIENT+':4500',
                     '-ca',str(ROOT/'ca.pem'),'-cert',str(ROOT/'client.pem'),'-key',str(ROOT/'client-key.pem')]
        else:carrier=['/usr/local/sbin/vpnctl','internal-tls-client']
        TLS_PROCESS=subprocess.Popen(['ip','netns','exec',NS,*carrier],
                                     stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                                     stderr=None if candidate.get('evgt') else subprocess.DEVNULL)
        for _ in range(50):
            if STOP:raise RuntimeError('cancelled')
            if TLS_PROCESS.poll() is not None:raise RuntimeError('tls_carrier_stopped')
            if '127.0.0.1:24573' in inside(['ss','-anu'],check=False).stdout:break
            time.sleep(.1)
        else:raise RuntimeError('tls_carrier_not_ready')
        inside(['nft','-f','-'],data=f"table ip evn_tls_carrier {{\n chain output {{\n type nat hook output priority dstnat; policy accept;\n ip daddr {candidate['address']} udp dport {candidate['port']} redirect to :24573\n }}\n}}\n")
    env={**os.environ,'STRONGSWAN_CONF':str(ROOT/'strongswan.conf')};env.pop('NOTIFY_SOCKET',None)
    daemon=start_daemon(env)
    try:
        initiate_ike(timeout=handshake_timeout)
        if STOP:raise RuntimeError('cancelled')
        if not installed():raise RuntimeError('handshake_failed')
        prepare_data_plane(candidate['address'])
        if not egress_health():raise RuntimeError('estonia_egress_failed')
        return daemon
    except BaseException:
        stop_process(daemon);raise


def speed_sample(size=2097152):
    """Bounded synthetic bidirectional probe; never reads user files."""
    payload=ROOT/'speed-payload.bin'
    if not payload.exists() or payload.stat().st_size!=size:
        with payload.open('wb') as f:
            for _ in range(size//65536):f.write(secrets.token_bytes(65536))
        payload.chmod(0o600)
    base=['curl','-4','--noproxy','*','--fail','--silent','--show-error','--connect-timeout','3','--max-time','12',
          '--output','/dev/null','--write-out','%{http_code} %{size_download} %{size_upload} %{time_total} %{time_connect}']
    results=[]
    for direction in ('down','up'):
        if STOP:raise RuntimeError('cancelled')
        extra=['https://speed.cloudflare.com/__down?bytes='+str(size)] if direction=='down' else ['--data-binary','@'+str(payload),'https://speed.cloudflare.com/__up']
        r=inside(base+extra,timeout=14,check=False)
        try:
            code,down,up,elapsed,latency=r.stdout.split()
            count=float(down if direction=='down' else up)
            if r.returncode or code!='200' or count<size:raise ValueError()
            results.append((count*8/max(.001,float(elapsed))/1e6,float(latency)*1000))
        except (ValueError,TypeError):return {'available':False}
    return {'available':True,'download_mbps':round(results[0][0],2),'upload_mbps':round(results[1][0],2),
            'latency_ms':round(max(x[1] for x in results),1),'sample_bytes':size}


def traffic_total():
    try:
        stats=Path('/sys/class/net')/FULL_HOST/'statistics'
        return sum(int((stats/name).read_text()) for name in ('rx_bytes','tx_bytes'))
    except (OSError,ValueError):return 0


def speed_degraded(sample,baseline):
    # Require usable samples and a meaningful baseline in the affected direction.
    return bool(sample.get('available') and any(
        baseline.get(k,0)>=2 and sample.get(k,0)<baseline[k]*.2
        for k in ('download_mbps','upload_mbps')))


def worker():
    global STOP
    STOP=False
    signal.signal(signal.SIGTERM,lambda *_:globals().__setitem__('STOP',True))
    signal.signal(signal.SIGINT,lambda *_:globals().__setitem__('STOP',True))
    attempts=0
    while not STOP:
        worker_once()
        if STOP or not panic_enabled():return
        attempts+=1
        stage('repairing','Панический поиск: повторяю подготовку VPN.',5,
              active=False,retry=attempts)
        recovery_pause(min(30,5*attempts))


def worker_once():
    daemon=None
    rank=rank_api.Ranking(ROOT/'ranking.json',[x['id'] for x in CANDIDATES])
    try:
        cleanup();refresh_retained_guard()
        stage('prepare','Готовлю защищённые маршруты.',5,active=False,metrics={},error_code='',scope='selected' if policy is not None and policy.inclusive(policy.load()) else 'full-device',routing_worker_pid=os.getpid())
        setup_network()
        identity,_=enroll()
        sync_device_name()
        cleanup()
        loaded=rank.load()
        if loaded and rank.migrated:
            rank.save()
        selected=selected_route()
        rebuild=(ROOT/'recalibrate').exists() or (selected=='auto' and not loaded)
        if not loaded:rank.bootstrap()
        if rebuild and not panic_enabled():
            measurements={}
            for i,candidate in enumerate(CANDIDATES):
                if STOP:return
                stage('ranking','Проверяю маршрут: '+candidate['label'],10+int(i*60/len(CANDIDATES)),active=False,path=candidate['id'])
                try:
                    daemon=start_candidate(candidate,identity,handshake_timeout=8)
                    try:
                        integrity=download(1048576)['integrity']
                    except RuntimeError as error:
                        if str(error)=='integrity_failed':raise
                        integrity=None
                    except (OSError,ValueError,subprocess.TimeoutExpired):
                        integrity=None
                    measurements[candidate['id']]={'ok':True,**speed_sample(2097152 if integrity is True else 1048576),'integrity':integrity}
                except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired):
                    if STOP:return
                    measurements[candidate['id']]={'ok':False}
                finally:
                    stop_candidate(daemon);daemon=None
            rank.build(measurements)
            (ROOT/'recalibrate').unlink(missing_ok=True)
        candidates={x['id']:x for x in CANDIDATES}
        current=selected if selected!='auto' else next(iter(rank.candidates()),None)
        pending=[]
        missed=0
        while current and not STOP:
            candidate=candidates[current]
            try:
                stage('handshake','Подключаю: '+candidate['label'],75,active=False,path=current)
                quick=(selected=='auto' or panic_enabled()) and len(candidates)>1 and missed<len(candidates)
                daemon=start_candidate(candidate,identity,handshake_timeout=7 if quick else 35)
                stage('routing','Подключаю трафик к проверенному маршруту.',92)
                dns_warning = activate_full(candidate['address'])
                stage('connected',connected_message(candidate['label'], dns_warning),100,active=True,path=current,
                      metrics=rank.data['entries'][current],since=int(time.time()),error_code='')
                pending.clear()
                missed=0
                failures=0;slow=0;last_traffic=traffic_total();next_speed=time.monotonic()+600+secrets.randbelow(60);next_egress=time.monotonic()+10
                while not STOP:
                    for _ in range(3 if failures else (20 if panic_enabled() else 30)):
                        if STOP:break
                        if daemon.poll() is not None or (TLS_PROCESS is not None and TLS_PROCESS.poll() is not None):
                            raise RuntimeError('carrier_stopped')
                        time.sleep(.1)
                    if STOP:break
                    try:
                        if policy is not None:policy.ensure_route()
                        if DNS_PROCESS is None or DNS_PROCESS.poll() is not None:
                            stage('repairing','Перезапускаю защищённый DNS.',90,active=False,error_code='private_dns_stopped')
                            start_namespace_dns()
                        now=time.monotonic()
                        check_egress=bool(failures or now>=next_egress)
                        healthy=path_healthy(daemon,check_egress=check_egress)
                        if healthy and check_egress:
                            next_egress=now+10
                        if healthy:
                            dns_warning = check_system_dns()
                    except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired):healthy=False
                    failures=0 if healthy else failures+1
                    if failures>=2:raise RuntimeError('path_health_failed')
                    if not healthy:
                        stage('checking','Ответ задерживается. Проверяю текущий маршрут.',90,active=False)
                        continue
                    if time.monotonic()>=next_speed:
                        traffic=traffic_total()
                        if not slow and traffic-last_traffic<4194304:
                            last_traffic=traffic;next_speed=time.monotonic()+600+secrets.randbelow(60)
                        else:
                            last_traffic=traffic
                            sample=speed_sample(2097152);baseline=rank.data['entries'][current]
                            degraded=speed_degraded(sample,baseline)
                            slow=slow+1 if degraded else 0
                            next_speed=time.monotonic()+(20 if slow else 600+secrets.randbelow(60))
                            if slow>=3:raise RuntimeError('confirmed_speed_drop')
                    stage('connected',connected_message(candidate['label'], dns_warning),100,active=True,path=current,error_code='')
            except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired) as exc:
                if STOP:break
                reason=str(exc) if re.fullmatch('[a-z_]{1,64}',str(exc)) else 'connection_failed'
                # A missing physical interface is not a transport's defeat.
                try:
                    route=physical_route();carrier=Path('/sys/class/net')/route['dev']/'carrier'
                    try:
                        offline=carrier.exists() and carrier.read_text().strip()=='0'
                    except OSError:
                        operstate=Path('/sys/class/net')/route['dev']/'operstate'
                        try:offline=operstate.exists() and operstate.read_text().strip()=='down'
                        except OSError:offline=False
                except (OSError,RuntimeError):offline=True
                rotating=selected=='auto' or panic_enabled()
                if offline:
                    pending.clear()
                    missed=0
                elif rotating:
                    if not pending:
                        pending=recovery_order(rank,current)
                    current=pending.pop(0)
                    missed+=1
                stage('repairing','Связь потеряна. Переключаю защищённый маршрут.' if not offline else 'Ожидаю восстановления физической сети.',65,
                      active=False,error_code=reason)
                recovery_pause(2 if offline else (.2 if rotating and pending else 3))
            finally:
                stop_candidate(daemon);daemon=None
        if not STOP:
            stage('failed','Нет настроенных маршрутов.',0,
                  active=False,error_code='ranking_exhausted')
    except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired) as exc:
        if not STOP:
            code=str(exc) if re.fullmatch('[a-z_]{1,64}',str(exc)) else 'connection_failed'
            stage('failed','Не удалось подготовить VPN. Нажмите «Восстановить».',0,active=False,error_code=code)
    finally:
        stop_candidate(daemon)
        if STOP:stage('off','VPN выключен.',0,active=False)
