#!/usr/bin/python3
"""Manage nftables rules for production evgenium-link-rs (root netns, raw IPv4 carrier)."""
import json
import pathlib
import subprocess
import sys

B = pathlib.Path('/opt/evgenium-link-rs')
TABLE = 'evg_link_rs'
COMMENT = 'evgenium-link-rs-raw'


def q(args, check=True, **kw):
    return subprocess.run(args, text=True, capture_output=True, check=check, timeout=15, **kw)


def save(state_path, data):
    tmp = B / 'owned.tmp'
    tmp.write_text(json.dumps(data))
    tmp.chmod(0o600)
    tmp.replace(state_path)


def down():
    state_path = B / 'owned.json'
    if not state_path.exists():
        return
    s = json.loads(state_path.read_text())
    if s.get('outer_rules'):
        listed = q(['nft', '-ja', 'list', 'chain', 'inet', 'firewall', 'input'], check=False)
        if listed.returncode == 0 and listed.stdout.strip():
            obj = json.loads(listed.stdout)
            for item in obj.get('nftables', []):
                rule = item.get('rule', {})
                if rule.get('comment') == COMMENT:
                    q(['nft', 'delete', 'rule', 'inet', 'firewall', 'input', 'handle', str(rule['handle'])], check=False)
    if s.get('nat_table'):
        q(['nft', 'delete', 'table', 'ip', 'evg_link_rs_nat'], check=False)
    if s.get('table'):
        q(['nft', 'delete', 'table', 'inet', TABLE], check=False)
    state_path.unlink(missing_ok=True)


def up():
    if pathlib.Path('/var/lib/evgenium-link/resource-hold').exists():
        raise RuntimeError('resource hold active')
    c = json.loads((B / 'config.json').read_text())
    iface = c.get('tun_if', 'evg-link-rs')
    wg_port = int(c.get('wg_port', 24547))
    protos = c.get('protos', [int(c.get('proto', 142))])
    subnet_prefix = '.'.join(c['address'].split('.')[:3]) + '.'
    state_path = B / 'owned.json'
    if state_path.exists():
        down()
    assert not pathlib.Path('/sys/class/net', iface).exists(), f'unowned interface {iface}'
    assert q(['nft', 'list', 'table', 'inet', TABLE], check=False).returncode != 0, f'unowned table {TABLE}'
    assert subnet_prefix not in q(['ip', '-4', 'route', 'show', 'table', 'all']).stdout, 'link-rs subnet collision'
    s = {}
    save(state_path, s)
    try:
        in_port = 'sport' if c['role'] == 'ru' else 'dport'
        out_port = 'dport' if c['role'] == 'ru' else 'sport'
        if c['role'] == 'ru':
            in_extra = f'\n  iifname "{iface}" ip saddr {c["peer"]} ip daddr {c["address"]} tcp sport 24578 ct state established,related accept'
            fwd_rules = f'''  iifname "{iface}" drop
  oifname "{iface}" drop'''
            out_extra = f'\n  oifname "{iface}" ip saddr {c["address"]} ip daddr {c["peer"]} tcp dport 24578 accept'
        else:
            in_extra = ''
            fwd_rules = f'''  iifname "{iface}" oifname "evg-dir-host" ip saddr {c["peer"]} ip daddr 10.203.93.2 tcp dport 24578 accept
  iifname "evg-dir-host" oifname "{iface}" ip saddr 10.203.93.2 ip daddr {c["peer"]} tcp sport 24578 ct state established,related accept
  iifname "{iface}" drop
  oifname "{iface}" drop'''
            out_extra = ''
        rules = f'''table inet {TABLE} {{
 chain input {{
  type filter hook input priority -40; policy accept;
  iifname "{iface}" ip saddr {c['peer']} ip daddr {c['address']} udp {in_port} {wg_port} accept{in_extra}
  iifname "{iface}" ip saddr {c['peer']} ip daddr {c['address']} ip protocol icmp accept
  iifname "{iface}" counter drop
 }}
 chain forward {{
  type filter hook forward priority -40; policy accept;
{fwd_rules}
 }}
 chain output {{
  type filter hook output priority -40; policy accept;
  oifname "{iface}" ip saddr {c['address']} ip daddr {c['peer']} udp {out_port} {wg_port} accept{out_extra}
  oifname "{iface}" ip saddr {c['address']} ip daddr {c['peer']} ip protocol icmp accept
  oifname "{iface}" counter drop
 }}
}}
'''
        q(['nft', '-c', '-f', '-'], input=rules)
        q(['nft', '-f', '-'], input=rules)
        s['table'] = True
        save(state_path, s)
        if c['role'] == 'est':
            nat_rules = f'''table ip evg_link_rs_nat {{
 chain pre {{
  type nat hook prerouting priority dstnat; policy accept;
  iifname "{iface}" ip saddr {c['peer']} ip daddr {c['address']} tcp dport 24578 dnat to 10.203.93.2:24578
 }}
}}
'''
            q(['nft', '-c', '-f', '-'], input=nat_rules)
            q(['nft', '-f', '-'], input=nat_rules)
            s['nat_table'] = True
            save(state_path, s)
        if c['role'] == 'ru':
            wan_if = c.get('wan_if', 'enp3s0')
            outer_lines = ''.join(
                f'insert rule inet firewall input iifname "{wan_if}" ip saddr {c["remote"]} '
                f'ip daddr {c["local"]} ip protocol {int(p)} counter accept comment "{COMMENT}"\n'
                for p in protos
            )
            q(['nft', '-f', '-'], input=outer_lines)
            s['outer_rules'] = True
            save(state_path, s)
    except BaseException:
        down()
        raise


def hold():
    if pathlib.Path('/var/lib/evgenium-link/resource-hold').exists():
        q(['systemctl', 'stop', 'evgenium-link-rs.service'], check=False)


if __name__ == '__main__':
    action = sys.argv[1] if len(sys.argv) > 1 else ''
    if action == 'up':
        up()
    elif action == 'down':
        down()
    elif action == 'hold':
        hold()
    else:
        raise SystemExit('usage: firewall.py up|down|hold')
