"""P34 shared civil virtual inspection; no physical sensing, CAD import, or manufacture."""
import copy,hashlib,json,math,re
from collections import Counter
from pathlib import Path
from .project import Project,validate as validate_project
from .reverse_model import ReverseStudy,validate as validate_reverse
from .local_checks import boxes as inspect_boxes,tolerances,inventory as inspect_inventory
SCHEMA="oficinas.anatomia.object/1"
HOSTS={"OFICINA","ROBOFICINA","OFICINA DE FÁBRICAS"}
ID=re.compile(r"[A-Za-z0-9_][A-Za-z0-9_-]{0,59}\Z")
HASH=re.compile(r"[0-9a-f]{64}\Z")
STATES={"observed_fixture","hypothesis","unknown"}
MATERIALS={"virtual","unknown","polymer_candidate","metal_candidate","wood_candidate","paper_candidate","other_candidate"}
ACTIONS={"mark_unknown","mark_hypothesis","material_unknown","material_hypothesis"}
def require(v,m):
    if not v:raise ValueError(m)
def ident(v):return isinstance(v,str) and bool(ID.fullmatch(v))
def hashok(v):return isinstance(v,str) and bool(HASH.fullmatch(v))
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def exact(v,keys):require(type(v) is dict and set(v)==set(keys),"campos não autorizados ou ausentes")
def integer(v,a,b):return type(v) is int and a<=v<=b
def num(v):return type(v) in (int,float) and math.isfinite(v) and abs(v)<=1e6
def core(record):return {k:v for k,v in record.items() if k!="review_log"}
def node(id,parent,kind,part_id,quantity,state,material="unknown",geometry=None):
    return {"id":id,"parent":parent,"kind":kind,"part_id":part_id,"quantity":quantity,"state":state,"material":material,"geometry":geometry}
def _validate_core(r):
    exact(r,("schema","object_id","host","scope","source_kind","source_sha256","revision","nodes","relations","expected_bom","inventory","measurements"))
    require(r["schema"]==SCHEMA and ident(r["object_id"]) and isinstance(r["host"],str) and r["host"] in HOSTS and r["scope"]=="civil_virtual_documentation" and r["source_kind"] in ("own_synthetic_fixture","conceptual_synthetic_reverse") and hashok(r["source_sha256"]) and integer(r["revision"],1,1000),"objeto/escopo/proveniência inválido")
    ns=r["nodes"];require(type(ns) is list and 1<=len(ns)<=150,"árvore excede limite")
    index={}
    for n in ns:
        exact(n,("id","parent","kind","part_id","quantity","state","material","geometry"))
        require(ident(n["id"]) and n["id"] not in index and (n["parent"] is None or ident(n["parent"])) and n["kind"] in ("assembly","part","region") and integer(n["quantity"],1,1000) and n["state"] in STATES and n["material"] in MATERIALS,"nó inválido/duplicado")
        if n["kind"]=="part":require(ident(n["part_id"]),"identidade de peça ausente")
        else:require(n["part_id"] is None,"montagem/região não é peça BOM")
        if n["kind"]=="region":require(n["state"]!="observed_fixture" and n["quantity"]==1,"região não é componente observado")
        if r["source_kind"]=="conceptual_synthetic_reverse":require(n["state"]!="observed_fixture","hipótese reversa não é observação")
        if n["state"]=="unknown":require(n["geometry"] is None and n["material"]=="unknown","região desconhecida não tem geometria/material inferidos")
        if n["geometry"] is not None:
            require(n["state"]=="observed_fixture" and n["kind"]=="part","geometria permitida somente em fixture declarada")
            g=n["geometry"];exact(g,("position_mm","size_mm","basis"))
            require(g["basis"]=="declared_virtual_box" and all(type(g[k]) is list and len(g[k])==3 and all(num(v) for v in g[k]) for k in ("position_mm","size_mm")) and min(g["size_mm"])>0,"caixa virtual inválida")
        index[n["id"]]=n
    roots=[n for n in ns if n["parent"] is None]
    require(len(roots)==1 and roots[0]["kind"]=="assembly" and roots[0]["quantity"]==1,"raiz única obrigatória")
    for n in ns:
        if n["parent"] is not None:require(n["parent"] in index and index[n["parent"]]["kind"]=="assembly","pai inexistente ou não é montagem")
        seen=set();k=n["id"];factor=1
        while k is not None:
            require(k not in seen and len(seen)<32,"ciclo ou profundidade excessiva")
            seen.add(k);factor*=index[k]["quantity"];require(factor<=100000,"quantidade acumulada excede limite");k=index[k]["parent"]
        require(roots[0]["id"] in seen,"nó desconectado")
    rel=r["relations"];require(type(rel) is list and len(rel)<=300,"relações excedem limite")
    seen=set()
    for e in rel:
        exact(e,("from","to","state","kind"))
        require(e["from"] in index and e["to"] in index and e["from"]!=e["to"] and e["state"] in ("hypothesis","declared_fixture") and e["kind"] in ("documentary_association","uncertain_connection"),"relação inválida")
        key=tuple(sorted((e["from"],e["to"])))+(e["kind"],);require(key not in seen,"relação duplicada");seen.add(key)
        if e["state"]=="declared_fixture":require(all(index[e[k]]["state"]=="observed_fixture" for k in ("from","to")),"relação observada requer nós declarados")
    for key in ("expected_bom","inventory"):
        a=r[key];require(type(a) is list and len(a)<=150,"BOM/inventário excede limite");seen=set()
        for q in a:
            exact(q,("id","quantidade"));require(ident(q["id"]) and q["id"] not in seen and integer(q["quantidade"],1 if key=="expected_bom" else 0,100000),"identidade/quantidade documental inválida");seen.add(q["id"])
    rows=r["measurements"];require(type(rows) is list and len(rows)<=500,"medidas excedem limite")
    found=set()
    for row in rows:
        exact(row,("id","part_id","axis","nominal_mm","tolerancia_mm","medido_mm","incerteza_mm","fonte"))
        require(ident(row["id"]) and row["id"] not in found and ident(row["part_id"]) and row["axis"] in ("X","Y","Z") and row["fonte"]=="declared_virtual_fixture" and all(num(row[k]) and row[k]>=0 for k in ("nominal_mm","tolerancia_mm","medido_mm","incerteza_mm")) and row["tolerancia_mm"]<=row["nominal_mm"],"medida documental inválida")
        require(any(n["part_id"]==row["part_id"] and n["state"]=="observed_fixture" and n["geometry"] is not None for n in ns),"medida sem peça declarada");found.add(row["id"])
    return index
def _change(n,action,material=None):
    require(action in ACTIONS and n["kind"]!="assembly","ação de revisão inválida")
    q=copy.deepcopy(n)
    if action=="mark_unknown":q.update(state="unknown",geometry=None,material="unknown")
    elif action=="mark_hypothesis":q.update(state="hypothesis",geometry=None)
    elif action=="material_unknown":q.update(material="unknown")
    elif action=="material_hypothesis":
        require(n["state"]!="unknown" and material in MATERIALS-{"virtual","unknown"},"material não comprovado");q.update(material=material)
    if action!="material_hypothesis":require(material is None,"parâmetro de revisão inválido")
    return q
def validate(r):
    require(type(r) is dict and "review_log" in r,"registro inválido")
    _validate_core(core(r));events=r["review_log"];require(type(events) is list and len(events)<=150 and r["revision"]==len(events)+1,"revisões inválidas")
    c=copy.deepcopy(core(r));prev="0"*64
    for ev in events:
        exact(ev,("revision","prev","node_id","action","material","before","after","before_sha256","after_sha256","event_sha256"))
        require(ev["prev"]==prev and hashok(ev["event_sha256"]) and digest({k:v for k,v in ev.items() if k!="event_sha256"})==ev["event_sha256"],"cadeia de revisão divergente");prev=ev["event_sha256"]
    for ev in reversed(events):
        require(ev["revision"]==c["revision"] and ev["after_sha256"]==digest(c),"revisão não corresponde ao objeto")
        found=[i for i,n in enumerate(c["nodes"]) if n["id"]==ev["node_id"]]
        require(len(found)==1 and c["nodes"][found[0]]==ev["after"] and _change(ev["before"],ev["action"],ev["material"])==ev["after"],"transformação de revisão inválida")
        c["nodes"][found[0]]=ev["before"];c["revision"]-=1
        require(digest(c)==ev["before_sha256"],"preimage divergente");_validate_core(c)
    return r
def make(host,object_id,source_kind,source_sha256,nodes,relations,expected,inventory,measurements=()):
    r={"schema":SCHEMA,"object_id":object_id,"host":host,"scope":"civil_virtual_documentation","source_kind":source_kind,"source_sha256":source_sha256,"revision":1,"nodes":copy.deepcopy(list(nodes)),"relations":copy.deepcopy(list(relations)),"expected_bom":copy.deepcopy(list(expected)),"inventory":copy.deepcopy(list(inventory)),"measurements":copy.deepcopy(list(measurements)),"review_log":[]}
    return validate(r)
def from_project(p,host="OFICINA"):
    validate_project(p);require(isinstance(p,Project),"projeto virtual")
    ns=[node("assembly-root",None,"assembly",None,1,"observed_fixture")]
    for part in p.pieces:
        qty=[q["quantidade"] for q in p.bom if q.get("id")==part.id];require(len(qty)==1,"BOM de projeto duplicado")
        ns.append(node("occ-"+part.id,"assembly-root","part",part.id,qty[0],"observed_fixture","virtual" if part.material in ("virtual","material virtual") else "unknown",{"position_mm":list(part.position),"size_mm":list(part.size),"basis":"declared_virtual_box"}))
    mm=[]
    for q in p.measurements:
        pid,sep,axis=q["id"].rpartition("-")
        if sep and any(n["part_id"]==pid for n in ns) and axis in ("X","Y","Z"):
            mm.append({k:q[k] for k in ("id","nominal_mm","tolerancia_mm","medido_mm","incerteza_mm")}|{"part_id":pid,"axis":axis,"fonte":"declared_virtual_fixture"})
    return make(host,p.id,"own_synthetic_fixture",p.sha(),ns,[],[{"id":q["id"],"quantidade":q["quantidade"]} for q in p.bom],[{"id":q["id"],"quantidade":q["quantidade"]} for q in p.inventory],mm)
def from_reverse(study,host="OFICINA"):
    validate_reverse(study);require(isinstance(study,ReverseStudy),"estudo reverso virtual")
    ns=[node("assembly-root",None,"assembly",None,1,"hypothesis")]
    # Retain region identity and uncertainty, never carry arbitrary unscaled proxy dimensions.
    ns.extend(node("region-"+r.id,"assembly-root","region",None,1,r.state,"unknown") for r in study.regions)
    return make(host,"reverse-virtual","conceptual_synthetic_reverse",study.sha(),ns,[],[],[])
def review(r,node_id,action,material=None):
    validate(r);require(len(r["review_log"])<150,"limite de revisão")
    before=copy.deepcopy(core(r));c=copy.deepcopy(before)
    idx=[i for i,n in enumerate(c["nodes"]) if n["id"]==node_id];require(len(idx)==1,"nó não localizado")
    i=idx[0];n=c["nodes"][i];q=_change(n,action,material);c["nodes"][i]=q;c["revision"]+=1
    # Refuse changes that would leave measurements or declared relations falsely observed.
    _validate_core(c)
    ev={"revision":c["revision"],"prev":r["review_log"][-1]["event_sha256"] if r["review_log"] else "0"*64,"node_id":node_id,"action":action,"material":material,"before":n,"after":q,"before_sha256":digest(before),"after_sha256":digest(c)}
    ev["event_sha256"]=digest(ev)
    return validate({**c,"review_log":[*copy.deepcopy(r["review_log"]),ev]})
def inspect(r):
    validate(r);ns=r["nodes"];idx={n["id"]:n for n in ns}
    confirmed=Counter();hyp=Counter();rows=[];boxes=[]
    def lineage(n):
        qty=1;states=[];k=n["id"]
        while k is not None:
            q=idx[k];qty*=q["quantity"];states.append(q["state"]);k=q["parent"]
        return qty,"unknown" if "unknown" in states else "hypothesis" if "hypothesis" in states else "observed_fixture"
    for n in ns:
        qty,state=lineage(n)
        rows.append({"node_id":n["id"],"parent":n["parent"],"part_id":n["part_id"],"quantity_expanded":qty,"effective_state":state,"material_hypothesis":n["material"],"material_verified":False,"geometry_basis":n["geometry"]["basis"] if n["geometry"] else None})
        if n["kind"]=="part" and state=="observed_fixture":
            confirmed[n["part_id"]]+=qty
            if n["geometry"]:
                a=n["geometry"]["position_mm"];b=n["geometry"]["size_mm"];boxes.append({"id":n["id"],"min":a,"max":[x+y for x,y in zip(a,b)]})
        elif n["kind"]=="part" and state=="hypothesis":hyp[n["part_id"]]+=qty
    def compare(a,b):
        return inspect_inventory({"ficha":[{"id":k,"quantidade":v,"descricao":"virtual part","fonte":"declared virtual record"} for k,v in sorted(a.items())],"inventario":[{"id":k,"quantidade":v} for k,v in sorted(b.items())]})
    expected={x["id"]:x["quantidade"] for x in r["expected_bom"]};inventory={x["id"]:x["quantidade"] for x in r["inventory"]}
    qty_match=compare(expected,confirmed) if expected or confirmed else {"consistent":False,"applicable":False,"scope":"no_declared_bom"};stock=compare(expected,inventory) if expected or inventory else {"consistent":False,"applicable":False,"scope":"no_declared_inventory"}
    # Unknown or hypothesized parts are kept apart from the count of declared fixture parts.
    geo=inspect_boxes({"objects":boxes}) if boxes else {"objects":0,"findings":[],"scope":"not_applicable_without_declared_virtual_boxes"}
    ranges=tolerances({"medidas":[{k:v for k,v in m.items() if k not in ("part_id","axis")} for m in r["measurements"]]}) if r["measurements"] else {"valido":False,"itens":[],"scope":"not_applicable_no_measurement"}
    links=[]
    for m in r["measurements"]:
        ds={n["geometry"]["size_mm"]["XYZ".index(m["axis"])] for n in ns if n["part_id"]==m["part_id"] and n["geometry"]}
        links.append({"measurement":m["id"],"axis":m["axis"],"part_id":m["part_id"],"state":"linked_declared_nominal" if len(ds)==1 and math.isclose(next(iter(ds)),m["nominal_mm"],rel_tol=1e-9,abs_tol=1e-9) else "nominal_differs_or_multiple_virtual_dimensions"})
    return {"schema":"oficinas.anatomia.inspection/1","record_sha256":digest(r),"source_sha256":r["source_sha256"],"host":r["host"],"rows":rows,"confirmed_fixture_part_counts":dict(confirmed),"hypothetical_part_counts":dict(hyp),"unobserved_nodes":[x["node_id"] for x in rows if x["effective_state"]!="observed_fixture"],"tree_bom_reconciliation":qty_match,"expected_inventory_reconciliation":stock,"geometry":geo,"documented_tolerance":ranges,"dimension_links":links,"relations":copy.deepcopy(r["relations"]),"review_count":len(r["review_log"]),"material_verified":False,"physical_observation":False,"manufacturing_allowed":False,"assembly_fit_verified":False,"scope":"own virtual fixtures; declared/hypothetical/unknown only"}
def export_report(r,path):
    report=inspect(r);out={"schema":"oficinas.anatomia.report/1","record":r,"inspection":report}
    out["receipt_sha256"]=digest(out)
    p=Path(path);require(p.suffix.lower()==".json" and p.parent.resolve()==p.parent and not p.is_symlink(),"destino JSON novo e explícito")
    with p.open("x",encoding="utf8") as f:json.dump(out,f,ensure_ascii=False,indent=2,allow_nan=False)
    return out
