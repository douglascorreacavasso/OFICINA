"""Estudo civil documental de máquina de costura doméstica; sem CAD/hardware real."""
from . import anatomia_industrial as anatomy
import copy
SOURCES={
"brother-main":{"url":"https://support.brother.com/g/s/hf/htmldoc/hsm/om/888p5x/en/01_01_01.html","kind":"manual fabricante","jurisdiction":"manual em inglês; fabricante Japão","rights":"Copyright Brother; consulta e paráfrase, não copiar figuras","scope":"partes externas, bobina, comando, ventilação"},
"brother-needle":{"url":"https://support.brother.com/g/s/hf/htmldoc/hsm/om/888p5x/en/01_01_02.html","kind":"manual fabricante (index pesquisável)","jurisdiction":"manual em inglês; fabricante Japão","rights":"Copyright Brother; consulta, não copiar figuras","scope":"conjunto agulha, pé calcador, placa e dentes de avanço"},
"stitch":{"url":"https://patents.google.com/patent/US3082722A/en","kind":"patente publicada, EUA","jurisdiction":"US","rights":"consulta documental; publicação não garante liberdade de fabricação","scope":"máquina doméstica; figuras 1–6 formação do ponto, agulha e lançadeira"},
"feed":{"url":"https://patents.google.com/patent/US2159204A/en","kind":"patente publicada, EUA","jurisdiction":"US","rights":"consulta documental; não é autorização para produzir","scope":"transmissão e mecanismos de elevação e avanço dos dentes, arranjo histórico"},
"motor":{"url":"https://patents.google.com/patent/US5146861A/en","kind":"patente publicada, EUA","jurisdiction":"US","rights":"consulta documental; não é autorização para produzir","scope":"motor integrado e transmissão por correia, configuração específica não universal"},
"needle":{"url":"https://www.schmetzneedles.com/pages/sewing-machine-needle-dictionary","kind":"fabricante de agulhas","jurisdiction":"site em inglês","rights":"consulta e paráfrase","scope":"formação da laçada após início da subida"},
"safety":{"url":"https://webstore.iec.ch/en/publication/67839","kind":"norma IEC 60335-2-28:2021 (escopo público)","jurisdiction":"internacional IEC; adoção local não avaliada","rights":"texto integral protegido; somente escopo público referenciado","scope":"segurança elétrica de máquinas domésticas e similares; não certificação"},
"open-education":{"url":"https://gulnoorcheema.github.io/OpenEngineering/exhibits/sewing-machine/","kind":"modelo educacional original (autores OpenEngineering)","jurisdiction":"licença pública internacional","rights":"arte/modelo CC BY 4.0; código MIT; referência somente, não baixado","scope":"modelo Blender idealizado; sem revisor mecânico independente, não CAD de fabricação"},
"industrial-exterior":{"url":"https://www.innerscene.com/tools/library/3d-parts/industrial-lockstitch-sewing-machine-on-table-with-motor-f5b605ba","kind":"modelo visual original Innerscene","jurisdiction":"dedicação pública CC0 declarada","rights":"CC0 segundo página; referência sem importação","scope":"GLB externo industrial, não máquina doméstica interna nem tolerância física"},
"arduino-hold":{"url":"https://github.com/GabrielMajeri/arduino-sewing-machine","kind":"projeto estudantil dos autores Gabriel Majeri e Andrei Sugeac","jurisdiction":"licença publicada no repositório","rights":"MIT apenas código; modelos e esquemas com direitos reservados; não copiar, executar ou importar","scope":"referência documentada, não validação de máquina real"}
}
# Uma ocorrência funcional por papel, não contagens de componentes físicos.
PARTS=(
("carcaca","estrutura","Cobertura/carcaça","separa mecanismo e sustenta interfaces","brother-main"),
("base","estrutura","Base e braço","apoio da peça e alojamento de mecanismos","brother-main"),
("placa-agulha","estrutura","Placa de agulha","apoio do tecido e abertura da agulha","brother-needle"),
("calcador","estrutura","Pé calcador","mantém tecido em contato com o avanço","brother-needle"),
("alavanca-calcador","estrutura","Alavanca do calcador","interface de elevação do calcador","brother-main"),
("agulha","costura","Agulha com olho","transporta fio superior através do tecido","stitch"),
("barra-agulha","costura","Barra de agulha","movimento alternado; geometria não conhecida","motor"),
("captura-laco","costura","Lançadeira / gancho","captura laçada do fio superior; variantes rotativa/oscilante","stitch"),
("bobina","costura","Bobina inferior","reserva do fio inferior","stitch"),
("porta-bobina","costura","Porta-bobina","alojamento funcional; variante do modelo não conhecida","stitch"),
("guia-linha","linha","Guia do fio superior","organiza trajeto do fio","brother-main"),
("tensionador","linha","Tensionador do fio","documentar função, tensão real desconhecida","feed"),
("estica-fio","linha","Estica-fio","retoma folga do fio; movimento específico desconhecido","feed"),
("enchedor-bobina","linha","Enchedor de bobina","preparação da bobina; separado do estudo do ponto","brother-main"),
("dentes-avanco","avanco","Dentes de transporte","movimento intermitente do tecido","feed"),
("barra-avanco","avanco","Barra/eixo de avanço","transmite ação de avanço à região da placa","feed"),
("levantamento-avanco","avanco","Mecanismo de elevação do avanço","retira/eleva dentes na sequência; sem ajuste ou fase real","feed"),
("eixo-principal","transmissao","Eixo principal","referência de coordenação da máquina","motor"),
("eixo-inferior","transmissao","Eixo de lançadeira/avanço","transmissão depende da variante","feed"),
("motor","transmissao","Módulo motor","fonte de movimento, modelo/potência/tensão desconhecidos","motor"),
("transmissao","transmissao","Correia/engrenagens/acoplamento","alternativas documentais, não especificação de montagem","motor"),
("volante","transmissao","Volante","interface mecânica manual do modelo referido","brother-main"),
("pedal","controle","Pedal/comando","entrada de intenção do operador; circuito desconhecido","brother-main"),
("controle","controle","Módulo de controle/apresentação","interface de velocidade/estado conforme família; sem firmware ou circuito","brother-main"),
("alimentacao","controle","Entrada e alimentação","linha documental, especificação e isolamento não avaliados","safety"),
("protecoes","controle","Proteções/ventilação","requisitos de segurança dependem de avaliação profissional","safety"),
)
PHASES=(
("agulha-desce","fio superior atravessa material; sem avanço previsto"),
("agulha-inicia-subida","forma-se laçada do fio superior, condição conceitual"),
("captura","lançadeira captura a laçada na sequência conceitual"),
("interlace","laçada contorna a região do fio inferior"),
("retoma-folga","estica-fio retoma folga; tensão real não modelada"),
("agulha-livre","agulha deixa material; conceito de abertura de janela de avanço"),
("avanco","dentes transportam tecido na etapa qualitativa"),
("retorno","dentes retornam fora da etapa de tração"),
)
def inventory():
    return [{"id":i,"group":g,"name":n,"function":f,"source_id":s,"evidence":SOURCES[s]["url"],"count":None,"part_number":None,"dimensions":None,"material":None,"model_specific_verified":False} for i,g,n,f,s in PARTS]

def anatomy_record():
    items=inventory();groups=sorted({p["group"] for p in items})
    nodes=[anatomy.node("costura-root",None,"assembly",None,1,"hypothesis")]
    nodes.extend(anatomy.node("group-"+g,"costura-root","assembly",None,1,"hypothesis") for g in groups)
    nodes.extend(anatomy.node(p["id"],"group-"+p["group"],"part",p["id"],1,"hypothesis") for p in items)
    nodes.append(anatomy.node("geometria-interna-desconhecida","costura-root","region",None,1,"unknown"))
    relations=[{"from":a,"to":b,"state":"hypothesis","kind":"documentary_association"} for a,b in [("agulha","captura-laco"),("captura-laco","bobina"),("dentes-avanco","levantamento-avanco"),("motor","transmissao"),("eixo-principal","barra-agulha"),("pedal","controle")]]
    roles=[{"id":p["id"],"quantidade":1} for p in items] # template cardinality only
    return anatomy.make("OFICINA","maquina-costura-domestica","conceptual_synthetic_reverse",anatomy.digest({"parts":items,"sources":SOURCES}),nodes,relations,roles,[],[])

def trace(events):
    if not isinstance(events,(list,tuple)) or len(events)>80:raise ValueError("Apenas sequência documental limitada")
    idx=0;cycles=0;records=[]
    for ev in events:
        if not isinstance(ev,str) or len(ev)>60:raise ValueError("Evento documental inválido")
        expected,description=PHASES[idx]
        if ev!=expected:
            records.append({"event":ev,"accepted":False,"expected":expected,"state_unchanged":True})
            break
        records.append({"event":ev,"accepted":True,"description":description,"ordinal":idx})
        idx+=1
        if idx==len(PHASES):idx=0;cycles+=1
    status="requires_review" if any(not r["accepted"] for r in records) else "sequence_documented" if idx==0 and cycles else "incomplete"
    body={"schema":"oficina.costura.qualitative-sequence/1","state":status,"events":records,"cycles":cycles,"next":PHASES[idx][0],"time_unit":None,"geometry_unit":None,"hardware":False,"kinematics_validated":False,"physical_stitch_proven":False,"scope":"symbolic educational phases only; no measured timing or control"}
    return dict(body,receipt_sha256=anatomy.digest(body))
def study():
    rec=anatomy_record()
    return {"schema":"oficina.costura.study/1","title":"Máquina de costura doméstica — lockstitch","sources":copy.deepcopy(SOURCES),"inventory":inventory(),"anatomy":rec,"anatomy_review":anatomy.inspect(rec),"anatomy_count_note":"Quantidade 1 na árvore é identidade de papel funcional, não contagem física; inventário real vazio.","sequence":trace([k for k,_ in PHASES]),"unknown":["modelo específico","curso e folga da agulha","geometria e razão de transmissão","fase/folga de lançadeira","força e tensão dos fios","avanço por ponto","material e tolerâncias","motor e alimentação","proteções e certificação"],"cad_imported":False,"build_ready":False,"certified":False,"hardware":False}
def catalog_item():
    return {"id":"maquina-costura","name":"Máquina de costura doméstica","housing":"carcaça, base, placa agulha e calcador","mechanics":"agulha, lançadeira/bobina, dentes de transporte e transmissão; sequência documental sem ajuste real","electronics":"módulo motor/alimentação/controle e pedal como blocos; sem circuitos ou firmware","flow":"energia -> transmissão -> conjunto do ponto; dois fios -> entrelaçamento; tecido -> avanço","materials":"materiais específicos desconhecidos; somente roles documentados","limits":"risco agulha/partes móveis e eletricidade; revisão profissional; sem dimensões, montagem, tensão, controle ou certificação","sources":[x["url"] for x in SOURCES.values()],"study":study()}
