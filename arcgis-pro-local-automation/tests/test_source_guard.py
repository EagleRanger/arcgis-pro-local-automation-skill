"""No sockets or native GIS: test the portable client with explicit fake RPC receipts."""
import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import bridge_client as c

class LayerSourceGuard(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.root=Path(self.t.name).resolve();self.aprx=self.root/'source.aprx';self.aprx.touch()
  self.source=str(self.root/'new'/'same.tif');self.actual=self.source;self.maps=[{'name':'map'}];self.row_override=None;self.called=[];self.params={'map_name':'map','layer_name':'rgb','visible':False}
 def rpc(self,port,cmd,params,deadline):
  self.called.append(cmd)
  if cmd=='ping':return dict(pid=123)
  if cmd=='get_project_info':return dict(path=str(self.aprx),maps=self.maps,layouts=['layout'])
  if cmd=='get_layers':
   layers=[dict(name='rgb',data_source=self.actual)]
   if self.row_override is not None:layers=self.row_override
   return dict(map='map',layer_count=len(layers),layers=layers)
  if cmd=='get_layer_info':return dict(name='rgb',data_source=self.actual)
  if cmd=='set_layer_visibility':return dict(layers=['rgb'],visible=False)
  raise AssertionError('unrequested '+cmd)
 def run_guard(self,cmd='set_layer_visibility',params=None,expected=None):
  a=['--pid','123','--port','6510','--expected-project',str(self.aprx),'--command',cmd,'--params-json',json.dumps(self.params if params is None else params), '--expected-sources-json',json.dumps(expected if expected is not None else {'map':{'rgb':self.source}})]
  if cmd not in c.READ_ONLY:a+=['--allow-write','--receipt',str(self.root/'out.jsonl')]
  with patch.object(c,'rpc',side_effect=self.rpc):return c.run(c.parser().parse_args(a))
 def test_exact_path_before_primary(self):
  code,res=self.run_guard();self.assertEqual(code,0);self.assertEqual(self.called.count('set_layer_visibility'),1);self.assertEqual(self.called.count('get_layers'),1)
 def test_same_filename_other_directory(self):
  self.actual=str(self.root/'old'/'same.tif');code,res=self.run_guard();self.assertEqual(code,3);self.assertNotIn('set_layer_visibility',self.called)
 def test_missing_or_bare_source(self):
  for v in (None,'same.tif',r'\\server\share\same.tif',r'C:relative.tif'):
   self.actual=v;self.called=[]
   r=self.root/'out.jsonl';r.unlink(missing_ok=True)
   with self.subTest(v=v):self.assertEqual(self.run_guard()[0],3);self.assertNotIn('set_layer_visibility',self.called)
 def test_duplicate_layer(self):
  self.row_override=[dict(name='rgb',data_source=self.source),dict(name='RGB',data_source=self.source)]
  self.assertEqual(self.run_guard()[0],3);self.assertNotIn('set_layer_visibility',self.called)
 def test_duplicate_map(self):
  self.maps=[{'name':'map'},{'name':'MAP'}];self.assertEqual(self.run_guard()[0],3);self.assertNotIn('set_layer_visibility',self.called)
 def test_alias_overrides_single_target(self):
  self.assertEqual(self.run_guard(params=dict(self.params,layer_names=['other']))[0],3);self.assertEqual(self.called,[])
 def test_no_second_rpc_for_primary_layer_list(self):
  self.assertEqual(self.run_guard('get_layers',{'map_name':'map'})[0],0);self.assertEqual(self.called,['ping','get_project_info','get_layers'])

 def test_invalid_explicit_source_plan(self):
  for raw in ('null','{}','{"A":{}, "A":{}}','{"map":{"x":"a","x":"b"}}'):
   with self.subTest(raw=raw),self.assertRaises(ValueError):c.parse_source_plan(raw)
 def test_unreported_frame_visibility(self):
  frames=[dict(type="MapFrame",map="map",visible=True),dict(type="MapFrame",map="unexpected")]
  with self.assertRaises(ValueError):c.check_layout({"name":"layout","elements":frames},"layout",{"map":{}})
  frames[1]["visible"]=False
  c.check_layout({"name":"layout","elements":frames},"layout",{"map":{}})

if __name__=='__main__':unittest.main()
