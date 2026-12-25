import importlib.util
import ast
import runpy
import sys
import json
import unittest
from pathlib import Path
import subprocess
import tempfile
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('selector',Path(__file__).resolve().parents[1]/'scripts/server-link/resilience/resilient-health.py')
s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
class Selection(unittest.TestCase):
 def test_retired_paths_are_never_selected_or_repaired(self):
  self.assertEqual(s.ORDER,('linkrs','gre','home','xhttpcf'))
  self.assertEqual(set(s.ORDER),set(s.PORTS))
  self.assertEqual(set(s.ORDER),set(s.UNITS))
  for old in ('tcp','hy','reality','xhttp','evgt','direct'):
   stale={old:200}
   self.assertIsNone(s.choose('gre',stale,2,200,old))
   self.assertIsNone(s.choose('gre',stale,0,200,old))
   self.assertEqual(s.choose('gre',{old:200,'linkrs':90},0,180,old),'linkrs')
   self.assertIsNone(s.stalled_transport('gre',True,stale,stale))
 def test_only_proven_backups_for_every_mode(self):
  for mode in s.ORDER:
   others=[p for p in s.ORDER if p!=mode]
   for i,expected in enumerate(others):
    streaks={p:(1 if p in others[:i] else 2) for p in others}
    self.assertEqual(s.choose(mode,streaks,2,20),expected)
   self.assertIsNone(s.choose(mode,{p:1 for p in others},2,20))
   self.assertIsNone(s.choose(mode,{p:2 for p in others},1,20))
 def test_no_flapping(self):
  self.assertIsNone(s.choose('home',{'gre':5},5,5))
  self.assertIsNone(s.choose('home',{'linkrs':90},0,179))
  self.assertIsNone(s.choose('home',{'linkrs':89},0,180))
  self.assertEqual(s.choose('home',{'linkrs':90},0,180),'linkrs')
 def test_direct_gre_preference_waits_for_stability(self):
  self.assertIsNone(s.choose('home',{'gre':89},0,180,preferred='gre'))
  self.assertEqual(s.choose('home',{'gre':90},0,180,preferred='gre'),'gre')
 def test_linkrs_priority_failover_to_gre_and_180s_failback(self):
  self.assertEqual(s.ORDER[0],'linkrs')
  self.assertIsNone(s.choose('linkrs',{'gre':1},2,20,preferred='linkrs'))
  self.assertEqual(s.choose('linkrs',{'gre':2,'xhttpcf':2},2,20,preferred='linkrs'),'gre')
  self.assertIsNone(s.choose('gre',{'linkrs':89},0,180,preferred='linkrs'))
  self.assertEqual(s.choose('gre',{'linkrs':90},0,180,preferred='linkrs'),'linkrs')
 def test_linkrs_repair_unit_mapping(self):
  self.assertEqual(s.UNITS['linkrs'],'evgenium-link-rs.service')
  self.assertEqual(s.stalled_transport('gre',True,{'linkrs':6},{'linkrs':120}),'linkrs')
 def test_repair_never_restarts_working_data(self):
  self.assertIsNone(s.stalled_transport('gre',True,{'gre':100},{'gre':150}))
 def test_repair_waits_for_repeated_failures_and_cooldown(self):
  self.assertIsNone(s.stalled_transport('gre',True,{'home':5},{'home':150}))
  self.assertIsNone(s.stalled_transport('gre',True,{'home':6},{'home':119}))
  self.assertEqual(s.stalled_transport('gre',True,{'home':6},{'home':120}),'home')
 def test_repair_can_revive_stalled_only_path(self):
  self.assertEqual(s.stalled_transport('gre',False,{'gre':6},{'gre':120}),'gre')
 def test_one_known_transport_per_attempt(self):
  self.assertEqual(s.stalled_transport('gre',True,{'linkrs':6,'home':6,'ssh':100},{'linkrs':120,'home':120,'ssh':150}),'linkrs')

class Deployment(unittest.TestCase):
 root=Path(__file__).resolve().parents[1]/'scripts/server-link'
 def test_selector_endpoints_and_dependencies_match(self):
  t=ast.parse((self.root/'gre/transport-hsvds.py').read_text())
  endpoints=next(ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id',None)=='ENDPOINTS')
  self.assertEqual(set(s.ORDER),set(endpoints))
  service=(self.root/'resilience/evgenium-resilient-link.service').read_text()
  wants={u for l in service.splitlines() if l.startswith('Wants=') for u in l[6:].split()}
  self.assertEqual(wants,set(s.UNITS.values())|{'evgenium-link-probes.service','evgenium-xhttpcf-probe.service'})
  for key,(host,port,_) in endpoints.items():
   self.assertEqual(host,s.ENDPOINTS.get(key,'127.0.0.1'))
   self.assertEqual(port,s.PORTS[key])
 def test_probe_install_ignores_retired_peers_on_both_hosts(self):
  script=self.root/'resilience/path-probes.py'
  paths={p:{'port':s.PORTS[p],'key':'test','ip':'192.0.2.2','listen':12345,'public_key':'test'} for p in s.ORDER}
  paths.update({p:{} for p in ['hy','tcp','xhttp','evgt','reality']})
  with tempfile.TemporaryDirectory() as td:
   file=Path(td)/'probes.json'
   for side in ['client','server']:
    file.write_text(json.dumps(dict(paths=paths,side=side,wg='wg',interface='test',peer_key='test',peer_ip='192.0.2.1')))
    with patch.object(sys,'argv',[str(script),str(file)]),patch.object(subprocess,'run',return_value=subprocess.CompletedProcess([],0,'')) as run:
     runpy.run_path(str(script))
    commands=[call.args[0] for call in run.call_args_list]
    if side=='client':
     self.assertEqual([x[-1] for x in commands if x[:3]==['ip','netns','add']],['evg-probe-'+p for p in s.ORDER])
    else:
     self.assertEqual([x[-1].strip('"') for x in commands if x[:2]==['nft','insert']],['evgenium-probe-'+p for p in s.ORDER])
 def test_obsolete_manual_routes_fail_before_any_system_change(self):
  script=self.root/'gre/transport-hsvds.py'
  for old in ('tcp','hy','evgt','xhttp','reality','direct','unknown'):
   with patch.object(sys,'argv',[str(script),old]),patch.object(subprocess,'run') as run:
    with self.assertRaisesRegex(SystemExit,'Invalid transport'):
     runpy.run_path(str(script))
    run.assert_not_called()

class ProbeDiagnostics(unittest.TestCase):
 def test_probe_reports_exit_reason_and_wall_time_without_raw_output(self):
  for code,reason in ((0,'reply'),(1,'no_reply'),(124,'process_timeout'),(2,'probe_error'),(-9,'probe_error')):
   with self.subTest(code=code), patch.object(s,'command',return_value=subprocess.CompletedProcess([],code,'sensitive-output','sensitive-error')) as command, patch.object(s.time,'monotonic',side_effect=(10,10.031)):
    result=s.ping('evg-link')
   self.assertEqual(result,{'ok':code==0,'ms':31.0,'exit':code,'reason':reason})
   self.assertNotIn('sensitive',str(result))
   command.assert_called_once_with(['ip','netns','exec','evg-link','ping','-n','-c','1','-W','1','10.203.81.1'],2)
 def test_main_probe_evidence_is_logged_independently_of_path_probe(self):
  main={'ok':False,'ms':1004.0,'exit':1,'reason':'no_reply'}
  independent={'ok':True,'ms':31.0,'exit':0,'reason':'reply'}
  rows=[]
  def record(row):
   rows.append(row);s.STOP=True
  def command(argv,timeout=3):
   self.assertEqual(argv,['ip','netns','exec','evg-link','wg','show','evg-wg','endpoints'])
   return subprocess.CompletedProcess(argv,0,'public-key\t10.203.119.1:24547\n','')
  with tempfile.TemporaryDirectory() as tmp:
   base=Path(tmp);(base/'mode').write_text('gre');(base/'preferred-mode').write_text('gre')
   # The daemon intentionally holds its lock for process lifetime; retain and
   # explicitly close that descriptor in this bounded one-iteration test.
   path_open=Path.open
   with (base/'resilient-health.lock').open('w') as lock:
    def open_path(path,*args,**kwargs):
     return lock if path.name=='resilient-health.lock' else path_open(path,*args,**kwargs)
    with patch.object(Path,'open',new=open_path),patch.object(s,'BASE',base),patch.object(s,'STOP',False),patch.object(s.signal,'signal'),patch.object(s,'append',side_effect=record),patch.object(s,'command',side_effect=command),patch.object(s,'ping',side_effect=lambda ns,*args:dict(main if ns=='evg-link' else independent)):
     s.main()
   self.assertEqual(rows[0]['main_probe'],main)
   self.assertEqual(rows[0]['paths']['gre'],independent)
   self.assertFalse(rows[0]['inner_ok'])
   self.assertEqual(rows[0]['failures'],1)
   self.assertNotIn('action',rows[0])
 def test_linkrs_endpoint_matches_and_restarts_linkrs_unit_on_stall(self):
  ok={'ok':True,'ms':25.0,'exit':0,'reason':'reply'}
  down={'ok':False,'ms':1001.0,'exit':1,'reason':'no_reply'}
  rows=[]
  commands=[]
  def record(row):
   rows.append(row)
   if len(rows)>=6:s.STOP=True
  def command(argv,timeout=3):
   commands.append(argv)
   if argv[:3]==['ip','netns','exec']:
    return subprocess.CompletedProcess(argv,0,'public-key\t10.203.119.1:24547\n','')
   return subprocess.CompletedProcess(argv,0,'','')
  with tempfile.TemporaryDirectory() as tmp:
   base=Path(tmp);(base/'mode').write_text('gre');(base/'preferred-mode').write_text('linkrs')
   path_open=Path.open
   with (base/'resilient-health.lock').open('w') as lock:
    def open_path(path,*args,**kwargs):
     return lock if path.name=='resilient-health.lock' else path_open(path,*args,**kwargs)
    with patch.object(Path,'open',new=open_path),patch.object(s,'BASE',base),patch.object(s,'STOP',False),patch.object(s.signal,'signal'),patch.object(s.time,'sleep'),patch.object(s,'append',side_effect=record),patch.object(s,'command',side_effect=command),patch.object(s,'ping',side_effect=lambda ns,*args:dict(down if ns=='evg-probe-linkrs' else ok)):
     s.main()
   self.assertEqual(rows[-1]['transport_repair']['path'],'linkrs')
   self.assertIn(['systemctl','restart','evgenium-link-rs.service'],commands)
   (base/'mode').write_text('linkrs')
   rows.clear();commands.clear()
   def record_one(row):
    rows.append(row);s.STOP=True
   def command_linkrs(argv,timeout=3):
    if argv[:3]==['ip','netns','exec']:
     return subprocess.CompletedProcess(argv,0,'public-key\t10.203.120.1:24547\n','')
    return subprocess.CompletedProcess(argv,0,'','')
   with (base/'resilient-health.lock').open('w') as lock:
    def open_path2(path,*args,**kwargs):
     return lock if path.name=='resilient-health.lock' else path_open(path,*args,**kwargs)
    with patch.object(Path,'open',new=open_path2),patch.object(s,'BASE',base),patch.object(s,'STOP',False),patch.object(s.signal,'signal'),patch.object(s.time,'sleep'),patch.object(s,'append',side_effect=record_one),patch.object(s,'command',side_effect=command_linkrs),patch.object(s,'ping',side_effect=lambda ns,*args:dict(ok)):
     s.main()
   self.assertTrue(rows[0]['endpoint_matches_mode'])
   self.assertEqual(rows[0]['actual_endpoint'],'10.203.120.1:24547')
   self.assertEqual(rows[0]['failures'],0)
if __name__=='__main__':unittest.main()
