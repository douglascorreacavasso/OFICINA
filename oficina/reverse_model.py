"""Estudo paramétrico de engenharia reversa, sem foto ou reconstrução inventada."""
from dataclasses import dataclass,asdict,replace
import json,hashlib,re,unicodedata,math
from pathlib import Path
from .project import Piece,fixture
from .cad_adapter import export_obj
@dataclass(frozen=True)
class Region:
    id:str;label:str;state:str;position:tuple;size:tuple;retrofit:bool;note:str=''
@dataclass(frozen=True)
class ReverseStudy:
    label:str;regions:tuple;scale_state:str;source:str='conceptual_synthetic';photo_refs:tuple=()
    revision:int=1;corrections:tuple=()
    def sha(self):return hashlib.sha256(json.dumps(asdict(self),ensure_ascii=False,sort_keys=True,allow_nan=False).encode()).hexdigest()
def fixture_reverse():
    # The rectangular proxies are intentionally NOT a geometry reconstruction or dimensions of real objects.
    return ReverseStudy('Duas esferas — hipótese de referência',(
    Region('volume_a','Volume A (proxy caixa)','hypothesis',(0,0,0),(30,30,30),False,'Sem imagem e sem escala real'),
    Region('volume_b','Volume B (proxy caixa)','hypothesis',(35,0,0),(30,30,30),False,'Sem imagem e sem escala real'),
    Region('imas_frontais','Ímãs frontais (conceito)','unknown',(8,0,10),(8,4,8),True,'Posição, material e força desconhecidos'),
    Region('dobradica_interna','Dobradiça interna (conceito)','unknown',(30,12,10),(5,8,10),True,'Região oculta; não inventar geometria'),
    Region('fecho_push','Fecho push-push de mola (conceito)','unknown',(45,0,10),(8,4,8),True,'Mecanismo/força/curso não observados'),
    Region('perna_a','Perna A separada (conceito)','hypothesis',(8,8,-12),(6,6,12),True,'Conceito separável, não dimensionado'),
    Region('perna_b','Perna B separada (conceito)','hypothesis',(43,8,-12),(6,6,12),True,'Conceito separável, não dimensionado'),
    Region('camada_destacavel','Camada destacável (conceito)','hypothesis',(0,0,30),(30,30,2),True,'Interface e tolerância desconhecidas; não imprimir')), 'unscaled')
def validate(study):
    if not isinstance(study,ReverseStudy) or study.source!='conceptual_synthetic' or study.scale_state!='unscaled' or study.photo_refs:raise ValueError('Somente hipótese virtual sem imagem/calibração; não declarar reconstrução')
    if not 1<=len(study.regions)<=100 or len({x.id for x in study.regions})!=len(study.regions):raise ValueError('Regiões inválidas')
    for r in study.regions:
        if r.state not in ('hypothesis','unknown') or not re.fullmatch(r'[a-z0-9_]{1,60}',r.id) or type(r.retrofit)!=bool or len(r.position)!=3 or len(r.size)!=3 or any(type(v) not in (int,float) or not math.isfinite(v) or abs(v)>10000 for v in r.position+r.size) or min(r.size)<=0:raise ValueError('Região virtual inválida ou observação não comprovada')
    return study
def normalize(s):return ''.join(c for c in unicodedata.normalize('NFD',s.casefold()) if not unicodedata.combining(c)).strip()
def command(study,selected,text):
    """Restricted Portuguese intents; requires known region id; does not execute arbitrary actions."""
    validate(study)
    if not isinstance(text,str) or not 1<=len(text)<=400:raise ValueError('Comando textual de 1 a 400 caracteres')
    norm=normalize(text);ids={x.id for x in study.regions}
    if norm in ('listar','listar regioes','quais regioes','quais regioes?','o que falta observar?'):
        return study,selected,', '.join(r.id+' ('+r.state+')' for r in study.regions)
    match=re.fullmatch(r'(?:selecione|selecionar|seleciona)\s+([a-z0-9_]+)',norm)
    if match:
        k=match.group(1)
        if k not in ids:raise ValueError('Região desconhecida; liste regiões')
        return study,k,'Selecionado '+k
    if selected not in ids:raise ValueError('Selecione região antes de anotar')
    region=next(r for r in study.regions if r.id==selected)
    if norm in ('marcar como desconhecida','marque como desconhecida','nao observado','marque como nao observado'):
        candidate=replace(region,state='unknown');action='mark_unknown'
    elif norm in ('marque como hipotese','marcar como hipotese'):
        candidate=replace(region,state='hypothesis');action='mark_hypothesis'
    elif norm in ('separe para retrofit','separar para retrofit','marque retrofit'):
        candidate=replace(region,retrofit=True);action='mark_retrofit'
    elif norm in ('retire do retrofit','remover do retrofit'):
        candidate=replace(region,retrofit=False);action='unmark_retrofit'
    elif norm.startswith('anote:') or norm.startswith('nota:'):
        annotation=text.split(':',1)[1].strip()
        if not annotation:raise ValueError('Anotação vazia')
        candidate=replace(region,note=annotation);action='note'
    else:raise ValueError('Entendo listar, selecione ID, marque como desconhecida/hipótese, separe para retrofit, retire do retrofit e anote: texto. Não executo comandos arbitrários.')
    # Persist only explicit correction receipt in study; no model training claim.
    receipt={'revision':study.revision+1,'before_sha':study.sha(),'region':selected,'action':action,'before':asdict(region),'after':asdict(candidate),'evidence':'user_annotation_on_synthetic_proxy','validated_only':'schema'}
    nxt=replace(study,regions=tuple(candidate if r.id==selected else r for r in study.regions),revision=study.revision+1,corrections=(*study.corrections,receipt));validate(nxt)
    return nxt,selected,'Correção registrada, sem inferir observação física.'
def export(study,path,mode='retrofit'):
    validate(study)
    if mode not in ('retrofit','full'):raise ValueError('Selecione retrofit ou completo')
    q=Path(path);chosen=[r for r in study.regions if mode=='full' or r.retrofit]
    if not chosen or q.suffix.lower()!='.obj':raise ValueError('OBJ virtual e peças selecionadas obrigatórios')
    # Reuse existing virtual OBJ exporter, no production print instructions.
    parts=tuple(Piece(r.id,r.label,r.position,r.size,'proxy virtual sem escala','hypothesis only') for r in chosen)
    base=fixture();bom=tuple({'id':x.id,'quantidade':1,'descricao':x.description,'fonte':x.source} for x in parts)
    p=replace(base,id='reverse-proxy-'+mode,pieces=parts,bom=bom,inventory=tuple({'id':x.id,'quantidade':1} for x in parts))
    export_obj(p,q,units="unscaled_proxy")
    return {'study_sha256':study.sha(),'mode':mode,'regions':[r.id for r in chosen],'unknown':[r.id for r in chosen if r.state=='unknown'],'scale':'unscaled; OBJ arbitrary proxy coordinates, not print-ready','fabrication_allowed':False,'file_sha256':hashlib.sha256(q.read_bytes()).hexdigest()}
def export_annotation(study,path):
    validate(study);p=Path(path)
    if p.suffix.lower()!='.json':raise ValueError('JSON obrigatório')
    p.write_text(json.dumps({'study':asdict(study),'sha256':study.sha(),'limits':'no photo, no observed geometry, no calibration, no training, no fabrication'},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
