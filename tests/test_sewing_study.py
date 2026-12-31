import unittest,copy
from oficina.sewing_study import SOURCES,PARTS,PHASES,inventory,anatomy_record,study,trace
from oficina import anatomia_industrial as a
from oficina.catalog import appliances,robot_references
class Sewing(unittest.TestCase):
 def test_catalog_eighth(self):
  x=appliances();self.assertEqual(len(x),8);self.assertEqual(x[-1]['id'],'maquina-costura');self.assertFalse(x[-1]['certified'])
 def test_original_seven(self):self.assertEqual([x['id'] for x in appliances()[:7]],['luminaria','sanduicheira','waffleira','ventilador-portatil','ventilador-mesa','ventilador-teto','radio'])
 def test_robots_unchanged(self):self.assertEqual(len(robot_references()),8);self.assertEqual(sum(x['mesh_count'] for x in robot_references()),187)
 def test_provenance(self):
  rows=inventory();self.assertEqual(len(rows),26);self.assertEqual(len({r['id'] for r in rows}),26)
  self.assertTrue(all(r['source_id'] in SOURCES and r['evidence']==SOURCES[r['source_id']]['url'] for r in rows))
 def test_no_manufacturing_data(self):
  self.assertTrue(all(r['count'] is None and r['material'] is None and r['part_number'] is None and r['dimensions'] is None and not r['model_specific_verified'] for r in inventory()))
 def test_sources_scope(self):
  self.assertTrue(all(x['jurisdiction'] and x['rights'] and x['scope'] for x in SOURCES.values()))
  self.assertIn('direitos reservados',SOURCES['arduino-hold']['rights']);self.assertIn('CC BY 4.0',SOURCES['open-education']['rights'])
 def test_native_tree(self):
  r=anatomy_record();self.assertEqual(a.validate(r),r);self.assertEqual(len([n for n in r['nodes'] if n['kind']=='part']),26)
  self.assertTrue(all(n['geometry'] is None and n['material']=='unknown' for n in r['nodes']));self.assertEqual(r['inventory'],[])
 def test_native_inspect_not_physical(self):
  x=a.inspect(anatomy_record());self.assertFalse(x['manufacturing_allowed']);self.assertFalse(x['physical_observation']);self.assertFalse(x['assembly_fit_verified']);self.assertEqual(x['confirmed_fixture_part_counts'],{})
 def test_sequence_valid(self):
  x=trace([k for k,_ in PHASES]);self.assertEqual(x['cycles'],1);self.assertEqual(x['state'],'sequence_documented');self.assertFalse(x['kinematics_validated'])
 def test_sequence_two(self):self.assertEqual(trace([k for k,_ in PHASES]*2)['cycles'],2)
 def test_incomplete(self):self.assertEqual(trace([PHASES[0][0]])['state'],'incomplete')
 def test_reject_out_of_order(self):
  x=trace(['agulha-desce','avanco']);self.assertEqual(x['state'],'requires_review');self.assertTrue(x['events'][-1]['state_unchanged']);self.assertEqual(x['next'],'agulha-inicia-subida');self.assertEqual(x['cycles'],0)
 def test_wrong_event_holds(self):self.assertEqual(trace(['motor-ligar'])['state'],'requires_review')
 def test_reject_non_text_and_budget(self):
  with self.assertRaises(ValueError):trace([42])
  with self.assertRaises(ValueError):trace(['agulha-desce']*81)
 def test_reproducible(self):self.assertEqual(study(),study())
 def test_copy_isolated(self):
  first=study();first['sources']['stitch']['url']='changed';self.assertNotEqual(study()['sources']['stitch']['url'],'changed')
if __name__=='__main__':unittest.main()
