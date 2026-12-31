import copy,dataclasses,json,tempfile,unittest
from pathlib import Path
from oficina.project import fixture
from oficina.reverse_model import fixture_reverse,command
from oficina.anatomia_industrial import *
def example():
    r=from_project(fixture())
    return r
def nested():
    root=node("r",None,"assembly",None,1,"observed_fixture")
    ass=node("a","r","assembly",None,3,"observed_fixture")
    b=node("b","a","part","same",2,"observed_fixture")
    c=node("c","r","part","same",1,"observed_fixture")
    x=node("x","a","part","maybe",1,"hypothesis","polymer_candidate")
    u=node("u","a","region",None,1,"unknown")
    return make("OFICINA","organizer","own_synthetic_fixture","a"*64,[root,ass,b,c,x,u],[],[{"id":"same","quantidade":7}],[{"id":"same","quantidade":6}])
class Anatomy(unittest.TestCase):
    def bad(self,r):
        with self.assertRaises((ValueError,TypeError,KeyError)):inspect(r)
    def test_project_uses_existing_engines(self):
        r=inspect(example());self.assertEqual(r["confirmed_fixture_part_counts"],{"base":1,"visor":1,"suporte":1})
        self.assertEqual(r["geometry"]["scope"],"static_aabb_only")
        self.assertTrue(r["tree_bom_reconciliation"]["consistente"]);self.assertTrue(r["documented_tolerance"]["valido"])
        self.assertEqual(r["dimension_links"][0]["state"],"linked_declared_nominal");self.assertFalse(r["manufacturing_allowed"])
    def test_nested_quantity_baseline(self):
        x=inspect(nested());self.assertEqual(x["confirmed_fixture_part_counts"],{"same":7});self.assertEqual(x["hypothetical_part_counts"],{"maybe":3});self.assertEqual(x["expected_inventory_reconciliation"]["faltam_total"],1);self.assertTrue(x["tree_bom_reconciliation"]["consistente"]);self.assertIn("u",x["unobserved_nodes"])
    def test_three_host_same_contract(self):
        v=[inspect(from_project(fixture(),h)) for h in sorted(HOSTS)]
        self.assertTrue(all(x["confirmed_fixture_part_counts"]==v[0]["confirmed_fixture_part_counts"] and x["source_sha256"]==v[0]["source_sha256"] for x in v))
    def test_reverse_hidden_never_observed(self):
        x=from_reverse(fixture_reverse());r=inspect(x);self.assertEqual(len(r["unobserved_nodes"]),9)
        self.assertEqual(r["confirmed_fixture_part_counts"],{});self.assertFalse(r["tree_bom_reconciliation"]["applicable"])
        self.assertTrue(all(n["geometry"] is None for n in x["nodes"]));self.assertFalse(r["material_verified"])
    def test_reverse_annotation_source_hash(self):
        s=fixture_reverse();n,sel,msg=command(s,"dobradica_interna","anote: fixture revisada")
        a,b=from_reverse(s),from_reverse(n)
        self.assertNotEqual(a["source_sha256"],b["source_sha256"]);self.assertEqual(inspect(a)["confirmed_fixture_part_counts"],inspect(b)["confirmed_fixture_part_counts"])
    def test_tolerance_outside(self):
        p=fixture();p=dataclasses.replace(p,measurements=({**p.measurements[0],"medido_mm":103},))
        self.assertEqual(inspect(from_project(p))["documented_tolerance"]["resumo"]["fora"],1)
    def test_nominal_divergence(self):
        p=fixture();p=dataclasses.replace(p,measurements=({**p.measurements[0],"nominal_mm":98},))
        self.assertEqual(inspect(from_project(p))["dimension_links"][0]["state"],"nominal_differs_or_multiple_virtual_dimensions")
    def test_review_downgrade_preserve(self):
        r=nested();old=digest(r);n=review(r,"b","mark_unknown");self.assertEqual(digest(r),old);self.assertEqual(n["revision"],2)
        self.assertEqual(inspect(n)["confirmed_fixture_part_counts"],{"same":1});self.assertFalse(inspect(n)["tree_bom_reconciliation"]["consistente"])
        self.assertEqual(n["review_log"][0]["before_sha256"],digest(core(r)))
    def test_review_material_hypothesis(self):
        r=review(nested(),"x","material_hypothesis","wood_candidate");self.assertFalse(inspect(r)["material_verified"]);self.assertEqual(r["nodes"][4]["material"],"wood_candidate")
    def test_unknown_material_not_invented(self):
        with self.assertRaises(ValueError):review(nested(),"u","material_hypothesis","wood_candidate")
    def test_no_promotion(self):
        with self.assertRaises(ValueError):review(nested(),"u","mark_observed")
    def test_measured_piece_downgrade_refused(self):
        with self.assertRaises(ValueError):review(example(),"occ-base","mark_unknown")
    def test_review_chain_tamper(self):
        r=review(nested(),"x","material_unknown");r["review_log"][0]["action"]="mark_hypothesis";self.bad(r)
    def test_current_tamper(self):
        r=review(nested(),"x","material_unknown");r["nodes"][4]["material"]="metal_candidate";self.bad(r)
    def test_cycle(self):
        r=nested();r["nodes"][0]["parent"]="a";self.bad(r)
    def test_missing_parent(self):
        r=nested();r["nodes"][2]["parent"]="none";self.bad(r)
    def test_parent_part_denied(self):
        r=nested();r["nodes"][3]["parent"]="b";self.bad(r)
    def test_duplicate_occurrence_id(self):
        r=nested();r["nodes"][3]["id"]="b";self.bad(r)
    def test_multiple_roots(self):
        r=nested();r["nodes"][1]["parent"]=None;self.bad(r)
    def test_duplicate_bom(self):
        r=nested();r["expected_bom"].append(copy.deepcopy(r["expected_bom"][0]));self.bad(r)
    def test_unknown_geometry_denied(self):
        r=nested();r["nodes"][5]["geometry"]={"basis":"declared_virtual_box","position_mm":[0,0,0],"size_mm":[1,1,1]};self.bad(r)
    def test_quantity_bool(self):
        r=nested();r["nodes"][2]["quantity"]=True;self.bad(r)
    def test_provenance_invalid(self):
        r=nested();r["source_sha256"]="guess";self.bad(r)
    def test_external_scope_denied(self):
        r=nested();r["source_kind"]="real_scan";self.bad(r)
    def test_arbitrary_field(self):
        r=nested();r["source_path"]="forbidden";self.bad(r)
    def test_relation_unknown_no_claim(self):
        r=nested();r["relations"]=[{"from":"b","to":"u","state":"declared_fixture","kind":"documentary_association"}];self.bad(r)
        r["relations"][0]["state"]="hypothesis";self.assertEqual(inspect(r)["relations"][0]["state"],"hypothesis")
    def test_export_receipt_and_no_overwrite(self):
        r=review(nested(),"u","mark_hypothesis")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d).resolve()/"inspection.json";out=export_report(r,p);read=json.loads(p.read_text(encoding="utf8"))
            self.assertEqual(read,out);self.assertEqual(out["receipt_sha256"],digest({k:v for k,v in out.items() if k!="receipt_sha256"}));self.assertEqual(out["inspection"]["record_sha256"],digest(r))
            with self.assertRaises(FileExistsError):export_report(r,p)
if __name__=="__main__":unittest.main(verbosity=2)
