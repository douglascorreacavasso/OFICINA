"""Reference mesh panel using pinned own Mesa3D reader; no fabrication or unit inference."""
import hashlib,json,os,stat,subprocess,tkinter as tk
from pathlib import Path
from tkinter import ttk,filedialog
ROOT=Path(__file__).resolve().parents[1]
CANDIDATE=ROOT/'evidencias'/'reciclagem-cad-r8'
def _reader_paths(platform, env):
    """Only the existing declared Windows installation is supported by this bridge."""
    local=env.get('LOCALAPPDATA')
    if platform!='nt' or not local:
        return None,None
    return (Path(local)/'Programs'/'Mesa3D'/'PROGRAMA'/'web',
            Path(env.get('ProgramFiles',r'C:\Program Files'))/'nodejs'/'node.exe')
MESA,NODE=_reader_paths(os.name,os.environ)
BRIDGE=CANDIDATE/'native-mesh.mjs'
MAX_REFERENCE_BYTES=16*1024*1024
def _safe_stat(path):
    info=path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info,'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',0x400):
        raise ValueError('Link ou ponto de reanalise nao autorizado')
    return info
def _reserved_part(part):
    # Reject Windows device aliases even when the documentary app runs on POSIX.
    stem=part.split('.',1)[0].rstrip(' ').upper()
    return (stem in {'CON','PRN','AUX','NUL','CONIN$','CONOUT$'} or
            (len(stem)==4 and stem[:3] in {'COM','LPT'} and stem[3] in '123456789¹²³') or
            (getattr(os.path,'isreserved',None) or (lambda p: os.name=='nt' and Path(p).is_reserved()))(part))
def _read_reference(path):
    # Check syntax before resolving; resolve() would hide redirected ancestors.
    path=Path(path)
    if any(':' in part or part.endswith(('.', ' ')) or _reserved_part(part) for part in path.parts if part!=path.anchor):
        raise ValueError('Nome ou fluxo alternativo nao autorizado')
    if (path.drive and not path.is_absolute()) or '..' in path.parts or str(path).startswith(('\\','//')):
        raise ValueError('Caminho remoto, namespace ou subida nao autorizado')
    path=path.absolute()
    for parent in reversed(path.parents):
        if not stat.S_ISDIR(_safe_stat(parent).st_mode):raise ValueError('Diretorio invalido')
    before=_safe_stat(path)
    if not stat.S_ISREG(before.st_mode):raise ValueError('Arquivo regular necessario')
    if before.st_size>MAX_REFERENCE_BYTES:raise ValueError('Arquivo acima de 16 MiB')
    flags=os.O_RDONLY|getattr(os,'O_BINARY',0)|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0)
    fd=os.open(path,flags)
    try:
        opened=os.fstat(fd)
        def same(a,b):
            return (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns)==(b.st_dev,b.st_ino,b.st_size,b.st_mtime_ns)
        if not stat.S_ISREG(opened.st_mode) or not same(before,opened):raise ValueError('Arquivo alterado antes da leitura')
        with os.fdopen(fd,'rb',closefd=False) as f: source=f.read(MAX_REFERENCE_BYTES+1)
        after=os.fstat(fd)
        if len(source)!=opened.st_size or len(source)>MAX_REFERENCE_BYTES or not same(opened,after) or not same(after,_safe_stat(path)):
            raise ValueError('Arquivo mudou durante leitura')
        for parent in reversed(path.parents):_safe_stat(parent)
        return source
    finally:os.close(fd)
def inspect_file(path,unit='unknown'):
    path=Path(path)
    fmt=path.suffix.lower().lstrip('.')
    if fmt not in ('stl','obj') or unit not in ('unknown','mm','cm','m','inch'):raise ValueError('Formato ou unidade não autorizados')
    if MESA is None or NODE is None:raise ValueError('Ponte nativa Mesa3D indisponivel nesta plataforma ou perfil; sem leitor alternativo')
    source=_read_reference(path)
    if not NODE.is_file():raise ValueError('Node já instalado é necessário; não baixar dependências automaticamente')
    r=subprocess.run([str(NODE),'--experimental-vm-modules',str(BRIDGE),str(MESA),fmt,unit],input=source,capture_output=True,timeout=20,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if r.returncode!=0:raise ValueError(r.stderr.decode('utf8','replace')[:400])
    report=json.loads(r.stdout)
    if report['sha256']!=hashlib.sha256(source).hexdigest():raise ValueError('Hash divergente')
    report['filename']=path.name
    if report['sha256']=='7eb06ae932cbf444f3c4731fe019e24ec60d2c3302fa7eb9e413b7f4ae917343':
        report['provenance']={'source':'https://github.com/Reiten966/Polyformer/blob/dfcd8c67a7c0b1bfdecdf3df79f6e28a24877c7f/STL/Main_Body/Feet_x2.stl','license':'GPL-3.0-only (OSHWA US002136; repository GPL v3)','asset':'passive reference only'}
    else:report['provenance']={'source':'local user-selected file','license':'unknown; do not redistribute'}
    return report
def draw(canvas,report,axis='iso'):
    canvas.delete('all')
    if not report:return 0
    tris=report['preview']
    def proj(x,y,z):
        if axis=='XY':return x,-y,z
        if axis=='XZ':return x,-z,y
        if axis=='YZ':return y,-z,x
        return x-.55*y,.38*(x+y)-z,x+y+z
    p=[tuple(proj(*t[i:i+3]) for i in (0,3,6)) for t in tris]
    xs=[v[0] for t in p for v in t];ys=[v[1] for t in p for v in t];mi,ma=min(xs),max(xs);mj,mb=min(ys),max(ys)
    w=max(canvas.winfo_width(),300);h=max(canvas.winfo_height(),300);s=min((w-70)/max(ma-mi,1e-12),(h-70)/max(mb-mj,1e-12))
    ox=w/2-s*(mi+ma)/2;oy=h/2-s*(mj+mb)/2
    stride=max(1,(len(p)+4999)//5000)
    for t in sorted(p[::stride],key=lambda t:sum(v[2] for v in t)):
        canvas.create_polygon(*[v for x,y,d in t for v in (ox+s*x,oy+s*y)],fill='#38677b',outline='#8ef0cc',width=0.5,tags='face')
    canvas.create_text(12,12,text=f'{axis} | {len(p[::stride])}/{len(p)} triângulos visíveis; escala de tela',fill='#ecf7ff',anchor='nw')
    return len(p[::stride])
def mount(app,frame):
    tools=ttk.Frame(frame,padding=12);tools.pack(side='left',fill='y')
    body=ttk.Frame(frame,padding=12);body.pack(side='right',expand=True,fill='both')
    ttk.Label(tools,text='Malha documental STL/OBJ\nSem alterar arquivo de origem',wraplength=255).pack(anchor='w')
    app.mesh_report=None;app.mesh_path=None;app.mesh_unit=tk.StringVar(value='unknown');app.mesh_axis=tk.StringVar(value='iso')
    ttk.Label(tools,text='Unidade declarada pelo usuário (não inferida)').pack(anchor='w')
    ttk.Combobox(tools,textvariable=app.mesh_unit,values=('unknown','mm','cm','m','inch'),state='readonly').pack(fill='x')
    app.mesh_canvas=tk.Canvas(body,bg='#1b2841',highlightthickness=0);app.mesh_canvas.pack(fill='both',expand=True)
    app.mesh_output=app.text(tools,16);app.mesh_output.configure(width=37);app.mesh_output.pack(fill='both',expand=True)
    def redraw(*_):draw(app.mesh_canvas,app.mesh_report,app.mesh_axis.get())
    app.mesh_canvas.bind('<Configure>',redraw)
    def load(path):
        try:
            r=inspect_file(path,app.mesh_unit.get());app.mesh_report=r;app.mesh_path=str(path)
            app.settext(app.mesh_output,json.dumps({k:v for k,v in r.items() if k!='preview'},ensure_ascii=False,indent=2),True)
            redraw();app.status.set('Referência importada, arquivo intacto. Não é CAD paramétrico.')
        except (ValueError,OSError,subprocess.TimeoutExpired) as e:app.status.set('Importação recusada: '+str(e))
    app.mesh_load=load
    def choose():
        f=filedialog.askopenfilename(filetypes=[('Malhas STL / OBJ','*.stl *.obj')])
        if f:load(f)
    ttk.Button(tools,text='Abrir referência STL / OBJ',command=choose).pack(fill='x',pady=4)
    ttk.Button(tools,text='Exemplo passivo Polyformer (GPL)',command=lambda:load(CANDIDATE/'Polyformer-Feet_x2.stl')).pack(fill='x',pady=4)
    ttk.Button(tools,text='Revalidar unidade declarada',command=lambda:load(app.mesh_path) if app.mesh_path else None).pack(fill='x')
    ttk.Combobox(tools,textvariable=app.mesh_axis,values=('iso','XY','XZ','YZ'),state='readonly').pack(fill='x',pady=4)
    app.mesh_axis.trace_add('write',redraw)

