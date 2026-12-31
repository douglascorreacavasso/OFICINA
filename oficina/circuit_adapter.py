"""Verificação documental de componentes passivos e álgebra ideal didática de cadeia R."""
from .vendor import trama_passiva
def check(p):
    native=trama_passiva.executar({'componentes':list(p.components)})
    if not native.get('consistente'):return {'documentary':native,'ideal':'blocked_invalid_netlist'}
    if any(c['tipo']!='R' for c in p.components):return {'documentary':native,'ideal':'not_resistive_series; no simulation'}
    if len(native['ilhas'])!=1 or any(len(v)>2 for v in native['redes'].values()) or sum(len(v)==1 for v in native['redes'].values())!=2:
        return {'documentary':native,'ideal':'not_simple_series; no simulation'}
    total=sum(c['valor'] for c in p.components)
    if not 0<total<=1e12:raise ValueError('Faixa matemática fora do limite')
    # Dimensionless ideal normalized fractions, no voltage/current/power, no circuit control.
    return {'documentary':native,'ideal':'symbolic_resistive_series','equivalent_ohm_math_only':total,'normalized_fractions':{c['ref']:c['valor']/total for c in p.components},'scope':'ideal arithmetic only, not physical current, power, component selection or safety'}
