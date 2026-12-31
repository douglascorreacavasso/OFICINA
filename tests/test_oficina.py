import unittest,dataclasses,tempfile,pathlib,json
from oficina.project import fixture,validate,from_payload
from oficina.cad_adapter import analyze_geometry,export_obj
from oficina.circuit_adapter import check
from oficina.firmware_builder import simulate
from oficina.simulation import run
from oficina.report import save_project,load_project,export_report
from oficina.catalog import appliances,robot_references,mechanisms
from oficina.chips import catalog,sketch,preview,compile_receipt,export_sketch,export_receipt
class Tests(unittest.TestCase):
    def setUp(self):self.p=fixture()
    def test_virtual(self):self.assertEqual(run(self.p)['state'],'virtual_documentation_consistent')
    def test_no_mutation(self):
        sha=self.p.sha();run(self.p);self.assertEqual(self.p.sha(),sha)
    def test_actual_reuse(self):
        r=analyze_geometry(self.p);self.assertEqual(r['geometry']['scope'],'static_aabb_only');self.assertTrue(r['documented_tolerances']['todos_dentro']);self.assertTrue(r['inventory']['consistente'])
    def test_overlap(self):
        x=self.p.pieces[1];parts=(self.p.pieces[0],dataclasses.replace(x,position=(10,10,1)),self.p.pieces[2]);r=run(dataclasses.replace(self.p,pieces=parts));self.assertEqual(r['state'],'requires_review');self.assertFalse(r['geometry']['geometry']['findings'][0]['confirmed_mesh_collision'])
    def test_touch(self):self.assertEqual(analyze_geometry(self.p)['geometry']['findings'],[])
    def test_bad_dimension(self):
        with self.assertRaises(ValueError):validate(dataclasses.replace(self.p,pieces=(dataclasses.replace(self.p.pieces[0],size=(1,0,1)),*self.p.pieces[1:])))
    def test_bool_dimension(self):
        with self.assertRaises(ValueError):validate(dataclasses.replace(self.p,pieces=(dataclasses.replace(self.p.pieces[0],size=(True,2,3)),*self.p.pieces[1:])))
    def test_duplicate(self):
        with self.assertRaises(ValueError):validate(dataclasses.replace(self.p,pieces=(self.p.pieces[0],self.p.pieces[0])))
    def test_bom_gap(self):
        with self.assertRaises(ValueError):validate(dataclasses.replace(self.p,bom=self.p.bom[:-1]))
    def test_inventory_missing(self):
        r=run(dataclasses.replace(self.p,inventory=self.p.inventory[:-1]));self.assertEqual(r['state'],'requires_review');self.assertEqual(r['geometry']['inventory']['faltam_total'],1)
    def test_tolerance_outside(self):
        q={**self.p.measurements[0],'medido_mm':105};r=run(dataclasses.replace(self.p,measurements=(q,)));self.assertEqual(r['geometry']['documented_tolerances']['resumo']['fora'],1)
    def test_tolerance_indeterminate(self):
        q={**self.p.measurements[0],'medido_mm':100.5,'incerteza_mm':.1};r=run(dataclasses.replace(self.p,measurements=(q,)));self.assertEqual(r['geometry']['documented_tolerances']['resumo']['indeterminado'],1)
    def test_series(self):
        r=check(self.p);self.assertEqual(r['equivalent_ohm_math_only'],3000);self.assertAlmostEqual(sum(r['normalized_fractions'].values()),1);self.assertNotIn('current',r)
    def test_netlist_unit(self):
        q={**self.p.components[0],'unidade':'F'};r=run(dataclasses.replace(self.p,components=(q,self.p.components[1])));self.assertEqual(r['state'],'requires_review')
    def test_netlist_duplicate(self):
        r=check(dataclasses.replace(self.p,components=(self.p.components[0],self.p.components[0])));self.assertFalse(r['documentary']['consistente'])
    def test_non_resistive(self):
        c={'ref':'C1','tipo':'C','valor':1e-6,'unidade':'F','terminais':['b','c']};r=check(dataclasses.replace(self.p,components=(self.p.components[0],c)));self.assertIn('no simulation',r['ideal'])
    def test_netlist_branch(self):
        c={'ref':'R3','tipo':'R','valor':100,'unidade':'ohm','terminais':['b','d']};r=check(dataclasses.replace(self.p,components=(*self.p.components,c)));self.assertIn('not_simple_series',r['ideal'])
    def test_state(self):self.assertEqual(simulate(self.p.firmware,['revisar','arquivar'])['final'],'arquivado')
    def test_state_invalid_event(self):
        with self.assertRaises(ValueError):simulate(self.p.firmware,['upload'])
    def test_no_hardware_target(self):
        with self.assertRaises(ValueError):simulate({**self.p.firmware,'target':'arduino'},[])
    def test_state_sequence(self):self.assertFalse(simulate(self.p.firmware,['arquivar'])['trace'][0]['accepted'])
    def test_source_refusal(self):
        with self.assertRaises(ValueError):validate(dataclasses.replace(self.p,source='real'))
    def test_obj(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'virt.obj';export_obj(self.p,p);lines=p.read_text(encoding='utf8').splitlines();self.assertEqual(sum(x.startswith('v ') for x in lines),24);self.assertEqual(sum(x.startswith('f ') for x in lines),18)
    def test_project_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'virt.json';save_project(self.p,p);self.assertEqual(load_project(p).sha(),self.p.sha());r=pathlib.Path(d)/'r.json';export_report(run(self.p),r);self.assertEqual(json.loads(r.read_text(encoding='utf8'))['project_sha256'],self.p.sha())
    def test_appliances(self):self.assertEqual(len(appliances()),8);self.assertTrue(all(x['sources'] and not x['build_ready'] and not x['certified'] for x in appliances()))
    def test_robot_references(self):
        rows=robot_references();self.assertEqual(len(rows),8);self.assertEqual(sum(x['mesh_count'] for x in rows),187);self.assertTrue(all(not x['assets_copied'] and not x['physical_build_allowed'] for x in rows));self.assertEqual(len({x['project_id'] for x in rows}),8)
    def test_mechanisms(self):self.assertTrue(all(not x['physical_design'] for x in mechanisms()))
    def test_chip_catalog(self):
        self.assertEqual(len(catalog()),5);self.assertTrue(all(not x['upload'] and not x['compiled'] for x in catalog()))
    def test_chip_preview(self):
        s=sketch('Arduino UNO R3',4);self.assertEqual(preview(s,6)['states'],[1,2,3,0,1,2]);self.assertNotIn('digitalWrite',s['code']);self.assertNotIn('pinMode',s['code'])
    def test_chip_unsupported(self):
        with self.assertRaises(ValueError):sketch('ATmega328P avulso')
    def test_chip_compile_blocked(self):
        s=sketch('Arduino UNO R3');r=compile_receipt(s);self.assertFalse(r['compiled']);self.assertFalse(r['upload']);self.assertEqual(r['status'],'blocked_no_pinned_toolchain')
    def test_chip_source_tamper(self):
        s=sketch('Arduino UNO R3');s['code']+='anything'
        with self.assertRaises(ValueError):compile_receipt(s)
    def test_chip_bad_limit(self):
        with self.assertRaises(ValueError):sketch('Arduino UNO R3',0)
    def test_chip_family(self):
        for b in ('Arduino UNO R3','Arduino Nano Every','Arduino UNO R4 WiFi'):
            self.assertFalse(compile_receipt(sketch(b))['compiled'])

    def test_chip_export(self):
        s=sketch('Arduino UNO R3')
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);a=p/'a.ino';r=p/'r.json';self.assertEqual(export_sketch(s,a),s['sha256']);self.assertEqual(a.read_text(encoding='utf8'),s['code']);export_receipt(compile_receipt(s),r);self.assertFalse(json.loads(r.read_text(encoding='utf8'))['compiled'])

    def test_cad_document_link(self):
        part=dataclasses.replace(self.p.pieces[0],size=(105,60,5));r=run(dataclasses.replace(self.p,pieces=(part,*self.p.pieces[1:])));self.assertEqual(r['geometry']['dimension_links'][0]['state'],'declared_nominal_differs_from_virtual_geometry');self.assertEqual(r['state'],'requires_review')

    def test_reverse_fixture(self):
        from oficina.reverse_model import fixture_reverse,validate
        r=validate(fixture_reverse());self.assertFalse(r.photo_refs);self.assertEqual(r.scale_state,'unscaled');self.assertEqual(len(r.regions),8)
    def test_reverse_select_note(self):
        from oficina.reverse_model import fixture_reverse,command
        study=fixture_reverse();sha=study.sha();s,id,_=command(study,None,'selecione dobradica_interna');s,id,_=command(s,id,'anote: região oculta');self.assertEqual(s.corrections[0]['before_sha'],sha);self.assertEqual(s.regions[3].state,'unknown');self.assertEqual(study.sha(),sha)
    def test_reverse_observed_refusal(self):
        from oficina.reverse_model import fixture_reverse,validate
        s=fixture_reverse();regions=(dataclasses.replace(s.regions[0],state='observed'),*s.regions[1:])
        with self.assertRaises(ValueError):validate(dataclasses.replace(s,regions=regions))
    def test_reverse_arbitrary_refusal(self):
        from oficina.reverse_model import fixture_reverse,command
        with self.assertRaises(ValueError):command(fixture_reverse(),'volume_a','execute qualquer comando')
    def test_reverse_export(self):
        from oficina.reverse_model import fixture_reverse,export,export_annotation
        s=fixture_reverse()
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);r=export(s,p/'r.obj','retrofit');f=export(s,p/'f.obj','full');self.assertEqual(len(r['regions']),6);self.assertEqual(len(f['regions']),8);self.assertFalse(r['fabrication_allowed']);self.assertIn('unscaled_proxy',(p/'r.obj').read_text(encoding='utf8'));self.assertNotEqual(r['file_sha256'],f['file_sha256']);export_annotation(s,p/'n.json');self.assertEqual(json.loads((p/'n.json').read_text(encoding='utf8'))['sha256'],s.sha())
