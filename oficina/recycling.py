
"""OFICINA P05 R5: static systems diagrams and synthetic QA, not machine control."""
from pathlib import Path
import json,math,tempfile,hashlib
from .project import Piece,Project,validate
from .cad_adapter import export_obj
from .local_checks import tolerances,inventory as inspect_inventory
SOURCE={
 'felfil':{'url':'https://felfil.com/filament-recycler/','rights':'commercial reference only; no proprietary asset copied','fact':'Supplier describes shredding, extrusion, diameter sensor and winding.'},
 'polyformer':{'url':'https://github.com/Reiten966/Polyformer','rights':'OSHWA US002136 v1.5: GPL-3.0-only hardware/software/documentation; reference only','fact':'PET bottles to filament.'},
 'oshwa':{'url':'https://certification.oshwa.org/us002136.html','rights':'project certification is open-hardware license declaration, not safety approval','fact':'Version 1.5 certified 2022-11-28.'},
 'recreator':{'url':'https://www.recreator3d.com/','rights':'website/asset licenses variant-dependent; reference only','fact':'PET pultrusion with reused printer parts, MK5/MK6 variants.'},
 'precious':{'url':'https://www.preciousplastic.com/our-solutions/shredder','rights':'project reference; Basic design CC BY-SA 4.0 per project page, exact asset revision not verified','fact':'Shredder prepares flakes as feedstock.'},
 'precious_basic':{'url':'https://www.preciousplastic.com/machines/basic','rights':'CC BY-SA 4.0 declared for Basic; no copied files','fact':'Basic machine project reference.'},
 'recyclebot':{'url':'https://digitalcommons.mtu.edu/materials_fp/177/','rights':'research reference, no figures/code copied','fact':'Distributed recycling with filament extrusion research.'}
}
# Rows are functional roles, not an order or instruction for building real equipment.
COMPONENT_ROLES={
 'triagem':('registro de lote','recipiente segregado'),
 'fragmentacao':('enclausuramento de proteção','módulo de transformação fechado','recepção segregada','observação de anomalia'),
 'retencao':('contentor intermediário','registro de transferência','separação de rejeitos'),
 'extrusao':('enclausuramento de processo','módulo de conformação fechado','observação de estado'),
 'resfriamento':('zona de condicionamento','barreira de interface'),
 'medicao':('instrumento de leitura não selecionado','registro de incerteza','identidade de lote'),
 'bobina':('módulo coletor fechado','identificador de lote','registro de saída'),
 'lote':('registro de origem','recipiente de material segregado'),
 'fita':('enclausuramento de preparação','módulo de transformação fechado','registro de material'),
 'formacao':('enclausuramento de processo','módulo de conformação fechado','observação de estado'),
 'condicionamento':('zona de condicionamento','registro de transição'),
 'metrologia':('instrumento de leitura não selecionado','registro de incerteza','identidade de lote'),
 'recepcao':('registro de origem','separação de lotes'),
 'retrofit':('interface documental de componente reaproveitado','enclausuramento de processo','módulo de conformação fechado'),
 'estabilizacao':('zona de acondicionamento','registro de transição'),
 'inspecao':('instrumento de leitura não selecionado','registro de incerteza'),
 'coleta':('contentor segregado','registro de resíduos'),
 'registro':('registro de lote','interface de classificação documental')
}
def st(i,name,role,inp,out,material,src):
 return {'id':i,'name':name,'role':role,'input':inp,'output':out,'material_role':material,'source':src,'component_roles':[{'role':r,'evidence':'proposed_functional_role_only','actual_part':None,'actual_quantity':None,'material_spec':None} for r in COMPONENT_ROLES[i]],'status':'functional_reference_or_hypothesis','actual_part_number':None,'actual_quantity':None,'fabricable':False}
MODELS={
 'fdm':{'title':'01 · Resíduo FDM / linha modular', 'family':'shred_extrude_wind','material':'FDM segregado e identificado; composição e compatibilidade pendentes','sources':['felfil','recyclebot','precious'],'stages':[
 st('triagem','Triagem documental','Identidade e segregação de lote','resíduo','lote identificado','polímero declarado','recyclebot'),
 st('fragmentacao','Fragmentação enclausurada','Módulo funcional de transformação, geometria omitida','lote identificado','fragmentos','material do mecanismo não especificado','felfil'),
 st('retencao','Retenção e alimentação','Separar lote de entrada e material recusado','fragmentos','lote preparado','contentor virtual','felfil'),
 st('extrusao','Extrusão fechada','Transformação conceitual; parâmetros físicos omitidos','lote preparado','filamento em processo','materiais de contato não homologados','felfil'),
 st('resfriamento','Condicionamento','Separação funcional da zona de processo','filamento em processo','filamento condicionado','meio não definido','felfil'),
 st('medicao','Medição documental','Registrar diâmetro e incerteza; sem controle','filamento condicionado','lote medido','sensor não especificado','felfil'),
 st('bobina','Bobinamento','Arquitetura de saída e rastreio','lote medido','bobina em revisão','bobina não homologada','felfil')]},
 'polyformer':{'title':'02 · PET / referência Polyformer', 'family':'pet_strip_form_wind','material':'PET de garrafa identificado; outros polímeros recusados no estudo','sources':['polyformer','oshwa'],'stages':[
 st('lote','Identidade da garrafa','Recepção documental do lote PET','garrafa','PET identificado','PET confirmado apenas no fixture','polyformer'),
 st('fita','Preparação de fita enclausurada','Transformação conceitual garrafa→fita; mecanismo omitido','PET identificado','fita','PET de referência','polyformer'),
 st('formacao','Conformação fechada','Papel funcional da pultrusão, sem parâmetros térmicos','fita','filamento em processo','interface material desconhecida','polyformer'),
 st('condicionamento','Condicionamento','Representa etapa de estabilização documental proposta','filamento em processo','filamento condicionado','meio não definido','polyformer'),
 st('metrologia','Inspeção documental','Medição proposta; não afirmar sensor original','filamento condicionado','lote verificado','instrumento não especificado','oshwa'),
 st('bobina','Bobinamento','Coleta documental do produto','lote verificado','bobina em revisão','bobina virtual','polyformer')]},
 'recreator':{'title':'03 · PET / referência Recreator3D', 'family':'pet_remanufacture','material':'PET de garrafa, peças reaproveitadas com procedência separada','sources':['recreator'],'stages':[
 st('recepcao','Lote identificado','Separar PET e registrar origem','garrafa','PET identificado','PET declarado','recreator'),
 st('fita','Preparação de fita','Referência de função, não desenho de ferramenta','PET identificado','fita','PET de referência','recreator'),
 st('retrofit','Módulo remanufaturado fechado','Reuso conceitual de componentes de impressão; não escolher peças','fita','filamento em processo','componentes de impressão não verificados','recreator'),
 st('estabilizacao','Estabilização documental','Papel funcional de acondicionamento proposto','filamento em processo','filamento condicionado','material não especificado','recreator'),
 st('inspecao','Leitura e registro','Inspeção proposta; não afirmar sensor original','filamento condicionado','lote verificado','instrumento não especificado','recreator'),
 st('bobina','Coleta em bobina','Rastreio da saída, sem parâmetros de tração','lote verificado','bobina em revisão','bobina virtual','recreator')]},
 'precious':{'title':'04 · Precious Plastic / preparação separada', 'family':'flake_preparation_only','material':'Plástico segregado; compatibilidade do moinho não homologada','sources':['precious','precious_basic'],'stages':[
 st('recepcao','Recepção e classificação','Registro da categoria do resíduo','resíduo','lote identificado','polímero declarado','precious'),
 st('fragmentacao','Shredder como caixa fechada','Referência funcional de preparação; sem lâminas ou dimensões','lote identificado','fragmentos','material de componentes não homologado','precious_basic'),
 st('coleta','Coleta segregada','Interface de armazenamento; separar lotes','fragmentos','lote de fragmentos','contentor virtual','precious'),
 st('registro','Inspeção e rastreio','Registro de lote preparado; sem afirmar diâmetro de filamento','lote de fragmentos','fragmentos em revisão','instrumentação não especificada','precious')]}
}
GATES=('material_identificado','lote_segregado','protecao_enclausurada','revisao_profissional','emergencia_documentada','controle_exposicao_documentado','energia_isolada_para_inspecao')
def model(key):
 if key not in MODELS:raise ValueError('Modelo fora de catálogo')
 m=MODELS[key];rows=m['stages']
 if len(set(x['id'] for x in rows))!=len(rows) or any(x['output']!=y['input'] for x,y in zip(rows,rows[1:])):raise ValueError('Fluxo incompatível')
 return json.loads(json.dumps(m,ensure_ascii=False))
def proxy(key):
 m=model(key);rows=m['stages']
 # Dimensionless layout of labelled stage blocks only; no physical STL or component geometry.
 ps=tuple(Piece(s['id'],s['name'],(i*12,0,0),(8,6,4),'bloco abstrato sem escala','proxy conceitual próprio P05-R5') for i,s in enumerate(rows))
 bom=tuple({'id':x.id,'quantidade':1,'descricao':x.description,'fonte':x.source} for x in ps)
 pr=Project('reciclagem-'+key,ps,({'id':ps[0].id+'-X','nominal_mm':8,'tolerancia_mm':0,'medido_mm':8,'incerteza_mm':0,'fonte':'unidade gráfica fictícia, não medida de máquina'},),(),bom,tuple({'id':x.id,'quantidade':1} for x in ps),{'target':'virtual_only','states':['rascunho','revisado'],'events':{'rascunho:revisar':'revisado'},'initial':'rascunho','source':'documentary proxy'})
 return validate(pr)
def telemetry_fixture(case='nominal'):
 values=[1.74,1.75,1.76,1.75,1.74]
 if case=='missing':values[2]=None
 elif case=='outside':values[2]=1.95
 elif case=='uncertain':values[2]=1.84
 elif case!='nominal':raise ValueError('Cenário desconhecido')
 return [{'time_index':i,'kind':'synthetic' if v is not None else 'absent','value_mm':v,'uncertainty_mm':.02 if v is not None else None} for i,v in enumerate(values)]
def evaluate(key,gates,telemetry=None,emergency=False,latched=False,material='synthetic_known'):
 m=model(key)
 if set(gates)!=set(GATES) or any(type(v)!=bool and v is not None for v in gates.values()):raise ValueError('Gates explícitos requeridos')
 if type(emergency)!=bool or type(latched)!=bool:raise ValueError('Flags de cenário inválidas')
 if material not in ('synthetic_known','unknown','mixed','incompatible'):raise ValueError('Material inválido')
 if m['family']=='flake_preparation_only':
  if telemetry is not None:raise ValueError('Modelo não gera filamento')
  result={'applicable':False,'missing':0,'outside':0,'uncertain':0,'within':0,'records':0}
 else:
  if not isinstance(telemetry,list) or not 1<=len(telemetry)<=1000:raise ValueError('Telemetria sintética requerida')
  seen=set();measure=[];missing=0
  for r in telemetry:
   if set(r)!={'time_index','kind','value_mm','uncertainty_mm'} or type(r['time_index'])!=int or not 0<=r['time_index']<=1000000 or r['time_index'] in seen:raise ValueError('Amostra ambígua')
   if seen and r['time_index']<=max(seen):raise ValueError('Ordem temporal inválida')
   seen.add(r['time_index'])
   if r['kind']=='absent':
    if r['value_mm'] is not None or r['uncertainty_mm'] is not None:raise ValueError('Ausência não é medição')
    missing+=1;continue
   if r['kind']!='synthetic' or any(type(r[k]) not in (int,float) or not math.isfinite(r[k]) or not 0<=r[k]<=10 for k in ('value_mm','uncertainty_mm')):raise ValueError('Somente observação sintética finita')
   # Range is a fictional quality-assurance oracle, not production operating tolerance.
   measure.append({'id':str(r['time_index']),'nominal_mm':1.75,'tolerancia_mm':.10,'medido_mm':r['value_mm'],'incerteza_mm':r['uncertainty_mm'],'fonte':'fixture sintético; não especificação física'})
  gaps=max(seen)-min(seen)+1-len(seen)
  data=tolerances({'medidas':measure}) if measure else {'resumo':{'dentro':0,'fora':0,'indeterminado':0}}
  z=data['resumo'];result={'applicable':True,'missing':missing+gaps,'outside':z['fora'],'uncertain':z['indeterminado'],'within':z['dentro'],'records':len(telemetry),'interpretation':'Faixa documental do oráculo fictício; não uso de controle'}
 held=[k for k,v in gates.items() if v is not True]
 if emergency or latched:state='virtual_stop_latched'
 elif held or material!='synthetic_known':state='virtual_hold_documentation'
 elif result['missing'] or result['outside'] or result['uncertain']:state='virtual_hold_quality'
 else:state='virtual_fixture_consistent'
 pr=proxy(key);inventory=inspect_inventory({'ficha':list(pr.bom),'inventario':list(pr.inventory)})
 return {'schema':'oficina.recycling-study/1','modelId':key,'title':m['title'],'scope':'documentary_virtual_only','state':state,'gates':dict(gates),'unresolved_gates':held,'material':material,'telemetry':result,'proxy_sha256':pr.sha(),'inventory_matches_proxy':inventory['consistente'],'stages':len(m['stages']),'commands':0,'hardware':False,'physical_validation':False,'fabrication':False,'automatic_restart':False,'source_references':{s:SOURCE[s] for s in m['sources']}}
def export_proxy(key,path):
 target=Path(path)
 if target.suffix.lower()!='.obj':raise ValueError('Somente OBJ sem escala')
 if target.exists():raise FileExistsError('Não sobrescrever')
 # Reuse native CAD adapter to render only dimensionless stage-marker boxes.
 with tempfile.TemporaryDirectory(dir=target.parent) as t:
  q=Path(t)/'proxy.obj';export_obj(proxy(key),q,units='unscaled_proxy')
  raw=q.read_bytes()
  with target.open('xb') as f:f.write(raw)
 return {'sha256':hashlib.sha256(raw).hexdigest(),'fabrication':False,'scope':'unscaled_proxy_stage_boxes'}
