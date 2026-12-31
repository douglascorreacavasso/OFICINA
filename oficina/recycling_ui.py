
"""Seventh OFICINA desk, preserving base P05 layouts and code."""
import tkinter as tk
from tkinter import ttk,filedialog
import json
from . import recycling as R
from .ui import BG,PANEL,TEXT,NEON
def mount(app,parent):
 left=ttk.Frame(parent,padding=12);left.pack(side='left',fill='y')
 right=ttk.Frame(parent,padding=12);right.pack(fill='both',expand=True)
 ttk.Label(left,text='Arquiteturas virtuais de reciclagem',font=('Segoe UI',12,'bold')).pack(anchor='w')
 lst=tk.Listbox(left,bg=PANEL,fg=TEXT,selectbackground='#356b68',height=5,width=39,exportselection=False)
 for x in R.MODELS.values():lst.insert('end',x['title'])
 lst.pack(fill='x',pady=6);lst.selection_set(0)
 ttk.Label(left,text='Cenário sintético de revisão').pack(anchor='w')
 situation=tk.StringVar(value='nominal');sc=ttk.Combobox(left,textvariable=situation,values=('nominal','missing','outside','uncertain','unknown_material','guard_unknown','emergency','latched'),state='readonly',width=27);sc.pack(fill='x',pady=4)
 ttk.Label(left,text='Fixtures, não operação ou acionamento real.\nIntertravamentos são requisitos documentais,\nnunca permissões para ligar máquinas.').pack(anchor='w',pady=6)
 canvas=tk.Canvas(right,bg=PANEL,height=140,highlightthickness=0);canvas.pack(fill='x')
 box=ttk.Frame(right);box.pack(fill='both',expand=True)
 tree=ttk.Treeview(box,columns=('stage','role','input','output','source'),show='headings',height=7)
 for key,t,w in (('stage','Bloco funcional',180),('role','Papel / hipótese',235),('input','Entrada',130),('output','Saída',130),('source','Fonte',95)):tree.heading(key,text=t);tree.column(key,width=w,minwidth=80,stretch=True)
 tree.pack(fill='both',expand=True)
 info=app.text(right,10);info.pack(fill='both',expand=True,pady=(6,0))
 def key():return list(R.MODELS)[lst.curselection()[0] if lst.curselection() else 0]
 def run():
  k=key();s=situation.get();g={x:True for x in R.GATES}
  if s=='guard_unknown':g['protecao_enclausurada']=None
  tele=None if k=='precious' else R.telemetry_fixture(s if s in ('nominal','missing','outside','uncertain') else 'nominal')
  r=R.evaluate(k,g,tele,emergency=s=='emergency',latched=s=='latched',material='unknown' if s=='unknown_material' else 'synthetic_known')
  app.recycling_result=r;z=r['telemetry']
  desc=' | '.join(m['name'] for m in R.model(k)['stages'])
  text='ESTADO VIRTUAL: '+r['state']+'\nComponentes: '+str(r['stages'])+' blocos funcionais; BOM proxy confere: '+str(r['inventory_matches_proxy'])+'\nTelemetria fictícia: '+json.dumps(z,ensure_ascii=False)+'\nGates pendentes: '+', '.join(r['unresolved_gates'])+'\nZERO comandos, fabricação ou validação física.\nFontes:\n'+'\n'.join(x['url']+' — '+x['rights'] for x in r['source_references'].values())
  app.settext(info,text,True);app.status.set('Reciclagem 3D • '+r['state']+' • não fabricável')
 def draw(_=None):
  k=key();m=R.model(k);rows=m['stages'];canvas.delete('all')
  width=max(canvas.winfo_width(),650);step=(width-22)/len(rows)
  canvas.create_text(12,13,text=m['title']+' — DIAGRAMA ABSTRATO, SEM ESCALA',anchor='w',fill=NEON,font=('Segoe UI',11,'bold'))
  for i,v in enumerate(rows):
   x=11+i*step;y=49
   if i:canvas.create_line(x-10,y+30,x,y+30,fill=NEON,width=2,arrow='last')
   canvas.create_rectangle(x,y,x+step-12,y+63,fill='#142b42',outline=NEON)
   canvas.create_text(x+(step-12)/2,y+31,text=v['name'],width=max(45,step-20),fill=TEXT,font=('Segoe UI',9),justify='center')
  tree.delete(*tree.get_children())
  for s in rows:tree.insert('','end',iid=s['id'],values=(s['name'],s['role'],s['input'],s['output'],s['source']))
  run()
 def detail(_=None):
  sel=tree.selection()
  if not sel:return
  row=next(x for x in R.model(key())['stages'] if x['id']==sel[0]);src=R.SOURCE[row['source']]
  app.settext(info,'Papel: '+row['name']+'\n'+row['role']+'\nMaterial de referência: '+row['material_role']+'\nSubcomponentes funcionais propostos: '+', '.join(x['role'] for x in row['component_roles'])+'\nPeça/quantidade real: desconhecidas. Sem geometria de construção.\nFonte: '+src['url']+'\n'+src['rights']+'\n'+src['fact'],True)
 def save(mode):
  fn=filedialog.asksaveasfilename(parent=parent,defaultextension='.obj' if mode=='obj' else '.json',filetypes=[('Proxy OBJ sem escala','*.obj')] if mode=='obj' else [('JSON documental','*.json')])
  if not fn:return
  try:
   if mode=='obj':R.export_proxy(key(),fn)
   else:
    run();payload={'model':R.model(key()),'report':app.recycling_result}
    with open(fn,'x',encoding='utf-8') as f:json.dump(payload,f,ensure_ascii=False,indent=2)
   app.status.set('Exportação virtual, sem sobrescrever. Nenhuma fabricação aprovada.')
  except Exception as e:app.status.set(str(e))
 app.recycling_button=ttk.Button(left,text='Avaliar cenário virtual',command=run);app.recycling_button.pack(fill='x',pady=6)
 ttk.Button(left,text='Exportar relatório documental',command=lambda:save('json')).pack(fill='x')
 ttk.Button(left,text='Exportar OBJ proxy sem escala',command=lambda:save('obj')).pack(fill='x',pady=5)
 app.recycling_list=lst;app.recycling_scenario=situation;app.recycling_tree=tree;app.recycling_canvas=canvas;app.recycling_info=info
 lst.bind('<<ListboxSelect>>',draw);tree.bind('<<TreeviewSelect>>',detail);canvas.bind('<Configure>',draw);draw()
