import json,re,zipfile
from collections import Counter
from pathlib import Path
BASE=Path(__file__).resolve().parent
def records():
    for k in ('answers','articles','pins'):
        with (BASE/'data'/f'{k}.jsonl').open(encoding='utf8') as f:
            for line in f:
                d=json.loads(line)
                assert d['kind']==k and d['id']
                yield d

def norm(s):
    return re.sub(r'[\W_]+','',s or '')
if __name__=='__main__':
    rows=list(records())
    print('全库',len(rows),'不同 ID',len(set(str(d['id']) for d in rows)))
    for k in ('answers','articles','pins'):
        r=[d for d in rows if d['kind']==k]
        c=[x for d in r for x in d.get('secondary_categories') or []]
        dates=sorted(d['created'] for d in r if d.get('created'))
        print(k,len(r),'重复键多余行',len(r)-len({str(d['id']) for d in r}),dates[0],dates[-1])
        print('缺失', {f:sum(not str(d.get(f) or '').strip() for d in r) for f in ('text','url','created','secondary_categories')})
        print('主类标签次数',dict(Counter(x['category'] for x in c)),'多标签行',sum(len(d.get('secondary_categories') or [])>1 for d in r))
        v=[x.get('confidence') for x in c if isinstance(x.get('confidence'),(int,float))]
        if v: print('置信度',min(v),max(v),'低于0.8',sum(i<.8 for i in v),'缺失非数值',len(c)-len(v))
    for fn in (str.strip,norm):
        t=Counter(fn(d.get('text') or '') for d in rows)
        t.pop('',None)
        print(fn.__name__,'重复正文组',sum(n>1 for n in t.values()),'额外行',sum(t.values())-len(t))
    ids={str(d['id']) for d in rows if d['kind']=='answers'}
    titles={norm(d.get('title')) for d in rows if d['kind']=='answers'}-{''}
    with zipfile.ZipFile(BASE/'data/notes.zip') as z:
        a=[n for n in z.namelist() if '/All/' in n and n.endswith('.md')]
        print('All Markdown',len(a),'全部 Markdown',sum(n.endswith('.md') for n in z.namelist()))
        for p in [r'x(\d+)y',r'y(\d+)\.md$']:
            keys={m[1] for n in a if (m:=re.search(p,n))}
            print(p,len(keys),'回答ID交集',len(keys&ids))
        bodies=[z.read(n).decode('utf8') for n in a]
        print('首行同题',sum(norm(b.splitlines()[0]) in titles for b in bodies))
        corpus='\n'.join(norm(d.get('text')) for d in rows)
        # index 40-character probes by their first 10 characters
        probes=[norm(''.join(l for l in b.splitlines()[1:] if not l.startswith(('Tags:', '>', '#')))) for b in bodies]
        targets={p[:10] for p in probes if len(p)>=40}
        hits={corpus[i:i+40] for i in range(len(corpus)) if corpus[i:i+10] in targets}
        print('正文候选前40字匹配',sum(p[:40] in hits for p in probes))
