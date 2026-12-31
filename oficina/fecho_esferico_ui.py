import tkinter as tk
import math
from tkinter import ttk
from .fecho_esferico import Study,assess,assess_receded,section,step,status,shell_samples,transform
def mount(app,frame):
    left=ttk.Frame(frame,padding=12);left.pack(side='left',fill='y')
    body=ttk.Frame(frame,padding=12);body.pack(fill='both',expand=True)
    ttk.Label(left,text='Duas metades esféricas — estudo virtual\nSem foto ou medidas do seu objeto.',wraplength=250).pack(anchor='w')
    mode=tk.StringVar(value='eixo interno hipotético');angle=tk.DoubleVar(value=30)
    ttk.Label(left,text='Hipótese do eixo').pack(anchor='w')
    ttk.Combobox(left,textvariable=mode,values=('eixo interno hipotético','controle tangente ideal','recuado: elevar e girar (ideal)'),state='readonly').pack(fill='x')
    ttk.Label(left,text='Ângulo da seção (graus, sintético)').pack(anchor='w')
    ttk.Scale(left,variable=angle,from_=0,to=90,orient='horizontal').pack(fill='x')
    app.fecho_canvas=tk.Canvas(body,bg='#1b2841',highlightthickness=0);app.fecho_canvas.pack(fill='both',expand=True)
    app.fecho_latch='OPEN';app.fecho_info=ttk.Label(left,wraplength=250);app.fecho_info.pack(fill='x',pady=8)
    app.fecho_scan=None
    def spec():return Study(pivot_fraction=-1.0 if mode.get().startswith('controle') else -.8)
    def receded():return mode.get().startswith('recuado')
    def draw(*_):
        c=app.fecho_canvas;c.delete('all');w=max(320,c.winfo_width());h=max(320,c.winfo_height());s=spec();sec=section(s,float(angle.get()),.25 if receded() else 0);scale=min(w,h)*.21
        def xy(p):return (w*.58+p[0]*scale,h*.68-p[1]*scale)
        for k,color in [('lower','#375f85'),('upper','#5c90a5')]:
            c.create_polygon(*[z for p in sec[k] for z in xy(p)],fill=color,outline='#8ef0cc',width=2,tags=k)
        # Mark actual sampled section penetration at the displayed pose; no 3D collision claim.
        eps=s.radius*1e-6;inner=s.radius*(1-s.wall_fraction)
        for a,b in shell_samples(s):
            X,Z=transform(a,b,float(angle.get()),s);Z+=s.radius*(.25 if receded() else 0)
            if Z< -eps and inner+eps<math.hypot(X,Z)<s.radius-eps:
                x,y=xy((X,Z));c.create_oval(x-1,y-1,x+1,y+1,fill='#ff7166',outline='',tags='overlap_sample')
        for k,col in [('hinge_marker','#e9bd74'),('front_marker','#d3a4ee')]:
            x,y=xy(sec[k]);c.create_oval(x-5,y-5,x+5,y+5,fill=col,outline='',tags=k)
        c.create_text(10,10,text='SEÇÃO 2D • unidade adimensional, hipótese geométrica',anchor='nw',fill='#ecf7ff')
        r=app.fecho_scan
        if r:c.create_text(10,34,text=r['state'],anchor='nw',fill='#ffb6a5' if r['poses_with_overlap'] else '#8ef0cc')
        if receded():c.create_text(10,55,text='Elevação ideal antes do giro; linkage interno não modelado.',anchor='nw',fill='#e9bd74')
        c.create_text(10,h-20,text='Marcadores: eixo (dourado) / frente magnética (roxo). Sem geometria de fecho real.',anchor='sw',fill='#ecf7ff')
    def scan():
        app.fecho_scan=assess_receded(spec()) if receded() else assess(spec());r=app.fecho_scan;app.status.set('Seção didática: '+r['state']+'; sem aprovação física');draw()
    def transition(a):
        try:
            app.fecho_latch=step(app.fecho_latch,a);z=status(app.fecho_latch)
            app.fecho_info.configure(text='Estado: '+z['state']+'\nTrava simbólica: '+str(z['latch_symbol_engaged'])+'\nMola simbólica: '+str(z['spring_symbol_compressed'])+'\nContato magnético hipotético: '+str(z['magnetic_contact_hypothesis']))
        except ValueError as e:app.status.set(str(e))
    ttk.Button(left,text='Verificar interferência 2D',command=scan).pack(fill='x',pady=4)
    for a,t in [('close','Fechar'),('press','Pressionar'),('release','Soltar'),('open','Abrir')]:
        ttk.Button(left,text=t,command=lambda a=a:transition(a)).pack(fill='x',pady=2)
    ttk.Label(left,text='O ciclo lógico não controla a seção geométrica; mecanismo real, folga, retenção e mola ainda desconhecidos.',wraplength=250).pack(pady=8)
    app.fecho_scan_button=scan;app.fecho_transition=transition;app.fecho_mode=mode;app.fecho_angle=angle
    app.fecho_canvas.bind('<Configure>',draw);angle.trace_add('write',draw)
    def change(*_):app.fecho_scan=None;draw()
    mode.trace_add('write',change);app.fecho_info.configure(text='Estado: OPEN');draw()

