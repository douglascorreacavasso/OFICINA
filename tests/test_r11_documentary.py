import unittest,dataclasses,tempfile,copy
from pathlib import Path
from oficina.project import fixture,validate
from oficina.simulation import run,verify_report,receipt_hash
from oficina.report import export_report
from oficina.local_checks import boxes,tolerances,inventory,passive
class R11(unittest.TestCase):
    def test_coverage_not_certified(self):
        p=fixture();r=run(p);d=r["geometry"]["dimension_coverage"]
        self.assertEqual((d["declared_axes"],d["total_axes"]),(1,9));self.assertFalse(d["complete"])
        self.assertEqual(r["state"],"virtual_documentation_consistent")
        self.assertTrue(verify_report(p,r));self.assertIn("not",d["scope"])
    def test_full_declared_coverage(self):
        p=fixture();m=tuple({"id":x.id+"-"+axis,"nominal_mm":x.size[i],"medido_mm":x.size[i],"tolerancia_mm":1,"incerteza_mm":0,"fonte":"fixture"} for x in p.pieces for i,axis in enumerate("XYZ"))
        r=run(dataclasses.replace(p,measurements=m));self.assertTrue(r["geometry"]["dimension_coverage"]["complete"])
    def test_resealed_report_rejected(self):
        p=fixture();r=run(p);z=copy.deepcopy(r);z["state"]="fake";z["receipt_sha256"]=receipt_hash(z)
        self.assertFalse(verify_report(p,z));self.assertFalse(verify_report(dataclasses.replace(p,id="new"),r))
    def test_exclusive_report_export(self):
        r=run(fixture())
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"report.json";export_report(r,p)
            with self.assertRaises(FileExistsError):export_report(r,p)
            r["state"]="tampered"
            with self.assertRaises(ValueError):export_report(r,p.with_name("other.json"))
    def test_duplicate_bom(self):
        p=fixture()
        with self.assertRaises(ValueError):validate(dataclasses.replace(p,bom=p.bom+(p.bom[0],)))
    def test_documentary_boundaries(self):
        def measure(mid,u):return {"id":"m","nominal_mm":10,"tolerancia_mm":.5,"medido_mm":mid,"incerteza_mm":u,"fonte":"fixture"}
        self.assertTrue(tolerances({"medidas":[measure(10.4,.1)]})["todos_dentro"])
        self.assertEqual(tolerances({"medidas":[measure(10.5,.1)]})["resumo"]["indeterminado"],1)
        self.assertEqual(tolerances({"medidas":[measure(11,.1)]})["resumo"]["fora"],1)
    def test_local_invalid_documentation(self):
        self.assertFalse(inventory({"ficha":[{"id":"x","quantidade":1}],"inventario":[{"id":"x","quantidade":1},{"id":"x","quantidade":1}]})["consistente"])
        self.assertFalse(passive({"componentes":[{"ref":"X","tipo":"R","valor":10,"unidade":"ohm","terminais":["a","a"]}]})["consistente"])
if __name__=="__main__":unittest.main()
