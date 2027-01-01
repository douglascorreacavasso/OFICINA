"""Independent documentary/virtual checks; never certify a physical assembly."""
from decimal import Decimal
import math
from collections import defaultdict
try:
    from .vendor import argos_geometry,faixa_documental,pecas_rastreaveis,trama_passiva
except ModuleNotFoundError as exc:
    if exc.name not in ("oficina.vendor","oficina.vendor.argos_geometry","oficina.vendor.faixa_documental","oficina.vendor.pecas_rastreaveis","oficina.vendor.trama_passiva"):raise
    argos_geometry=faixa_documental=pecas_rastreaveis=trama_passiva=None
def finite(x):return type(x) in (int,float) and math.isfinite(x)
def boxes(data):
    if argos_geometry is not None:return argos_geometry.inspect(data)
    rows=data["objects"]
    if len({o["id"] for o in rows})!=len(rows):raise ValueError("Caixas duplicadas")
    for o in rows:
        if len(o["min"])!=3 or len(o["max"])!=3 or not all(finite(v) for v in (*o["min"],*o["max"])) or any(a>=b for a,b in zip(o["min"],o["max"])):raise ValueError("Caixa inválida")
    findings=[]
    for i,a in enumerate(rows):
        for b in rows[i+1:]:
            overlap=[min(x,y)-max(z,w) for x,y,z,w in zip(a["max"],b["max"],a["min"],b["min"])]
            if all(v>1e-9 for v in overlap):findings.append({"a":a["id"],"b":b["id"],"overlap_mm":overlap,"confirmed_mesh_collision":False})
    return {"objects":len(rows),"findings":findings,"scope":"static_aabb_only","backend":"local_independent","physical_validation":False}
def tolerances(data):
    if faixa_documental is not None:return faixa_documental.executar(data)
    rows=data["medidas"];summary={"dentro":0,"fora":0,"indeterminado":0};items=[];seen=set();valid=True
    for x in rows:
        try:
            ident=x["id"]
            if type(ident) is not str or not ident.strip() or ident in seen:raise ValueError
            seen.add(ident)
            values=[x[k] for k in ("nominal_mm","tolerancia_mm","medido_mm","incerteza_mm")]
            if not all(finite(v) and abs(v)<=1e12 for v in values) or values[1]<0 or values[3]<0 or not isinstance(x.get("fonte"),str) or not x["fonte"].strip():raise ValueError
            n,t,m,u=map(lambda v:Decimal(str(v)),values)
            lo,hi=m-u,m+u;lower,upper=n-t,n+t
            state="dentro" if lower<=lo and hi<=upper else "fora" if hi<lower or lo>upper else "indeterminado"
            items.append({"id":ident,"estado":state,"intervalo_documental_mm":[float(lo),float(hi)]})
        except (KeyError,ValueError,TypeError,AttributeError):
            valid=False;state="indeterminado";items.append({"id":x.get("id") if isinstance(x,dict) else None,"estado":state,"reason":"documentação inválida"})
        summary[state]+=1
    return {"valido":valid and bool(rows),"todos_dentro":valid and bool(rows) and summary["dentro"]==len(rows),"resumo":summary,"itens":items,"backend":"local_independent","scope":"documentary_interval_only"}
def inventory(data):
    if pecas_rastreaveis is not None:return pecas_rastreaveis.executar(data)
    def counts(rows):
        d={}
        for r in rows:
            k,n=r["id"],r["quantidade"]
            if type(k) is not str or not k.strip() or k in d or type(n) is not int or n<0:raise ValueError
            d[k]=n
        return d
    try:a,b=counts(data["ficha"]),counts(data["inventario"])
    except (ValueError,TypeError,KeyError):return {"consistente":False,"faltam_total":None,"backend":"local_independent","reason":"inventário inválido/duplicado"}
    dif=[{"id":k,"faltam":max(0,a.get(k,0)-b.get(k,0)),"excesso":max(0,b.get(k,0)-a.get(k,0))} for k in sorted(a.keys()|b.keys())]
    missing=sum(x["faltam"] for x in dif);extra=sum(x["excesso"] for x in dif)
    return {"consistente":missing==0 and extra==0,"faltam_total":missing,"excesso_total":extra,"itens":dif,"backend":"local_independent","scope":"declared_inventory_only"}
def passive(data):
    if trama_passiva is not None:return trama_passiva.executar(data)
    rows=data["componentes"];nets=defaultdict(list);graph=defaultdict(set);refs=set()
    try:
        if not rows:raise ValueError
        for x in rows:
            ref,kind,val,unit,ends=(x[k] for k in ("ref","tipo","valor","unidade","terminais"))
            if type(ref) is not str or not ref or ref in refs or kind not in ("R","L","C") or unit!={"R":"ohm","L":"H","C":"F"}[kind] or not finite(val) or val<=0 or type(ends) is not list or len(ends)!=2 or any(type(e) is not str or not e.strip() for e in ends) or ends[0]==ends[1]:raise ValueError
            refs.add(ref);a,b=ends;nets[a].append(ref);nets[b].append(ref);graph[a].add(b);graph[b].add(a)
    except (KeyError,ValueError,TypeError,AttributeError):return {"consistente":False,"redes":{},"ilhas":[],"backend":"local_independent","reason":"netlist documental inválida"}
    islands=[];left=set(nets)
    while left:
        stack=[min(left)];seen=set()
        while stack:
            x=stack.pop()
            if x in seen:continue
            seen.add(x);stack+=list(graph[x]-seen)
        left-=seen;islands.append(sorted(seen))
    return {"consistente":True,"redes":dict(nets),"ilhas":islands,"backend":"local_independent","scope":"passive_symbolic_document_only"}
