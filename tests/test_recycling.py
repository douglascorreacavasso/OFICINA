
import unittest,tempfile,hashlib
from pathlib import Path
from oficina import recycling as R
class Test(unittest.TestCase):
 def setUp(self):self.g={k:True for k in R.GATES}
 def ev(self,scenario='nominal',**kw):return R.evaluate('fdm',self.g,R.telemetry_fixture(scenario),**kw)
 def test_models(self):self.assertEqual(len(R.MODELS),4)
 def test_flow(self):
  for k in R.MODELS:
   m=R.model(k);self.assertTrue(all(a['output']==b['input'] for a,b in zip(m['stages'],m['stages'][1:])))
 def test_metadata(self):
  for k in R.MODELS:
   for a in R.model(k)['stages']:self.assertIsNone(a['actual_part_number']);self.assertIsNone(a['actual_quantity']);self.assertFalse(a['fabricable']);self.assertIn(a['source'],R.SOURCE)
 def test_proxy_inventory(self):
  for k in R.MODELS:self.assertEqual(len(R.proxy(k).pieces),len(R.model(k)['stages']))
 def test_nominal(self):self.assertEqual(self.ev()['state'],'virtual_fixture_consistent')
 def test_missing(self):self.assertEqual(self.ev('missing')['state'],'virtual_hold_quality')
 def test_outside(self):self.assertEqual(self.ev('outside')['telemetry']['outside'],1)
 def test_uncertain(self):self.assertEqual(self.ev('uncertain')['telemetry']['uncertain'],1)
 def test_unknown(self):self.assertEqual(self.ev(material='unknown')['state'],'virtual_hold_documentation')
 def test_mixed(self):self.assertEqual(self.ev(material='mixed')['state'],'virtual_hold_documentation')
 def test_guard(self):self.g['protecao_enclausurada']=None;self.assertEqual(self.ev()['state'],'virtual_hold_documentation')
 def test_stop(self):self.assertEqual(self.ev(emergency=True)['state'],'virtual_stop_latched')
 def test_latch(self):r=self.ev(latched=True);self.assertEqual(r['state'],'virtual_stop_latched');self.assertFalse(r['automatic_restart'])
 def test_no_commands(self):
  for k in R.MODELS:
   r=R.evaluate(k,self.g,None if k=='precious' else R.telemetry_fixture())
   self.assertEqual(r['commands'],0);self.assertFalse(r['hardware']);self.assertFalse(r['fabrication']);self.assertFalse(r['physical_validation'])
 def test_precious_separate(self):
  self.assertFalse(R.evaluate('precious',self.g,None)['telemetry']['applicable'])
  self.assertRaises(ValueError,R.evaluate,'precious',self.g,R.telemetry_fixture())
 def test_real(self):
  t=R.telemetry_fixture();t[0]['kind']='measured';self.assertRaises(ValueError,R.evaluate,'fdm',self.g,t)
 def test_duplicate(self):
  t=R.telemetry_fixture();t[1]['time_index']=0;self.assertRaises(ValueError,R.evaluate,'fdm',self.g,t)
 def test_gap(self):
  t=R.telemetry_fixture();del t[2];self.assertEqual(R.evaluate('fdm',self.g,t)['telemetry']['missing'],1)
 def test_invalid_gate(self):self.g['guard']=True;self.assertRaises(ValueError,self.ev)
 def test_obj(self):
  with tempfile.TemporaryDirectory() as d:
   for k in R.MODELS:
    p=Path(d)/(k+'.obj');r=R.export_proxy(k,p);text=p.read_text(encoding='utf-8');self.assertIn('unscaled_proxy',text);self.assertEqual(text.count('\no '),len(R.model(k)['stages']));self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),r['sha256']);self.assertRaises(FileExistsError,R.export_proxy,k,p)
if __name__=='__main__':unittest.main()
