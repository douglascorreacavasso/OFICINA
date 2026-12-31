"""Somente manifesto de estados textuais local; nenhum firmware executável."""
ALLOWED_STATES={'rascunho','revisado','arquivado','pendente'}
ALLOWED_EVENTS={'revisar','arquivar','retornar'}
def validate_manifest(f):
    if not isinstance(f,dict) or set(f)!={'target','states','events','initial','source'} or f['target']!='virtual_only':raise ValueError('Somente manifesto textual virtual; sem hardware')
    states=f['states'];events=f['events']
    if not isinstance(states,list) or len(states)!=len(set(states)) or not states or not set(states)<=ALLOWED_STATES or f['initial'] not in states or not isinstance(events,dict) or not isinstance(f['source'],str) or not f['source'].strip():raise ValueError('Estados/fonte inválidos')
    for k,v in events.items():
        parts=k.split(':')
        if len(parts)!=2 or parts[0] not in states or parts[1] not in ALLOWED_EVENTS or v not in states:raise ValueError('Transição textual inválida')
    return f
def simulate(f,events):
    validate_manifest(f)
    if not isinstance(events,(list,tuple)) or len(events)>50 or any(x not in ALLOWED_EVENTS for x in events):raise ValueError('Eventos textuais restritos')
    state=f['initial'];trace=[]
    for event in events:
        nxt=f['events'].get(state+':'+event)
        trace.append({'from':state,'event':event,'to':nxt or state,'accepted':nxt is not None})
        if nxt:state=nxt
    return {'trace':trace,'final':state,'scope':'textual documentation only; no generated code or physical device'}
