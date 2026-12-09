import base64,contextlib,importlib.util,io,json,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).parents[1]
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=module('cli',ROOT/'src/vpnctl.py');gui=module('gui_bridge',ROOT/'src/evgenium_gui.py')
class GuiCliIntegrationTests(unittest.TestCase):
 def test_real_gui_encoder_is_accepted_by_privileged_decoder(self):
  for action,method in [('connect','connect'),('repair','connect'),('disconnect','disconnect')]:
   with self.subTest(action=action),patch.object(m.vpn_tunnel,method) as called:
    payload=gui.encode_ui_payload({'action':action})
    with patch.object(m.sys,'stdin',io.StringIO(payload)):m.cmd_ui_action({},'-')
    called.assert_called_once()
 def test_gui_unicode_rule_and_switch_survive_wire_format(self):
  for value in [{'action':'add','category':'networks','value':'пример.рф'}, {'action':'base','category':'dns','value':'stub','enabled':False}]:
   with patch.object(m.policy,'change') as called:
    m.cmd_ui_action({},gui.encode_ui_payload(value))
    self.assertEqual(called.call_args.args[2],value['value'])
    self.assertEqual(called.call_args.args[3],value.get('enabled'))
 def test_cli_failure_is_nonzero_and_explains_how_to_recover(self):
  state={'active':False,'guard':True,'policy':m.policy.defaults(),'tunnel':{'phase':'failed','progress':0,'message':'DNS failed','error_code':'system_dns_failed'}}
  out=io.StringIO()
  with patch.object(m,'status_data',return_value=state),contextlib.redirect_stdout(out):code=m.terminal_wait()
  self.assertEqual(code,1);self.assertIn('system_dns_failed',out.getvalue());self.assertIn('vpn repair',out.getvalue());self.assertIn('ЗАБЛОКИРОВАНО',out.getvalue())
 def test_cli_success_requires_vpn_only_ip_probe(self):
  import subprocess
  state={'active':True,'guard':True,'policy':m.policy.defaults(),'tunnel':{'phase':'connected','progress':100,'message':'Connected'}}
  with patch.object(m,'status_data',return_value=state),patch.object(m,'run',return_value=subprocess.CompletedProcess([],0,'38.180.164.67','')) as run,contextlib.redirect_stdout(io.StringIO()):
   self.assertEqual(m.terminal_wait(),0)
  self.assertIn('--socks5-hostname',run.call_args.args[0]);self.assertIn('127.0.0.1:18554',run.call_args.args[0])

 def test_billing_refresh_ui_action_and_bridge_state(self):
  billing={'available':True,'tariff':'standard','tariff_label':'Стандартный','access_enabled':True,'vpn_allowed':True,'status':'grace_unpaid','unpaid_notice':True,'unpaid_text':'Текущий месяц не оплачен','remaining_days':0,'paid_until':'2026-12-08','grace_until':'2027-01-08','calendar':{'year':2026,'month':12,'days':[{'date':'2026-12-09','state':'grace'}]}}
  out=io.StringIO()
  with patch.object(m.vpn_tunnel,'billing_status',return_value=billing) as bs,contextlib.redirect_stdout(out):
   m.cmd_ui_action({},gui.encode_ui_payload({'action':'billing-refresh'}))
  bs.assert_called_once_with(refresh=True)
  self.assertEqual(json.loads(out.getvalue())['status'],'grace_unpaid')
  with patch.object(m.vpn_tunnel,'billing_status',side_effect=ValueError('Сначала подтвердите токен клиента.')):
   with self.assertRaises(m.VPNError):
    m.cmd_ui_action({},gui.encode_ui_payload({'action':'billing-refresh'}))

  handler=gui.Handler.__new__(gui.Handler)
  handler.path='/api/action'
  handler.headers={'X-Evgenium-Token':'t','Content-Length':'28'}
  handler.rfile=io.BytesIO(b'{"action":"billing-refresh"}')
  handler.server=type('Srv',(),{'token':'t','public_port':type('PP',(),{'status':lambda self:'195.209.211.163:32001','close':lambda self:None})()})()
  sent=[]
  handler._json=lambda payload,status=200:sent.append((status,payload))
  with patch.object(gui,'run_vpn',return_value='{}'),patch.object(gui,'run_vpn_json',return_value={'active':False,'billing':billing}):
   handler.do_POST()
  self.assertEqual(sent[0][0],200)
  self.assertEqual(sent[0][1]['state']['billing']['status'],'grace_unpaid')
  self.assertEqual(sent[0][1]['state']['public_port'],'195.209.211.163:32001')

 def test_terminal_status_and_billing_command_formatting(self):
  base={'active':False,'guard':False,'policy':m.policy.defaults(),'tunnel':{'phase':'off','progress':0,'message':'','has_token':True}}
  out_empty=io.StringIO()
  with contextlib.redirect_stdout(out_empty):
   m.terminal_status({**base,'billing':{}})
  self.assertNotIn('Тариф:',out_empty.getvalue())

  for billing,expected in [
   ({'available':True,'tariff':'infinite','tariff_label':'Бесконечный','access_enabled':True,'vpn_allowed':True,'remaining_days':None},('Бесконечный','∞')),
   ({'available':True,'tariff':'standard','tariff_label':'Стандартный','access_enabled':True,'vpn_allowed':True,'status':'grace_unpaid','unpaid_notice':True,'unpaid_text':'Текущий месяц не оплачен','remaining_days':0},('Стандартный','Текущий месяц не оплачен')),
   ({'available':True,'tariff':'standard','tariff_label':'Стандартный','access_enabled':False,'vpn_allowed':False,'status':'disabled_by_admin','remaining_days':5},('ДОСТУП ОТКЛЮЧЁН',)),
   ({'available':True,'tariff':'custom','tariff_label':'Нестандартный','access_enabled':True,'vpn_allowed':False,'status':'suspended_calendar','remaining_days':0},('ДОСТУП ОТКЛЮЧЁН',)),
  ]:
   out=io.StringIO()
   with contextlib.redirect_stdout(out):
    m.terminal_status({**base,'billing':billing})
   for needle in expected:
    self.assertIn(needle,out.getvalue())

  self.assertFalse(m.operation_requires_lock(type('A',(),{'cmd':'billing','refresh':False})()))
  self.assertTrue(m.operation_requires_lock(type('A',(),{'cmd':'billing','refresh':True})()))
  self.assertTrue(m.operation_requires_lock(type('A',(),{'cmd':'ui','ui_cmd':'action'})()))

  sample={'available':True,'tariff':'standard','tariff_label':'Стандартный','access_enabled':True,'vpn_allowed':True,'status':'grace_unpaid','unpaid_notice':True,'unpaid_text':'Текущий месяц не оплачен','remaining_days':0,'paid_until':'2026-12-08','grace_until':'2027-01-08','next_payment_date':'2026-12-09','stale':True,'sync_error':'unavailable','calendar':{'year':2026,'month':12,'days':[{'date':'2026-12-01','state':'paid'},{'date':'2026-12-09','state':'grace'}]}}
  out_json=io.StringIO()
  with patch.object(m,'ensure_root'),patch.object(m,'load_settings',return_value={}),patch.object(m,'operation_guard',return_value=contextlib.nullcontext()),patch.object(m.vpn_tunnel,'select_installed_layout'),patch.object(m.vpn_tunnel,'billing_status',return_value=sample) as bs,contextlib.redirect_stdout(out_json):
   self.assertEqual(m.main(['billing','--json']),0)
  bs.assert_called_once_with(refresh=False)
  self.assertEqual(json.loads(out_json.getvalue())['tariff'],'standard')

  out_human=io.StringIO()
  with patch.object(m,'ensure_root'),patch.object(m,'load_settings',return_value={}),patch.object(m,'operation_guard',return_value=contextlib.nullcontext()),patch.object(m.vpn_tunnel,'select_installed_layout'),patch.object(m.vpn_tunnel,'billing_status',return_value=sample) as bs,contextlib.redirect_stdout(out_human):
   self.assertEqual(m.main(['billing','--refresh']),0)
  bs.assert_called_once_with(refresh=True)
  text=out_human.getvalue()
  self.assertIn('Стандартный',text)
  self.assertIn('Текущий месяц не оплачен',text)
  self.assertIn('2026-12-08',text)
  self.assertIn('2027-01-08',text)
  self.assertIn('unavailable',text)

 def test_terminal_billing_guards_against_malformed_calendar(self):
  base={'available':True,'tariff':'standard','tariff_label':'Стандартный','access_enabled':True,'vpn_allowed':True,'remaining_days':5}
  for cal in (['bad'], 'bad', {'year':2026,'month':12,'days':['bad']}, {'year':2026,'month':12,'days':'bad'}, {'year':'bad','month':12,'days':[{'date':'2026-12-01','state':'paid'}]}, {'year':2026,'month':'bad','days':[{'date':'2026-12-01','state':'paid'}]}, {'year':0,'month':12,'days':[{'date':'2026-12-01','state':'paid'}]}, {'year':2026,'month':13,'days':[{'date':'2026-12-01','state':'paid'}]}, {'year':True,'month':12,'days':[{'date':'2026-12-01','state':'paid'}]}, {'year':10000,'month':1,'days':[{'date':'2026-12-01','state':'paid'}]}):
   out=io.StringIO()
   with contextlib.redirect_stdout(out):
    m.terminal_billing({**base,'calendar':cal})
   self.assertIn('Тариф: Стандартный',out.getvalue())
   self.assertNotIn('Календарь',out.getvalue())

  mixed={'year':2026,'month':12,'days':['bad',{'date':'2026-12-01','state':'paid'},{'date':'2026-12-02','state':['unhashable']}]}
  out_mixed=io.StringIO()
  with contextlib.redirect_stdout(out_mixed):
   m.terminal_billing({**base,'calendar':mixed})
  self.assertIn('Календарь 2026-12: всего 2 дн.',out_mixed.getvalue())

  out_err=io.StringIO()
  with contextlib.redirect_stdout(out_err):
   m.terminal_billing({'available':False,'cached':False,'stale':True,'sync_error':'request_rejected'})
  self.assertIn('request_rejected',out_err.getvalue())

 def test_move_idle_layout_preserves_legacy_061_panic_restart_always(self):
  vt=m.vpn_tunnel
  orig_current=vt.CURRENT
  orig_layout=vt.LAYOUT
  self.addCleanup(vt.use_layout,orig_layout)

  def fake_command(args,check=True):
   if args[:2]==['systemctl','show']:
    return subprocess.CompletedProcess(args,0,'inactive\n','')
   if args[:2]==['nft','-j']:
    return subprocess.CompletedProcess(args,0,'{"nftables":[]}','')
   return subprocess.CompletedProcess(args,0,'','')

  for panic_mode in (True,False):
   with self.subTest(panic_mode=panic_mode),tempfile.TemporaryDirectory() as td:
    root=Path(td)
    unit_dir=root/'systemd'
    unit_dir.mkdir()
    tx_file=root/'tunnel-layout-transition'
    src_layout=vt.LEGACY._replace(
     root=root/'legacy-etc',
     runtime=root/'legacy-run',
     state=root/'legacy-state.json',
     namespace='test-evn-sf',
     host='test-evn-sf-h',
    )
    dst_layout=orig_current._replace(
     root=root/'current-etc',
     runtime=root/'current-run',
     state=root/'current-state.json',
     namespace='test-evn-vpn',
     host='test-evn-vpn-h',
    )
    src_layout.root.mkdir()
    src_layout.runtime.mkdir()
    src_layout.state.write_text('{}')

    with patch.object(vt,'UNIT_DIR',unit_dir), \
         patch.object(vt,'LAYOUT_TRANSACTION',tx_file), \
         patch.object(vt,'LEGACY',src_layout), \
         patch.object(vt,'CURRENT',dst_layout), \
         patch.object(vt,'command',side_effect=fake_command), \
         patch.object(vt.shutil,'which',return_value='/usr/bin/nft'):
     vt.use_layout(src_layout)
     legacy_061=(
      vt.unit_text(src_layout,'unit',panic=panic_mode)
      .replace('MemoryMax=512M','MemoryMax=256M')
     )
     (unit_dir/src_layout.unit).write_bytes(legacy_061.encode())
     (unit_dir/src_layout.recovery).write_bytes(vt.unit_text(src_layout,'recovery').encode())
     self.assertTrue(vt.known_unit(src_layout,'unit',legacy_061.encode()))

     moved=vt.move_idle_layout(src_layout,dst_layout)
     self.assertTrue(moved)
     self.assertFalse((unit_dir/src_layout.unit).exists())
     self.assertTrue((unit_dir/dst_layout.unit).exists())
     migrated=(unit_dir/dst_layout.unit).read_text()
     self.assertIn('MemoryMax=512M',migrated)
     self.assertTrue(vt.known_unit(dst_layout,'unit',migrated.encode()))
     if panic_mode:
      self.assertIn('Restart=always',migrated)
      self.assertIn('StartLimitIntervalSec=0',migrated)
      self.assertIn('RestartSec=5',migrated)
      self.assertIn('WantedBy=multi-user.target',migrated)
     else:
      self.assertIn('Restart=on-failure',migrated)
      self.assertNotIn('Restart=always',migrated)
