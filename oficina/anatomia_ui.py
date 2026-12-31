"""P34 auxiliary tab in OFICINA, same project; no source collection."""
import tkinter as tk
from tkinter import ttk,filedialog
import json
from .anatomia_industrial import from_project,from_reverse,inspect,review,export_report
def mount(app,frame):
    tools=ttk.Frame(frame,padding=12);tools.pack(side="left",fill="y")
    body=ttk.Frame(frame,padding=12);body.pack(fill="both",expand=True)
    ttk.Label(tools,text="Árvore documental civil",wraplength=275).pack(anchor="w")
    info=ttk.Label(tools,text="Somente fixture virtual; desconhecido não é observado.",wraplength=275);info.pack(anchor="w",pady=4)
    app.anatomia_tree=ttk.Treeview(tools,columns=("state","material"),show="tree headings",height=16)
    for col,title,size in [("#0","Nó / montagem",190),("state","Estado",130),("material","Material",100)]:
        app.anatomia_tree.heading(col,text=title);app.anatomia_tree.column(col,width=size,anchor="w")
    app.anatomia_tree.pack(fill="both",expand=True)
    app.anatomia_record=None;app.anatomia_report=None
    app.anatomia_output=app.text(body,14);app.anatomia_output.pack(fill="both",expand=True)
    def refresh():
        r=app.anatomia_record;report=inspect(r);app.anatomia_report=report
        tree=app.anatomia_tree;tree.delete(*tree.get_children())
        pending=list(r["nodes"]);inserted=set()
        while pending:
            for n in pending[:]:
                if n["parent"] is None or n["parent"] in inserted:
                    tree.insert(n["parent"] or "","end",iid=n["id"],text=n["id"],values=(n["state"],n["material"]),open=True)
                    inserted.add(n["id"]);pending.remove(n)
        summary={"origem":r["source_sha256"],"revisão":r["revision"],"contagem_declarada_fixture":report["confirmed_fixture_part_counts"],"hipóteses":report["hypothetical_part_counts"],"regiões_não_observadas":report["unobserved_nodes"],"BOM":report["tree_bom_reconciliation"],"inventário":report["expected_inventory_reconciliation"],"tolerâncias":report["documented_tolerance"],"enlaces_dimensionais":report["dimension_links"],"geometria":report["geometry"],"material_verificado":False,"fabricação_autorizada":False}
        app.settext(app.anatomia_output,json.dumps(summary,ensure_ascii=False,indent=2),True)
    def load(mode):
        try:
            r=from_project(app.project) if mode=="project" else from_reverse(app.reverse_study)
            app.anatomia_record=r;refresh();app.status.set("Anatomia: estrutura declarada, sem observação física.")
        except (ValueError,TypeError,KeyError) as e:app.status.set("Anatomia: "+str(e))
    def adjust(action):
        sel=app.anatomia_tree.selection()
        if not sel or app.anatomia_record is None:app.status.set("Selecione região/peça");return
        try:
            nxt=review(app.anatomia_record,sel[0],action)
            app.anatomia_record=nxt;refresh();app.anatomia_tree.selection_set(sel[0]);app.status.set("Revisão documental registrada; nenhuma observação promovida.")
        except (ValueError,TypeError,KeyError) as e:app.status.set("Revisão recusada: "+str(e))
    def export():
        if app.anatomia_record is None:return
        target=filedialog.asksaveasfilename(defaultextension=".json",filetypes=[("JSON documental",".json")])
        if target:
            try:export_report(app.anatomia_record,target);app.status.set("Relatório com proveniência e cadeia de revisão exportado.")
            except (ValueError,OSError) as e:app.status.set(str(e))
    app.anatomia_project_button=ttk.Button(tools,text="Carregar projeto virtual atual",command=lambda:load("project"));app.anatomia_project_button.pack(fill="x",pady=3)
    app.anatomia_reverse_button=ttk.Button(tools,text="Carregar estudo reverso atual",command=lambda:load("reverse"));app.anatomia_reverse_button.pack(fill="x",pady=3)
    app.anatomia_review_button=ttk.Button(tools,text="Marcar região desconhecida",command=lambda:adjust("mark_unknown"));app.anatomia_review_button.pack(fill="x",pady=3)
    ttk.Button(tools,text="Marcar hipótese",command=lambda:adjust("mark_hypothesis")).pack(fill="x",pady=3)
    ttk.Button(tools,text="Exportar relatório JSON",command=export).pack(fill="x",pady=3)
    load("project")
