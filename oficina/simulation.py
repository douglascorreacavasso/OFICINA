from .project import validate
from .cad_adapter import analyze_geometry
from .circuit_adapter import check
from .firmware_builder import simulate
def run(p,events=('revisar','arquivar')):
    validate(p)
    g=analyze_geometry(p);c=check(p);f=simulate(p.firmware,events)
    blocked=bool(g['geometry']['findings']) or not g['documented_tolerances'].get('todos_dentro') or not g['inventory'].get('consistente') or any(x['state']!='linked' for x in g['dimension_links']) or not c['documentary'].get('consistente') or any(not x['accepted'] for x in f['trace'])
    return {'schema':'oficina.virtual.v1','project_id':p.id,'project_sha256':p.sha(),'source':p.source,'geometry':g,'circuit':c,'firmware_documentation':f,'state':'requires_review' if blocked else 'virtual_documentation_consistent','scope':'virtual civil mock only; no physical validation, no hardware control or firmware execution','limits':['AABB candidate is not confirmed mesh collision.','Tolerance is recorded interval of synthetic measurements, not real calibration.','Passive documentary validation and ideal arithmetic do not prove a physical circuit.','No upload, compile, hardware, automatic implementation, or machine control.']}
