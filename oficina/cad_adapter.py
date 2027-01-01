"""Bancada geométrica de caixas virtuais; não certifica colisão de malha ou fabricação."""
import math
from .project import validate
from .local_checks import boxes as inspect_boxes,tolerances,inventory as inspect_inventory
def analyze_geometry(p):
    validate(p)
    objects=[{'id':x.id,'min':list(x.position),'max':[a+b for a,b in zip(x.position,x.size)]} for x in p.pieces]
    geo=inspect_boxes({'objects':objects})
    ranges=tolerances({'medidas':list(p.measurements)})
    inventory=inspect_inventory({'ficha':list(p.bom),'inventario':list(p.inventory)})
    parts={x.id:x for x in p.pieces};links=[]
    for m in p.measurements:
        if not isinstance(m,dict):continue
        ident=m.get('id','');parts_id,sep,axis=ident.rpartition('-') if isinstance(ident,str) else ('','','')
        if not sep or parts_id not in parts or axis not in ('X','Y','Z'):
            links.append({'id':ident,'state':'unlinked_documentary_measure'});continue
        size=parts[parts_id].size['XYZ'.index(axis)];nom=m.get('nominal_mm')
        state='linked' if type(nom) in (int,float) and math.isclose(size,nom,rel_tol=1e-9,abs_tol=1e-9) else 'declared_nominal_differs_from_virtual_geometry'
        links.append({'id':ident,'piece':parts_id,'axis':axis,'virtual_dimension_mm':size,'state':state})
    declared={(r['piece'],r['axis']) for r in links if r.get('state')=='linked'}
    axes=[{'piece':x.id,'axis':axis,'state':'linked_declared_nominal' if (x.id,axis) in declared else 'not_linked'} for x in p.pieces for axis in 'XYZ']
    coverage={'declared_axes':len(declared),'total_axes':len(axes),'complete':len(declared)==len(axes),'axes':axes,'scope':'explicit documentary linkage; not metrology or fabrication'}
    return {'dimension_coverage':coverage,'geometry':geo,'documented_tolerances':ranges,'inventory':inventory,'dimension_links':links,'measurement_coverage_note':'only explicitly linked documented dimensions evaluated; others unmeasured','total_box_volume_mm3':sum(x.size[0]*x.size[1]*x.size[2] for x in p.pieces),'scope':'sum of abstract axis-aligned boxes, not material volume, mesh collision, assembly or manufacturing certification'}
def export_obj(p,path,units="mm_virtual"):
    from pathlib import Path
    target=Path(path)
    if target.suffix.lower()!='.obj':raise ValueError('OBJ virtual obrigatório')
    validate(p)
    if units not in ('mm_virtual','unscaled_proxy'):raise ValueError('Escala OBJ inválida')
    lines=['# OFICINA P05 — visualizacao virtual, nao modelo de fabricacao',f'# units {units}; no material or machine parameters']
    idx=1
    for part in p.pieces:
        x,y,z=part.position;a,b,c=part.size
        lines.append('o '+''.join(v if v.isalnum() else '_' for v in part.id))
        for dx,dy,dz in [(0,0,0),(a,0,0),(a,b,0),(0,b,0),(0,0,c),(a,0,c),(a,b,c),(0,b,c)]:
            lines.append(f'v {x+dx:.8g} {y+dy:.8g} {z+dz:.8g}')
        for face in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:lines.append('f '+' '.join(str(idx+i) for i in face))
        idx+=8
    target.write_text('\n'.join(lines)+'\n',encoding='utf-8')
