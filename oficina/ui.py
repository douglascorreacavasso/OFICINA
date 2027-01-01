import tkinter as tk
from tkinter import ttk,filedialog
from pathlib import Path
import dataclasses,json
from .project import fixture,Piece,validate
from .cad_adapter import export_obj
from .simulation import run,verify_report
from .report import save_project,load_project,export_report
from .catalog import appliances,robot_references,mechanisms
from .chips import catalog,sketch,preview,compile_receipt,export_sketch,export_receipt
from .reverse_model import fixture_reverse,command,export as export_reverse,export_annotation
BG='#0d192e';PANEL='#1b2841';TEXT='#ecf7ff';NEON='#8ef0cc'
class App:
    def __init__(self,root):
        self.root=root;self.project=fixture();self.result=None;self.sketch=None;self.chip_receipt=None
        root.title('OFICINA • Desenvolvimento civil virtual');root.geometry('1240x740');root.minsize(900,620);root.configure(bg=BG);root.overrideredirect(True)
        bar=tk.Frame(root,bg=PANEL);bar.pack(fill='x')
        try:
            self.icon=tk.PhotoImage(file=str(Path(__file__).resolve().parents[1]/'assets'/'P05-ICON.png'));root.iconphoto(True,self.icon);tk.Label(bar,image=self.icon,bg=PANEL).pack(side='left',padx=12)
        except tk.TclError:
            self.icon=None;tk.Label(bar,text='OF',fg=NEON,bg=PANEL).pack(side='left',padx=12)
        title=tk.Label(bar,text='OFICINA • Mecânica, eletrônica e lógica virtual',bg=PANEL,fg=NEON,font=('Segoe UI',18,'bold'));title.pack(side='left',pady=8)
        def start(e):self.drag=(e.x_root-root.winfo_x(),e.y_root-root.winfo_y())
        def move(e):
            if hasattr(self,'drag'):root.geometry(f'+{e.x_root-self.drag[0]}+{e.y_root-self.drag[1]}')
        title.bind('<ButtonPress-1>',start);title.bind('<B1-Motion>',move)
        tk.Button(bar,text='×',command=root.destroy,bg=PANEL,fg=TEXT,bd=0,font=('Segoe UI',16)).pack(side='right',padx=10);tk.Button(bar,text='□',command=self.toggle_size,bg=PANEL,fg=TEXT,bd=0,font=('Segoe UI',14)).pack(side='right');tk.Button(bar,text='−',command=self.minimise,bg=PANEL,fg=TEXT,bd=0,font=('Segoe UI',14)).pack(side='right');root.bind('<Map>',self.restore)
        s=ttk.Style(root);s.theme_use('clam');s.configure('TNotebook',background=BG,borderwidth=0);s.configure('TNotebook.Tab',background=PANEL,foreground=TEXT,padding=(12,10));s.map('TNotebook.Tab',background=[('selected',NEON)],foreground=[('selected',BG)]);s.configure('TFrame',background=BG);s.configure('TLabel',background=BG,foreground=TEXT,font=('Segoe UI',10));s.configure('TButton',background=PANEL,foreground=TEXT,padding=7);s.map('TButton',background=[('active','#38546c')]);s.configure('Treeview',background=PANEL,fieldbackground=PANEL,foreground=TEXT,rowheight=27);s.configure('Treeview.Heading',background='#28405c',foreground=TEXT)
        self.tabs=ttk.Notebook(root);self.tabs.pack(fill='both',expand=True,padx=18,pady=12);self.design,self.circuit,self.sim,self.refs,self.chips,self.reverse=[ttk.Frame(self.tabs) for _ in range(6)]
        for t,n in [(self.design,'01 Projeto e peças'),(self.circuit,'02 Circuito & lógica'),(self.sim,'03 Simulação & relatório'),(self.refs,'04 Catálogos civis'),(self.chips,'05 Chips / esboço'),(self.reverse,'06 Engenharia reversa')]:self.tabs.add(t,text=n)
        self.status=tk.StringVar(value='Somente virtual. Não monta, grava chips ou controla equipamento.');ttk.Label(root,textvariable=self.status).pack(anchor='w',padx=18,pady=(0,10))
        self.build_design();self.build_circuit();self.build_sim();self.build_refs();self.build_chips();self.build_reverse();self.refresh_project()
        from .recycling_ui import mount
        self.recycling=ttk.Frame(self.tabs);self.tabs.add(self.recycling,text="07 Reciclagem 3D");mount(self,self.recycling)
        from .anatomia_ui import mount as mount_anatomia
        self.anatomia=ttk.Frame(self.tabs);self.tabs.add(self.anatomia,text="08 Anatomia industrial");mount_anatomia(self,self.anatomia)
        from .reference_mesh_ui import mount as mount_reference_mesh
        self.reference_mesh=ttk.Frame(self.tabs);self.tabs.add(self.reference_mesh,text="09 Malha STL/OBJ");mount_reference_mesh(self,self.reference_mesh)
    def toggle_size(self):
        if getattr(self,'maximized',False):self.root.geometry('1240x740');self.maximized=False
        else:self.root.geometry(f'{self.root.winfo_screenwidth()}x{self.root.winfo_screenheight()}+0+0');self.maximized=True
    def minimise(self):self.root.overrideredirect(False);self.root.iconify()
    def restore(self,e):
        if e.widget==self.root and self.root.state()=='normal':self.root.overrideredirect(True)
    def text(self,parent,height=10):return tk.Text(parent,bg=PANEL,fg=TEXT,font=('Consolas',10),height=height,wrap='word')
    def settext(self,w,v,readonly=False):
        w.configure(state='normal');w.delete('1.0','end');w.insert('1.0',v)
        if readonly:w.configure(state='disabled')
    def build_design(self):
        tools=ttk.Frame(self.design,padding=12);tools.pack(side='left',fill='y')
        self.piece_tree=ttk.Treeview(tools,columns=('id','size'),show='headings',height=6);self.piece_tree.heading('id',text='Peça');self.piece_tree.heading('size',text='Tamanho virtual');self.piece_tree.column('id',width=85);self.piece_tree.column('size',width=150);self.piece_tree.pack(fill='x');self.piece_tree.bind('<<TreeviewSelect>>',self.pick)
        self.fields={}
        for k,label,value in [('id','ID','novo'),('desc','Descrição','Bloco virtual'),('pos','Posição x,y,z','0,0,30'),('size','Dimensão x,y,z','20,20,10'),('mat','Material declarado','virtual')]:
            ttk.Label(tools,text=label).pack(anchor='w',pady=(4,0));v=tk.StringVar(value=value);self.fields[k]=v;ttk.Entry(tools,textvariable=v).pack(fill='x')
        self.edit_button=ttk.Button(tools,text='Adicionar/atualizar peça virtual',command=self.edit_piece);self.edit_button.pack(fill='x',pady=5)
        ttk.Button(tools,text='Remover peça selecionada',command=self.remove_piece).pack(fill='x')
        ttk.Button(tools,text='Salvar rascunho JSON',command=lambda:self.project_io('save')).pack(fill='x',pady=4)
        ttk.Button(tools,text='Abrir rascunho virtual JSON',command=lambda:self.project_io('load')).pack(fill='x')
        ttk.Button(tools,text='Exportar geometria OBJ virtual',command=lambda:self.project_io('obj')).pack(fill='x',pady=4)
        right=ttk.Frame(self.design,padding=12);right.pack(fill='both',expand=True)
        self.canvas=tk.Canvas(right,bg=PANEL,highlightthickness=0);self.canvas.pack(fill='both',expand=True);self.canvas.bind('<Configure>',lambda _:self.redraw())
        ttk.Label(right,text='Caixas paramétricas em projeção isométrica. Dados virtuais em mm; não CAD de fabricação.',wraplength=700).pack(anchor='w',pady=6)
    def refresh_project(self):
        self.piece_tree.delete(*self.piece_tree.get_children())
        for x in self.project.pieces:self.piece_tree.insert('','end',iid=x.id,values=(x.id,' × '.join(str(v) for v in x.size)))
        self.settext(self.circuit_text,json.dumps(list(self.project.components),ensure_ascii=False,indent=2))
        self.settext(self.firmware_text,json.dumps(self.project.firmware,ensure_ascii=False,indent=2))
        self.settext(self.measure_text,json.dumps(list(self.project.measurements),ensure_ascii=False,indent=2))
        self.redraw()
    def redraw(self):
        c=self.canvas;c.delete('all');w=max(500,c.winfo_width());h=max(360,c.winfo_height());points=[]
        def iso(x,y,z):return x-.5*y,.38*(x+y)-z
        for p in self.project.pieces:
            x,y,z=p.position;a,b,d=p.size;points.extend(iso(x+i,y+j,z+k) for i in (0,a) for j in (0,b) for k in (0,d))
        xx,yy=zip(*points);scale=min((w-90)/max(1,max(xx)-min(xx)),(h-80)/max(1,max(yy)-min(yy)));ox=(w-scale*(min(xx)+max(xx)))/2;oy=(h-scale*(min(yy)+max(yy)))/2
        def q(x,y,z):a,b=iso(x,y,z);return (ox+a*scale,oy+b*scale)
        colors=['#4f8496','#729ca8','#69bca6','#b8a6d4']
        for i,p in enumerate(self.project.pieces):
            x,y,z=p.position;a,b,d=p.size;v=[q(x,y,z),q(x+a,y,z),q(x+a,y+b,z),q(x,y+b,z),q(x,y,z+d),q(x+a,y,z+d),q(x+a,y+b,z+d),q(x,y+b,z+d)]
            for face in [(0,1,5,4),(1,2,6,5),(4,5,6,7)]:
                c.create_polygon(*[coord for k in face for coord in v[k]],fill=colors[i%4],outline=NEON,width=1)
            c.create_text(*q(x+a/2,y+b/2,z+d),text=p.id,fill=TEXT)
        c.create_text(10,10,text='CENA VIRTUAL • caixas AABB',fill=NEON,anchor='nw')
    def pick(self,e=None):
        sel=self.piece_tree.selection()
        if sel:
            p=next(x for x in self.project.pieces if x.id==sel[0])
            for k,v in [('id',p.id),('desc',p.description),('pos',','.join(map(str,p.position))),('size',','.join(map(str,p.size))),('mat',p.material)]:self.fields[k].set(v)
    def apply_pieces(self,parts):
        b=tuple({'id':x.id,'quantidade':1,'descricao':x.description,'fonte':x.source} for x in parts);inventory=tuple({'id':x.id,'quantidade':1} for x in parts)
        p=dataclasses.replace(self.project,pieces=tuple(parts),bom=b,inventory=inventory);validate(p);self.project=p;self.refresh_project();self.status.set('Rascunho atualizado; resultado anterior preservado até simular.')
    def edit_piece(self):
        try:
            f={k:v.get() for k,v in self.fields.items()};x=Piece(f['id'],f['desc'],tuple(map(float,f['pos'].split(','))),tuple(map(float,f['size'].split(','))),f['mat'],'edicao virtual declarada')
            parts=[p for p in self.project.pieces if p.id!=x.id]+[x];self.apply_pieces(parts)
        except (ValueError,TypeError) as e:self.status.set(str(e))
    def remove_piece(self):
        sel=self.piece_tree.selection()
        if not sel:return
        try:self.apply_pieces([p for p in self.project.pieces if p.id!=sel[0]])
        except ValueError as e:self.status.set(str(e))
    def project_io(self,mode):
        ext='.obj' if mode=='obj' else '.json';fn=filedialog.askopenfilename(filetypes=[('JSON virtual','*.json')]) if mode=='load' else filedialog.asksaveasfilename(defaultextension=ext,filetypes=[(ext,ext)])
        if not fn:return
        try:
            if mode=='load':self.project=load_project(fn);self.refresh_project()
            elif mode=='obj':export_obj(self.project,fn)
            else:save_project(self.project,fn)
            self.status.set('Operação local concluída; nenhuma saída para hardware.')
        except (ValueError,OSError,KeyError,TypeError) as e:self.status.set(str(e))
    def build_circuit(self):
        row=ttk.Frame(self.circuit,padding=12);row.pack(fill='both',expand=True)
        l=ttk.Frame(row);l.pack(side='left',fill='both',expand=True);r=ttk.Frame(row);r.pack(side='right',fill='both',expand=True,padx=(12,0))
        ttk.Label(l,text='Netlist R/C/L documental, sem energia real').pack(anchor='w');self.circuit_text=self.text(l);self.circuit_text.pack(fill='both',expand=True)
        ttk.Label(r,text='Manifesto de estados textuais (não firmware físico)').pack(anchor='w');self.firmware_text=self.text(r);self.firmware_text.pack(fill='both',expand=True)
        self.commit_button=ttk.Button(self.circuit,text='Validar rascunho e simular virtualmente →',command=self.run_sim);self.commit_button.pack(anchor='e',padx=12,pady=8)
    def build_sim(self):
        ttk.Label(self.sim,text='Medidas e tolerâncias declaradas (fixture virtual)').pack(anchor='w',padx=12)
        self.measure_text=self.text(self.sim,5);self.measure_text.pack(fill='x',padx=12,pady=4)
        self.report_text=self.text(self.sim);self.report_text.pack(fill='both',expand=True,padx=12,pady=8);self.report_text.configure(state='disabled')
        row=ttk.Frame(self.sim);row.pack(fill='x',padx=12)
        self.sim_button=ttk.Button(row,text='Simular e verificar',command=self.run_sim);self.sim_button.pack(side='left');ttk.Button(row,text='Exportar relatório JSON',command=self.save_report).pack(side='left',padx=10)
    def current_draft(self):
        return dataclasses.replace(self.project,components=tuple(json.loads(self.circuit_text.get('1.0','end'))),firmware=json.loads(self.firmware_text.get('1.0','end')),measurements=tuple(json.loads(self.measure_text.get('1.0','end'))))
    def run_sim(self):
        try:
            p=self.current_draft()
            result=run(p);self.project=p;self.result=result;self.settext(self.report_text,json.dumps(result,ensure_ascii=False,indent=2),True);self.tabs.select(self.sim);self.status.set(result['state']+' • virtual, não homologação física')
        except (ValueError,TypeError,KeyError,AttributeError) as e:self.status.set(str(e)+' | resultado anterior preservado')
    def save_report(self):
        if self.result is None:self.status.set('Simule antes');return
        try:
            if not verify_report(self.current_draft(),self.result):raise ValueError('Rascunho/recibo divergente; simule novamente antes de exportar')
            fn=filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('JSON','.json')])
            if fn:
                if not verify_report(self.current_draft(),self.result):raise ValueError('Rascunho alterado; simule novamente')
                export_report(self.result,fn);self.status.set('Relatório virtual verificado e exportado')
        except (ValueError,OSError,TypeError,KeyError,AttributeError) as e:self.status.set(str(e))
    def build_refs(self):
        self.refs_notebook=ttk.Notebook(self.refs);self.refs_notebook.pack(fill="both",expand=True)
        self.refs_catalog=ttk.Frame(self.refs_notebook);self.refs_fecho=ttk.Frame(self.refs_notebook)
        self.refs_notebook.add(self.refs_catalog,text="Catalogo e mecanismos");self.refs_notebook.add(self.refs_fecho,text="Fecho esferico (estudo)")
        from .fecho_esferico_ui import mount as mount_fecho
        mount_fecho(self,self.refs_fecho)
        l=ttk.Frame(self.refs_catalog,padding=12);l.pack(side='left',fill='y');self.refs_list=tk.Listbox(l,bg=PANEL,fg=TEXT,width=33,height=24,selectbackground='#315875');self.refs_list.pack(fill='y',expand=True);self.reference_items=appliances()+robot_references()+mechanisms()
        for q in self.reference_items:self.refs_list.insert('end',q['name'])
        self.refs_text=self.text(self.refs_catalog);self.refs_text.pack(fill='both',expand=True,padx=12,pady=12);self.refs_text.configure(state='disabled');self.refs_list.bind('<<ListboxSelect>>',self.show_reference)
    def show_reference(self,e=None):
        s=self.refs_list.curselection()
        if s:self.settext(self.refs_text,json.dumps(self.reference_items[s[0]],ensure_ascii=False,indent=2),True)
    def build_chips(self):
        l=ttk.Frame(self.chips,padding=12);l.pack(side='left',fill='y');self.board=tk.StringVar(value='Arduino UNO R3');ttk.Label(l,text='Família / placa documentada').pack(anchor='w')
        ttk.Combobox(l,textvariable=self.board,values=[x['board'] for x in catalog()],state='readonly',width=27).pack(fill='x')
        self.limit=tk.StringVar(value='8');ttk.Label(l,text='Limite contador virtual (1–100)').pack(anchor='w',pady=(10,0));ttk.Entry(l,textvariable=self.limit).pack(fill='x')
        self.sketch_button=ttk.Button(l,text='Gerar esboço sem I/O',command=self.make_sketch);self.sketch_button.pack(fill='x',pady=8)
        self.preview_button=ttk.Button(l,text='Simular contador virtual',command=self.preview_sketch);self.preview_button.pack(fill='x')
        self.compile_button=ttk.Button(l,text='Verificar compilação disponível',command=self.compile_check);self.compile_button.pack(fill='x',pady=8)
        ttk.Button(l,text='Exportar esboço .ino',command=lambda:self.save_chip(False)).pack(fill='x')
        ttk.Button(l,text='Exportar recibo JSON',command=lambda:self.save_chip(True)).pack(fill='x',pady=4)
        ttk.Label(l,text='Sem toolchain/core pinado: bloqueado\nSem upload, pinagem ou acesso físico',wraplength=250).pack(anchor='w')
        r=ttk.Frame(self.chips,padding=12);r.pack(fill='both',expand=True)
        self.chip_source=self.text(r,8);self.chip_source.pack(fill='x');self.chip_source.configure(state='disabled')
        self.chip_result=self.text(r,12);self.chip_result.pack(fill='both',expand=True,pady=10);self.chip_result.configure(state='disabled')
    def make_sketch(self):
        try:self.sketch=sketch(self.board.get(),int(self.limit.get()));self.settext(self.chip_source,self.sketch['code'],True);self.settext(self.chip_result,json.dumps({k:v for k,v in self.sketch.items() if k!='code'},ensure_ascii=False,indent=2),True);self.status.set('Esboço aritmético virtual, sem I/O.')
        except ValueError as e:self.status.set(str(e))
    def preview_sketch(self):
        if self.sketch is None:self.status.set('Gere esboço antes');return
        try:self.settext(self.chip_result,json.dumps(preview(self.sketch),ensure_ascii=False,indent=2),True);self.status.set('Simulação matemática, não execução MCU.')
        except ValueError as e:self.status.set(str(e))
    def compile_check(self):
        if self.sketch is None:self.status.set('Gere esboço antes');return
        self.chip_receipt=compile_receipt(self.sketch);self.settext(self.chip_result,json.dumps(self.chip_receipt,ensure_ascii=False,indent=2),True);self.status.set('Compilação bloqueada: toolchain não verificado.')
    def save_chip(self,receipt):
        value=self.chip_receipt if receipt else self.sketch
        if value is None:self.status.set('Gere esboço/recibo antes');return
        ext='.json' if receipt else '.ino';fn=filedialog.asksaveasfilename(defaultextension=ext,filetypes=[(ext,ext)])
        if fn:
            try:(export_receipt if receipt else export_sketch)(value,fn);self.status.set('Artefato virtual exportado; sem execução ou upload.')
            except (ValueError,OSError) as e:self.status.set(str(e))
    def build_reverse(self):
        self.reverse_study=fixture_reverse();self.reverse_selected=None
        left=ttk.Frame(self.reverse,padding=12);left.pack(side='left',fill='y')
        ttk.Label(left,text='Regiões (hipótese ou desconhecida)').pack(anchor='w')
        self.reverse_list=tk.Listbox(left,bg=PANEL,fg=TEXT,width=37,height=13,selectbackground='#315875');self.reverse_list.pack(fill='x')
        self.reverse_list.bind('<<ListboxSelect>>',self.reverse_pick)
        ttk.Label(left,text='Sem foto ou escala: não reconstruído',wraplength=260).pack(anchor='w',pady=6)
        ttk.Button(left,text='Exportar proxies retrofit OBJ',command=lambda:self.reverse_export('retrofit')).pack(fill='x')
        ttk.Button(left,text='Exportar proxies completos OBJ',command=lambda:self.reverse_export('full')).pack(fill='x',pady=4)
        ttk.Button(left,text='Exportar anotações JSON',command=lambda:self.reverse_export('notes')).pack(fill='x')
        right=ttk.Frame(self.reverse,padding=12);right.pack(fill='both',expand=True)
        self.reverse_details=self.text(right,9);self.reverse_details.pack(fill='both',expand=True);self.reverse_details.configure(state='disabled')
        self.reverse_chat=self.text(right,7);self.reverse_chat.pack(fill='both',expand=True,pady=6);self.settext(self.reverse_chat,'OFICINA: posso listar regiões, selecionar ID, marcar hipótese/desconhecida, separar retrofit e anotar. Não inferimos geometria oculta.\n',True)
        self.reverse_prompt=tk.StringVar();e=ttk.Entry(right,textvariable=self.reverse_prompt);e.pack(fill='x');e.bind('<Return>',lambda _:self.reverse_command())
        self.reverse_button=ttk.Button(right,text='Enviar anotação / comando',command=self.reverse_command);self.reverse_button.pack(anchor='e',pady=4)
        self.reverse_refresh()
    def reverse_refresh(self):
        self.reverse_list.delete(0,'end')
        for i,x in enumerate(self.reverse_study.regions):
            self.reverse_list.insert('end',x.id+' | '+x.state+(' | retrofit' if x.retrofit else ''))
            if x.id==self.reverse_selected:self.reverse_list.selection_set(i)
        if self.reverse_selected:
            x=next(r for r in self.reverse_study.regions if r.id==self.reverse_selected);self.settext(self.reverse_details,json.dumps(dataclasses.asdict(x),ensure_ascii=False,indent=2),True)
        else:self.settext(self.reverse_details,'Duas esferas: apenas 8 proxies e regiões conceituais, sem foto/calibração. Posição e dimensão arbitrárias; nenhuma impressão aprovada.',True)
    def reverse_pick(self,e=None):
        sel=self.reverse_list.curselection()
        if sel:
            x=self.reverse_study.regions[sel[0]];self.reverse_selected=x.id;self.settext(self.reverse_details,json.dumps(dataclasses.asdict(x),ensure_ascii=False,indent=2),True)
    def reverse_command(self):
        text=self.reverse_prompt.get()
        try:
            self.reverse_study,self.reverse_selected,response=command(self.reverse_study,self.reverse_selected,text);self.reverse_refresh();self.status.set(response)
        except ValueError as e:response=str(e);self.status.set(response)
        self.reverse_chat.configure(state='normal');self.reverse_chat.insert('end','Você: '+text+'\nOFICINA: '+response+'\n');self.reverse_chat.see('end');self.reverse_chat.configure(state='disabled');self.reverse_prompt.set('')
    def reverse_export(self,mode):
        ext='.json' if mode=='notes' else '.obj';fn=filedialog.asksaveasfilename(defaultextension=ext,filetypes=[(ext,ext)])
        if fn:
            try:
                if mode=='notes':export_annotation(self.reverse_study,fn);self.status.set('Anotações exportadas; não treinamento.')
                else:r=export_reverse(self.reverse_study,fn,mode);self.status.set(f'Exportado {len(r["regions"])} proxies sem escala; não imprimir como peça real.')
            except (ValueError,OSError) as e:self.status.set(str(e))
def main():
    root=tk.Tk();App(root);root.mainloop()
