"""Projetos exclusivamente virtuais, benignos e documentais."""
from dataclasses import dataclass,asdict
import json,hashlib,math
@dataclass(frozen=True)
class Piece:
    id:str;description:str;position:tuple;size:tuple;material:str;source:str
@dataclass(frozen=True)
class Project:
    id:str;pieces:tuple;measurements:tuple;components:tuple;bom:tuple;inventory:tuple;firmware:dict;source:str='synthetic_virtual'
    def payload(self):return asdict(self)
    def sha(self):return hashlib.sha256(json.dumps(self.payload(),sort_keys=True,ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def validate(p):
    if not isinstance(p,Project) or p.source!='synthetic_virtual' or not p.id.strip():raise ValueError('Somente projeto civil sintético virtual')
    if not 1<=len(p.pieces)<=100 or len({x.id for x in p.pieces})!=len(p.pieces):raise ValueError('Peças ausentes, duplicadas ou acima do limite')
    for x in p.pieces:
        if any(not isinstance(s,str) or not s.strip() or len(s)>160 for s in (x.id,x.description,x.material,x.source)):raise ValueError('Metadados da peça')
        if len(x.position)!=3 or len(x.size)!=3 or any(type(v) not in (int,float) or not math.isfinite(v) or abs(v)>10000 for v in x.position+x.size) or min(x.size)<=0:raise ValueError('Dimensões/posição inválidas')
    if not 1<=len(p.measurements)<=500 or len(p.components)>100 or len(p.bom)>500 or len(p.inventory)>500:raise ValueError('Inventário/documentação fora do limite')
    if len(p.bom)!=len(p.pieces) or {x.get('id') for x in p.bom}!={x.id for x in p.pieces}:raise ValueError('BOM precisa corresponder às peças virtuais')
    return p
def from_payload(q):
    if set(q)!={'id','pieces','measurements','components','bom','inventory','firmware','source'}:raise ValueError('Campos de projeto inválidos')
    p=Project(q['id'],tuple(Piece(x['id'],x['description'],tuple(x['position']),tuple(x['size']),x['material'],x['source']) for x in q['pieces']),tuple(q['measurements']),tuple(q['components']),tuple(q['bom']),tuple(q['inventory']),q['firmware'],q['source'])
    return validate(p)
def fixture():
    parts=(Piece('base','Caixa de referência virtual',(0,0,0),(100,60,5),'material virtual','fixture P05'),Piece('visor','Bloco de visualização',(10,10,5),(40,30,12),'material virtual','fixture P05'),Piece('suporte','Bloco de apoio',(65,10,5),(25,30,20),'material virtual','fixture P05'))
    bom=tuple({'id':x.id,'quantidade':1,'descricao':x.description,'fonte':x.source} for x in parts)
    return Project('organizador-virtual',parts,({'id':'base-X','nominal_mm':100,'tolerancia_mm':.5,'medido_mm':100.1,'incerteza_mm':.1,'fonte':'fixture P05 virtual'},),({'ref':'R1','tipo':'R','valor':1000,'unidade':'ohm','terminais':['a','b']},{'ref':'R2','tipo':'R','valor':2000,'unidade':'ohm','terminais':['b','c']}),bom,tuple({'id':x.id,'quantidade':1} for x in parts),{'target':'virtual_only','states':['rascunho','revisado','arquivado'],'events':{'rascunho:revisar':'revisado','revisado:arquivar':'arquivado'},'initial':'rascunho','source':'fixture P05; sem firmware físico'})
