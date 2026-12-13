"""Vergleich v1. Python 3.10+, Standardbibliothek. Bereits installierte Ollama-Modelle verwenden."""
from pathlib import Path
import csv, hashlib, json, os, random, sys, time, urllib.request

MODELS = ('qwen2.5:0.5b', 'qwen2.5:1.5b')
TASKS = ('rechnung', 'schluessel', 'quellen', 'bericht')
OPTIONS = {'seed': 141226, 'temperature': 0, 'num_ctx': 1024, 'num_predict': 24, 'num_thread': 1, 'num_gpu': 0}
SCHEMA = {'type':'object','properties':{'antwort':{'type':'string','enum':['ja','nein']}},'required':['antwort'],'additionalProperties':False}
PREFIX = 'Bearbeite nur die folgende Aufgabe. Antworte im JSON-Format mit dem Feld "antwort" und genau einem der Werte "ja" oder "nein".\n'
def cases():
    rng = random.Random(141226)
    result = []
    for key in TASKS:
        rows = []
        for i in range(8):
            for change in (False, True):
                if key == 'rechnung':
                    a, b, x, y = 3+i, 12-i, 7+i, 18-i
                    u, v = a, b
                    if change:
                        if i%2: u, v = a+1, b-1
                        else: u = a+1
                    prompt = (f'Bestellung und Wareneingang stimmen überein. Artikel A: {a} Stück zu je {x} Euro. Artikel B: {b} Stück zu je {y} Euro. '
                              f'Rechnung: A {u} Stück zu je {x} Euro, B {v} Stück zu je {y} Euro. Weicht die Stückzahl bei mindestens einem Artikel ab?')
                    answer = (a,b) != (u,v)
                    why = f'A {a} → {u}, B {b} → {v} Stück'
                elif key == 'schluessel':
                    a = ('00','0','00','0','0','00','0','00')[i]+str(42+i)
                    b = a if not change else (str(int(a)) if i%2==0 else a[:-1]+str((i+3)%10))
                    prompt = f'Zwei Artikelnummern sind Text. Auch führende Nullen zählen. Liste A: „{a}“. Liste B: „{b}“. Sind beide Zeichenfolgen exakt gleich?'
                    answer = a == b
                    why = f'Zeichenvergleich „{a}“ mit „{b}“'
                elif key == 'quellen':
                    a,b=('A','B') if i%2 else ('B','A')
                    new = f'Raum {b} wurde verbindlich bestätigt.' if change else f'Raum {b} wurde angefragt. Eine Entscheidung steht aus.'
                    prompt = f'Freigabe vom 2. Mai: Termin am {i+10}. Mai um 10 Uhr in Raum {a}. Nachricht vom 3. Mai: {new} Eine Anfrage ändert die Freigabe nicht. Ist nun Raum {b} für den Termin bestätigt?'
                    answer = change
                    why = f'Gültiger Raum {b if change else a}. '+('Neue Bestätigung' if change else 'Nur angefragt')
                else:
                    a,b,c = 21+i*3, 17+i, 32-i
                    total = a+b+c
                    claimed = total + ((1 if i%2 else -1) if change else 0)
                    prompt = f'In drei Gruppen wurden {a}, {b} und {c} Anmeldungen gezählt. Jede Person wurde genau einmal gezählt. Im Bericht stehen insgesamt {claimed} Anmeldungen. Ist die Summe richtig?'
                    answer = total == claimed
                    why = f'{a} + {b} + {c} = {total}. Im Bericht stehen {claimed}.'
                rows.append({'paar':i+1,'aufgabe':prompt,'soll':'ja' if answer else 'nein','kontrolle':why})
        rng.shuffle(rows)
        assert len(set(r['aufgabe'] for r in rows)) == 16 and sum(r['soll']=='ja' for r in rows)==8
        for n,r in enumerate(rows): result.append({'id':f'{key}-{n+1:02d}', **r})
    return result
def ask(api, dto=None):
    port = int(os.environ.get('STUDIEN_PORT','11434'))
    payload = None if dto is None else json.dumps(dto,ensure_ascii=False).encode()
    req = urllib.request.Request(f'http://127.0.0.1:{port}/api/'+api,payload,{'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=180) as response: return json.load(response)
def freeze(folder):
    folder.mkdir(parents=True,exist_ok=True)
    spec={'modelle':MODELS,'optionen':OPTIONS,'schema':SCHEMA,'vorspann':PREFIX,'aufgaben':cases()}
    text=json.dumps(spec,ensure_ascii=False,indent=2)+'\n'
    path=folder/'testplan.json'
    if path.exists(): assert text==path.read_text(encoding='utf-8')
    else:path.write_text(text,encoding='utf-8')
    return hashlib.sha256(text.encode()).hexdigest()
def run(folder):
    digest=freeze(folder)
    tags = {m['name']:m['digest'] for m in ask('tags')['models']}
    meta={'testplan_sha256':digest,'ollama':ask('version')['version'],'modell_sha256':{m:tags[m] for m in MODELS}}
    meta_path=folder/'versionen.json'
    if meta_path.exists():assert json.loads(meta_path.read_text())==meta
    else:meta_path.write_text(json.dumps(meta,indent=2)+'\n')
    print(meta,flush=True)
    target=folder/'antworten.jsonl'
    prev=[json.loads(line) for line in target.read_text().splitlines()] if target.exists() else []
    for model in MODELS:
        for n,case in enumerate(cases()):
            if any(r['id']==case['id'] and r['modell']==model for r in prev): continue
            dto={'model':model,'prompt':PREFIX+case['aufgabe'],'format':SCHEMA,'stream':False,'options':OPTIONS,'keep_alive':0 if n==63 else '90s'}
            r=ask('generate',dto)
            assert r.get('done') and r['model']==model
            raw=r['response']
            try: parsed=json.loads(raw)
            except ValueError: parsed={}
            answer=parsed.get('antwort') if type(parsed)==dict and set(parsed)=={'antwort'} and parsed['antwort'] in ('ja','nein') else 'ungültig'
            item={'id':case['id'],'modell':model,'zeit_utc':r['created_at'],'rohantwort':raw,'antwort':answer,'ende':r.get('done_reason'),'eingabe_tokens':r.get('prompt_eval_count'),'ausgabe_tokens':r.get('eval_count')}
            with target.open('a',encoding='utf-8') as f:f.write(json.dumps(item,ensure_ascii=False)+'\n')
            if n%8==7: print(model,n+1,flush=True)
            time.sleep(0.12)
def check(folder):
    assert freeze(folder)==json.loads((folder/'versionen.json').read_text())['testplan_sha256']
    rows=[json.loads(line) for line in (folder/'antworten.jsonl').read_text().splitlines()]
    assert len(rows)==128 and {(m,c['id']) for m in MODELS for c in cases()}=={(r['modell'],r['id']) for r in rows}
    for key in TASKS:
        for m in MODELS:
            data={r['id']:r['antwort'] for r in rows if r['modell']==m and r['id'].startswith(key+'-')}
            correct=sum(data[c['id']]==c['soll'] for c in cases() if c['id'] in data)
            print(key,m,correct,'/16', 'ja',list(data.values()).count('ja'))
if __name__=='__main__':
    if len(sys.argv)!=3 or sys.argv[1] not in ('plan','lauf','pruefen'):sys.exit('python3 vergleich.py plan|lauf|pruefen ORDNER')
    op,folder=sys.argv[1],Path(sys.argv[2])
    if op=='plan':print(freeze(folder))
    elif op=='lauf':run(folder)
    else:check(folder)
