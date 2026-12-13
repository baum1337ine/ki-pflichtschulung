"""Nach dem ersten Blick auf die JSON-Antworten geplant, vor den Folgeläufen festgeschrieben."""
import sys, json, hashlib, time, re
from pathlib import Path
from vergleich import ask, cases, MODELS, OPTIONS, PREFIX, SCHEMA

FREE = 'Antworte auf die folgende Frage nur mit einem Wort, ja oder nein.\n'
REVERSE = json.loads(json.dumps(SCHEMA))
REVERSE['properties']['antwort']['enum'].reverse()
def decode(mode, raw):
    if mode=='frei':
        match=re.fullmatch(r'(ja|nein)[.!]?',raw.strip(),re.I)
        return match[1].lower() if match else 'ungültig'
    try: obj=json.loads(raw)
    except ValueError: return 'ungültig'
    if isinstance(obj,dict) and set(obj)=={'antwort'} and obj['antwort'] in ('ja','nein'):return obj['antwort']
    return 'ungültig'
def plan(d):
    spec={'optionen':OPTIONS,'frei':FREE,'umgekehrt':{'vorspann':PREFIX,'schema':REVERSE},'faelle':[c['id'] for c in cases()]}
    payload=json.dumps(spec,ensure_ascii=False,indent=2)+'\n'
    f=d/'kontrollplan.json'
    if f.is_file():assert f.read_text(encoding='utf-8')==payload
    else:f.write_text(payload,encoding='utf-8')
    print(hashlib.sha256(payload.encode()).hexdigest(),flush=True)
def run(d):
    plan(d)
    models={m['name']:m['digest'] for m in ask('tags')['models']}
    version=json.loads((d/'versionen.json').read_text())
    assert version['ollama']==ask('version')['version'] and version['modell_sha256']=={m:models[m] for m in MODELS}
    f=d/'gegenprobe.jsonl'
    seen={(r['modell'],r['modus'],r['id']) for r in map(json.loads,f.read_text().splitlines())} if f.exists() else set()
    for model in MODELS:
        for mode in ('frei','umgekehrt'):
            for i,c in enumerate(cases()):
                if (model,mode,c['id']) in seen:continue
                dto={'model':model,'prompt':(FREE if mode=='frei' else PREFIX)+c['aufgabe'],'stream':False,'options':OPTIONS,'keep_alive':0 if i==63 and mode=='umgekehrt' else '90s'}
                if mode=='umgekehrt':dto['format']=REVERSE
                r=ask('generate',dto)
                assert r.get('done') and r['model']==model
                row={'id':c['id'],'modell':model,'modus':mode,'rohantwort':r['response'],'zeit_utc':r['created_at'],'antwort':decode(mode,r['response']),'ende':r.get('done_reason')}
                with f.open('a',encoding='utf-8') as result:result.write(json.dumps(row,ensure_ascii=False)+'\n')
                if (i+1)%16==0:print(model,mode,i+1,flush=True)
                time.sleep(.15)
if __name__=='__main__':
    op,d=sys.argv[1:]
    {'plan':plan,'lauf':run}[op](Path(d))
