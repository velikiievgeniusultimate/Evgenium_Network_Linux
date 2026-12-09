import base64,importlib.util,json,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).parents[1]
spec=importlib.util.spec_from_file_location('unified',ROOT/'src/vpnctl.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
p=m.policy

class PolicyTests(unittest.TestCase):
 def test_direct_scope_only_matches_the_calling_owners_slice(self):
  group='user.slice/user-1000.slice/user@1000.service/app.slice/app-evgeniumdirect.slice'
  self.assertEqual(p.direct_scope_group(1000,'0::/'+group+'/run-1.scope\n'),group)
  for cgroup in ('0::/system.slice/evgenium-vpn.service',f'0::/{group}-other/run.scope',f'0::/{group.replace("1000","1001")}/run.scope'):
   with self.subTest(cgroup=cgroup),self.assertRaises(ValueError):p.direct_scope_group(1000,cgroup)
  rules=p.direct_scope_rules(group,'wlan0','192.168.1.1')
  self.assertIn(f'socket cgroupv2 level 5 "{group}"',rules)
  self.assertIn('priority -149',rules)
  self.assertIn('priority -102',rules)
  self.assertIn('th dport 53 counter dnat ip to 192.168.1.1',rules)
  self.assertIn('oifname != { "lo", "wlan0" } counter drop',rules)

 def test_full_device_guard_allows_the_configured_hsvds_relay_only_for_the_tunnel(self):
  t=m.vpn_tunnel
  relay=next(c for c in t.CANDIDATES if c['id']=='ee-evgt-ru')
  original=t.LAYOUT
  self.addCleanup(t.use_layout,original)
  for layout in (t.CURRENT,t.LEGACY):
   with self.subTest(layout=layout.unit),patch.object(p,'waydroid_network',return_value={'networks':[]}):
    t.use_layout(layout)
    rules=p.firewall(p.defaults(),[],1001)
    port=relay['transport_port']
    carrier_rules=[line.strip() for line in rules.splitlines() if str(port) in line]
    self.assertEqual(carrier_rules,[f'iifname "{layout.host}" ip saddr {t.CLIENT} ip daddr {relay["transport_address"]} tcp dport {port} accept'])
    self.assertIn('type filter hook forward priority -30; policy drop;',rules)

 def test_migration_retains_explicit_rules_and_defaults_waydroid_direct(self):
  with tempfile.TemporaryDirectory() as td,patch.object(p,'PATH',Path(td)/'policy.json'):
   root=Path(td)
   for name,text in [('apps','firefox\n/opt/app\n'),('nets','203.0.113.0/24\n'),('sites','example.com\n')]: (root/name).write_text(text)
   settings={'direct_apps':str(root/'apps'),'direct_networks':str(root/'nets'),'direct_sites':str(root/'sites'),'owner_home':td}
   with patch.object(m,'read_server_ports',return_value={('tcp',25565)}):p.migration(settings)
   d=p.load();self.assertEqual(d['applications'],['firefox','/opt/app']);self.assertIn('example.com',d['networks']);self.assertEqual(d['ports'],['tcp:25565:in']);self.assertTrue(d['waydroid_direct'])
   d['waydroid_direct']=False;p.save(d);p.migration(settings);self.assertFalse(p.load()['waydroid_direct'])
 def test_reject_injection_reserved_network_and_misplaced_dns_rule(self):
  for cat,value in [('networks','10.0.0.0/8'),('networks','0.0.0.0/0'),('networks','https://example.com'),('applications','a\nrule'),('dns','127.0.0.53'),('ports','udp:53:out'),('ports','tcp:70000:in')]:
   with self.subTest(cat=cat,value=value),self.assertRaises(ValueError):p.normalize(cat,value)
 def test_idna_and_direction_normalization(self):
  self.assertEqual(p.normalize('networks','=пример.рф'),'=xn--e1afmkfd.xn--p1ai')
  self.assertEqual(p.normalize('ports','TCP:25565'),'tcp:25565:both')
 def test_deadlock_relay_exception_defaults_to_udp_and_can_be_disabled(self):
  with patch.object(p,'waydroid_network',return_value={'networks':[]}):
   policy=p.defaults()
   active=p.firewall(policy,[],1001)
   policy['disabled_base'].append('networks:deadlock-sdr')
   disabled=p.firewall(policy,[],1001)
  rules=[line for line in active.splitlines() if line not in disabled.splitlines()]
  self.assertEqual(len(rules),3)
  self.assertTrue(all(' udp dport 27015-' in line for line in rules))
  self.assertTrue(any('155.133.248.36' in line and '27015-27060' in line for line in rules))
 def test_base_switch_round_trip_does_not_erase_user_entries(self):
  with tempfile.TemporaryDirectory() as d,patch.object(p,'PATH',Path(d)/'policy.json'),patch.object(m.vpn_tunnel,'full_guard_active',return_value=False):
   p.change('add','networks','example.com');p.change('base','networks','lan',False)
   self.assertFalse(p.public()['base']['networks'][0]['enabled']);self.assertEqual(p.load()['networks'],['example.com'])
   p.change('base','networks','lan',True);self.assertTrue(p.public()['base']['networks'][0]['enabled'])
 def test_failed_live_change_restores_saved_policy(self):
  with tempfile.TemporaryDirectory() as d,patch.object(p,'PATH',Path(d)/'policy.json'),patch.object(m.vpn_tunnel,'full_guard_active',return_value=True),patch.object(p.Path,'exists',return_value=True),patch.object(p,'apply',side_effect=[RuntimeError('bad rule'),None]):
   p.save(p.defaults())
   with self.assertRaises(RuntimeError):p.change('add','applications','firefox')
   self.assertEqual(p.load()['applications'],[])
 def test_token_action_does_not_need_network_or_start_connection(self):
  payload=base64.urlsafe_b64encode(json.dumps({'action':'token-save','token':'EVN1-'+'a'*43}).encode()).decode()
  with patch.object(m.vpn_tunnel,'save_token') as save,patch.object(m.vpn_tunnel,'connect') as connect:
   m.cmd_ui_action({},payload);save.assert_called_once();connect.assert_not_called()
 def test_policy_does_not_advertise_online_without_classifier(self):
  with patch.object(m.vpn_tunnel,'status',return_value={'active':True,'guard':True}),patch.object(m,'service_active',return_value=False),patch.object(p,'public',return_value={}):
   self.assertFalse(m.status_data()['active'])
 def test_host_egress_health_is_forced_through_vpn(self):
  text=(ROOT/'src/vpn_tunnel.py').read_text();self.assertIn("'--socks5-hostname','127.0.0.1:18554'",text)
 def test_unknown_ui_action_rejected(self):
  payload=base64.urlsafe_b64encode(json.dumps({'action':'profile_activate','path':'/etc/shadow'}).encode()).decode()
  with self.assertRaises(m.VPNError):m.cmd_ui_action({},payload)
 def test_policy_tun_mtu_and_tunnel_x86_crypto_defaults(self):
  cfg=p.config(p.defaults())
  tun=next(i for i in cfg['inbounds'] if i.get('tag')=='tun')
  self.assertEqual(tun['settings']['mtu'],1400)
  with tempfile.TemporaryDirectory() as d,patch.object(m.vpn_tunnel,'ROOT',Path(d)),patch.object(m.vpn_tunnel,'RUNTIME',Path(d)/'run'),patch.object(m.vpn_tunnel,'inside'),patch.object(m.vpn_tunnel.platform,'machine',return_value='x86_64'):
   m.vpn_tunnel.daemon_configs('device-'+'a'*24,'195.209.211.163')
   conn=(Path(d)/'connection.conf').read_text()
   self.assertIn('esp_proposals = aes256gcm16,chacha20poly1305',conn)
   self.assertIn('replay_window = 1024',conn)
  with tempfile.TemporaryDirectory() as d,patch.object(m.vpn_tunnel,'ROOT',Path(d)),patch.object(m.vpn_tunnel,'RUNTIME',Path(d)/'run'),patch.object(m.vpn_tunnel,'inside'),patch.object(m.vpn_tunnel.platform,'machine',return_value='riscv64'):
   m.vpn_tunnel.daemon_configs('device-'+'a'*24,'195.209.211.163')
   conn=(Path(d)/'connection.conf').read_text()
   self.assertIn('esp_proposals = chacha20poly1305',conn)
   self.assertIn('replay_window = 1024',conn)
