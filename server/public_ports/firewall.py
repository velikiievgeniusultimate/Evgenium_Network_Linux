"""Only sockets owned by the public port relay may receive Internet traffic."""
import json
import subprocess
import sys

NFT = '/usr/sbin/nft'
tag = 'evgenium-public-ports'
table = ['inet','firewall','input']
rules = json.loads(subprocess.check_output([NFT,'-j','-a','list','chain',*table]))['nftables']
for entry in rules:
    rule = entry.get('rule', {})
    if rule.get('comment') == tag:
        subprocess.run([NFT,'delete','rule',*table,'handle',str(rule['handle'])],check=True)
if sys.argv[1] == 'add':
    for protocol in ('tcp','udp'):
        line = (f'insert rule inet firewall input ip daddr 195.209.211.163 {protocol} dport 32000-32199 '
                f'socket cgroupv2 level 2 "system.slice/evgenium-public-ports.service" counter accept comment "{tag}"\n')
        subprocess.run([NFT,'-f','-'],input=line,text=True,check=True)
