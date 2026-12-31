import json,dataclasses
from pathlib import Path
from oficina.project import fixture
from oficina.simulation import run
from oficina.catalog import appliances,robot_references,mechanisms
from oficina.chips import catalog,sketch,preview,compile_receipt
def main():
    p=fixture();cases={'base':p,'overlap':dataclasses.replace(p,pieces=(p.pieces[0],dataclasses.replace(p.pieces[1],position=(10,10,1)),p.pieces[2])),'inventory_missing':dataclasses.replace(p,inventory=p.inventory[:-1]),'tolerance_outside':dataclasses.replace(p,measurements=({**p.measurements[0],'medido_mm':105},)),'netlist_unit_wrong':dataclasses.replace(p,components=({**p.components[0],'unidade':'F'},p.components[1]))}
    results={k:run(v) for k,v in cases.items()}
    assert results['base']['state']=='virtual_documentation_consistent' and all(v['state']=='requires_review' for k,v in results.items() if k!='base')
    chips=[]
    for x in catalog():
        if x['fqbn_reference']:
            s=sketch(x['board'],8);chips.append({'sketch':s,'preview':preview(s),'compile':compile_receipt(s)})
    out=Path(__file__).resolve().parent/'evidencias';out.mkdir(exist_ok=True);(out/'QA-OFICINA.json').write_text(json.dumps({'cases':results,'catalog':{'appliances':appliances(),'robot_references':robot_references(),'mechanisms':mechanisms()},'chips':chips},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'cases':{k:v['state'] for k,v in results.items()},'appliances':len(appliances()),'robot_references':len(robot_references()),'referenced_meshes':sum(x['mesh_count'] for x in robot_references()),'chip_fixtures':len(chips),'compile_success':sum(c['compile']['compiled'] for c in chips)},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
