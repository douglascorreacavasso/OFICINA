"""Mesa chips: catálogo por família e esboço restrito de lógica aritmética virtual.
Não instala, não procura portas, não executa ferramentas ou grava dispositivos.
"""
import hashlib,json
BOARDS=(
{'board':'Arduino UNO R3','family':'AVR ATmega328P','fqbn_reference':'arduino:avr:uno','source':'https://docs.arduino.cc/hardware/uno-rev3/','capability':'catálogo + esboço aritmético, compilação não comprovada'},
{'board':'Arduino Nano Every','family':'megaAVR ATmega4809','fqbn_reference':'arduino:megaavr:nona4809','source':'https://docs.arduino.cc/hardware/nano-every/','capability':'catálogo + esboço aritmético, compilação não comprovada'},
{'board':'Arduino UNO R4 WiFi','family':'Renesas RA4M1','fqbn_reference':'arduino:renesas_uno:unor4wifi','source':'https://docs.arduino.cc/hardware/uno-r4-wifi/','capability':'catálogo + esboço aritmético, compilação não comprovada; sem Wi-Fi/BT'},
{'board':'ATmega328P avulso','family':'AVR 8 bits','fqbn_reference':None,'source':'https://www.microchip.com/en-us/product/ATmega328P','capability':'documentação somente; sem placa/core FQBN confirmado'},
{'board':'Outros MCUs','family':'não identificada','fqbn_reference':None,'source':'https://docs.arduino.cc/learn/starting-guide/cores/','capability':'não suportado até provar contrato específico'})
def catalog():return [dict(x,virtual_pin_labels=['VIRTUAL_A','VIRTUAL_B'],pin_map_verified=False,upload=False,compiled=False) for x in BOARDS]
def sketch(board,limit=8):
    row=next((x for x in BOARDS if x['board']==board),None)
    if row is None or row['fqbn_reference'] is None:raise ValueError('Família/placa sem alvo virtual reconhecido')
    if type(limit)!=int or not 1<=limit<=100:raise ValueError('Limite aritmético 1..100')
    # Arduino-compatible structure, no I/O, pins, buses, interrupts, timers, comms or hardware operations.
    code=f'// OFICINA virtual: contador aritmetico sem I/O\nunsigned int virtualCount = 0;\nvoid setup() {{ virtualCount = 0; }}\nvoid loop() {{ virtualCount = (virtualCount + 1) % {limit}; }}\n'
    return {'board':board,'fqbn_reference':row['fqbn_reference'],'source':row['source'],'limit':limit,'code':code,'sha256':hashlib.sha256(code.encode()).hexdigest(),'scope':'arithmetic fixture only; non-device; no pin or hardware operations'}
def preview(s,steps=12):
    if s!=sketch(s['board'],s['limit']):raise ValueError('Somente fonte gerada/validada da fixture restrita')
    if type(steps)!=int or not 1<=steps<=100:raise ValueError('Passos virtuais 1..100')
    return {'states':[(i+1)%s['limit'] for i in range(steps)],'initial':0,'steps':steps,'source_sha256':s['sha256'],'simulation':'independent Python arithmetic preview, not MCU execution'}
def compile_receipt(s):
    if s!=sketch(s['board'],s['limit']):raise ValueError('Fonte arbitrária recusada para compilação')
    return {'status':'blocked_no_pinned_toolchain','compiled':False,'upload':False,'board':s['board'],'fqbn_reference':s['fqbn_reference'],'source_sha256':s['sha256'],'reason':'CLI e core compatíveis fixados/verificados não estavam disponíveis; nenhuma execução, download ou instalação. O programa não executa cores externos nesta revisão.','requirements':['Verificar procedência/licença, SHA do CLI e core específico, comportamento offline.','Validar FQBN e core exactos e executar compilação isolada apenas da fixture, sem ganchos/ports/uploads.'],'source':'https://docs.arduino.cc/arduino-cli/commands-reference/arduino-cli_compile'}


def export_sketch(s,path):
    from pathlib import Path
    if s!=sketch(s['board'],s['limit']):raise ValueError('Fonte arbitrária recusada')
    p=Path(path)
    if p.suffix.lower()!='.ino':raise ValueError('Esboço .ino obrigatório')
    p.write_bytes(s['code'].encode('utf-8'))
    return s['sha256']
def export_receipt(receipt,path):
    from pathlib import Path
    if receipt.get('compiled') is not False or receipt.get('upload') is not False or receipt.get('status')!='blocked_no_pinned_toolchain':raise ValueError('Recibo de compilação não verificável')
    p=Path(path)
    if p.suffix.lower()!='.json':raise ValueError('Recibo JSON obrigatório')
    p.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
