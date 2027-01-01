import json
from pathlib import Path
from .project import from_payload,validate
from .simulation import receipt_hash
def save_project(p,path):
    validate(p);q=Path(path)
    if q.suffix.lower()!='.json':raise ValueError('JSON obrigatório')
    q.write_text(json.dumps(p.payload(),ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def load_project(path):
    q=Path(path)
    if q.suffix.lower()!='.json' or not q.is_file() or q.is_symlink() or q.stat().st_size>2*1024*1024:raise ValueError('JSON local virtual até 2 MiB obrigatório')
    return from_payload(json.loads(q.read_text(encoding='utf-8')))
def export_report(result,path):
    q=Path(path)
    if q.suffix.lower()!='.json':raise ValueError('JSON obrigatório')
    if not isinstance(result,dict) or result.get('receipt_sha256')!=receipt_hash(result):raise ValueError('Recibo ausente ou divergente')
    with q.open('x',encoding='utf-8') as f:f.write(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
