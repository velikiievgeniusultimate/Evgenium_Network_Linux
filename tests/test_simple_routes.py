import contextlib,sys,tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parents[1]/'src'))
import vpn_tunnel as t
import path_ranking
class SimpleRoutes(unittest.TestCase):
 def test_manual_choice_is_validated_and_migrates_removed_route_to_auto(self):
  with tempfile.TemporaryDirectory() as directory,patch.object(t,'ROOT',Path(directory)):
   t.select_route('ee-tls');self.assertEqual(t.selected_route(),'ee-tls')
   with self.assertRaises(ValueError):t.select_route('ee-udp')
   self.assertEqual(t.selected_route(),'ee-tls')
   (t.ROOT/'selection.json').write_text('{"route":"ee-udp"}')
   self.assertEqual(t.selected_route(),'auto')
 def test_worker_retries_every_candidate_without_changing_persistent_order(self):
  with tempfile.TemporaryDirectory() as directory,contextlib.ExitStack() as stack:
   root=Path(directory);stack.enter_context(patch.object(t,'ROOT',root))
   stack.enter_context(patch.object(t,'rank_api',path_ranking))
   ids=[c['id'] for c in t.CANDIDATES]
   r=path_ranking.Ranking(root/'ranking.json',ids)
   r.build({identity:{'ok':True,'download_mbps':10-i,'upload_mbps':10-i} for i,identity in enumerate(ids)})
   original=r.path.read_bytes();attempts=[];budgets=[]
   def fail(candidate,identity,*,handshake_timeout):
    budgets.append(handshake_timeout)
    attempts.append(candidate['id'])
    if len(attempts)>=len(ids)*4:t.STOP=True
    raise RuntimeError('path_health_failed')
   for name in ['cleanup','refresh_retained_guard','setup_network','sync_device_name','stop_candidate','stage']:
    stack.enter_context(patch.object(t,name))
   stack.enter_context(patch.object(t,'enroll',return_value=('device-test','test')))
   stack.enter_context(patch.object(t,'physical_route',return_value={'dev':'evg-test-absent'}))
   stack.enter_context(patch.object(t,'start_candidate',side_effect=fail))
   stack.enter_context(patch.object(t,'inside',side_effect=RuntimeError('namespace_gone')))
   stack.enter_context(patch.object(t.time,'sleep'))
   stack.enter_context(patch.object(t.signal,'signal'))
   try:t.worker()
   finally:t.STOP=False
   self.assertEqual(attempts,ids*4)
   self.assertEqual(budgets,[7]*len(ids)+[35]*(3*len(ids)))
   self.assertEqual(r.path.read_bytes(),original)
 def test_migrate_only_retired_routes_without_losing_measurements(self):
  with tempfile.TemporaryDirectory() as directory:
   ids=[c['id'] for c in t.CANDIDATES]
   path=Path(directory)/'ranking.json'
   old=path_ranking.Ranking(path,ids+list(path_ranking.RETIRED_ROUTES))
   old.build({key:{'ok':True,'download_mbps':i+1,'upload_mbps':i+1} for i,key in enumerate(old.ids)})
   current=path_ranking.Ranking(path,ids)
   self.assertTrue(current.load());self.assertTrue(current.migrated)
   self.assertEqual(current.candidates(),ids[::-1])
   for key in ids:self.assertEqual(current.data['entries'][key],old.data['entries'][key])
   current.save();self.assertTrue(current.load());self.assertFalse(current.migrated)
   data=json.loads(path.read_text())
   data['entries']['unrecognized']={};data['order'].append('unrecognized')
   path.write_text(json.dumps(data));self.assertFalse(current.load())
 def test_transient_preflight_never_rewrites_order_or_drops_unreachable_routes(self):
  rank=path_ranking.Ranking('unused',[c['id'] for c in t.CANDIDATES]);rank.bootstrap()
  order=rank.candidates()
  with patch.object(t,'inside') as check:
   check.return_value.stdout='[null, null, "ee-evgt-ru"]'
   self.assertEqual(t.recovery_order(rank,'ru-udp'),['ee-evgt-ru','ee-tls','ee-evgt','ru-udp'])
   self.assertEqual({v[2] for v in json.loads(check.call_args.kwargs['data'])},{24571,24578,24579})
   self.assertEqual(rank.candidates(),order)
   check.return_value.stdout='[null, null]'
   self.assertEqual(t.recovery_order(rank,'ee-tls'),['ee-evgt','ee-evgt-ru','ru-udp','ee-tls'])
