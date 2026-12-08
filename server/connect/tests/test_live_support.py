import importlib.util
import pathlib
import tempfile
import unittest
from unittest.mock import patch
import time

from server.connect.app import create_app
from server.live_support import broker

BASE='https://connect.test'
TOKEN='EVN1-'+'a'*43
DEVICE='a'*32


class LiveApi(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.calls=[]
        self.app=create_app({'state_dir':self.temp.name,'allowed_hosts':['connect.test']},
                            lambda req: {'ok':req['token']==TOKEN})
        self.client=self.app.test_client()
        self.csrf=self.client.get('/api/session',base_url=BASE).json['csrf']
    def post(self,data,token=None):
        with patch('server.connect.app.rpc', side_effect=lambda path,body:self.calls.append(body) or {'ttl':1800}):
            return self.client.post('/api/live/open',json=data,base_url=BASE,headers={'X-CSRF-Token':token or self.csrf})
    def test_explicit_consent_and_no_credential_forwarding(self):
        body=dict(token=TOKEN,device=DEVICE,key='',platform='android',consent=True)
        self.assertEqual(self.post(dict(body,consent=False)).status_code,400)
        self.assertEqual(self.post(dict(body,token='EVN1-'+'b'*43)).status_code,401)
        self.assertEqual(self.post(body,'wrong').status_code,403)
        self.assertFalse(self.calls)
        self.assertEqual(self.post(body).status_code,200)
        self.assertNotIn('token',self.calls[0])


class Lease(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.runtime=pathlib.Path(self.tmp.name)
        self.patch=patch.object(broker,'RUNTIME',self.runtime)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.b=broker.Broker()
        self.body=dict(op='open',platform='android',device=DEVICE,key='')
    async def test_close_replay_and_secret_isolation(self):
        first=await self.b.handle(self.body)
        self.assertEqual((await self.b.handle(self.body))['error'],'busy')
        second=await self.b.handle(dict(self.body,device='b'*32))
        self.assertEqual((await self.b.handle(dict(op='close',id=first['id'],secret=second['secret'])))['error'],'closed')
        req={k:first[k] for k in ('id','secret')}
        self.assertTrue((await self.b.handle(dict(req,op='pulse',sample={'verified':True})))['active'])
        with self.assertRaises(ValueError):
            await self.b.handle(dict(req,op='pulse',sample={'token':'oops'}))
        self.assertNotIn(first['secret'], (self.runtime/'active.json').read_text())
        self.assertTrue((await self.b.handle(dict(req,op='close')))['closed'])
        self.assertEqual((await self.b.handle(dict(req,op='pulse')))['error'],'closed')
    async def test_lost_window_and_hard_expiration(self):
        for field in ('pulse','end'):
            case=await self.b.handle(self.body)
            self.b.cases[case['id']][field]=time.monotonic()-1
            await self.b.expire()
            self.assertFalse(self.b.cases)
