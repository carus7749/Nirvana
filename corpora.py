"""Local corpus adapters. Scoring keys never enter the document store."""
import json,re,zipfile,argparse,os
from pathlib import Path
from audit import BASE,records
ROOT=BASE/'data'/'corpora'
def official():
    with zipfile.ZipFile(BASE/'data/ps_2026-12-27.zip') as z:
        for r in json.loads(z.read('ps_2026-12-27.json')):
            yield dict(id=r['id'],title=r['title'],text=r['content'] or '',url=r['url'],created=r['publishedAt'],question=r['question'])

def normalize(name,r):
    if not isinstance(r,dict) or set(r)-{'id','title','text','url','created','question','options','authors','year'}:
        raise ValueError('未知字段，标准答案和解析必须单独存放')
    if not isinstance(r.get('id'),(str,int)) or not str(r['id']).strip():raise ValueError('缺少 id')
    if not all(isinstance(r.get(k) or '',str) for k in ('title','text','question','url','created')):raise ValueError('文本字段类型错误')
    parts=[r.get('question'),r.get('text')]
    opts=r.get('options')
    if opts is not None:
        if not isinstance(opts,dict) or len(opts)<2 or any(not re.fullmatch('[A-Z]',k) or not isinstance(v,str) for k,v in opts.items()):raise ValueError('options 需为字母到选项文本的映射')
        parts.extend(f'{k}. {v}' for k,v in opts.items())
    text='\n'.join(filter(None,parts))
    if not (text or r.get('title')):raise ValueError('空文档')
    return dict(kind=name,id=str(r['id']),title=r.get('title'),text=text,url=r.get('url'),created=r.get('created'),metadata={k:r[k] for k in ('authors','year') if k in r})
def checked(name,rows):
    seen=set()
    for r in rows:
        d=normalize(name,r)
        if d['id'] in seen:raise ValueError('库内 id 重复')
        seen.add(d['id'])
        yield d
    if not seen:raise ValueError('空库')
def read(path):
    with path.open(encoding='utf-8-sig') as f:
        for line in f:
            if line.strip():yield json.loads(line)
def available():
    return {'mirror','sooon'}|{p.stem for p in ROOT.glob('*.jsonl') if not p.is_symlink()}
def load(names):
    for name in dict.fromkeys(names):
        if name not in available():raise ValueError('未知语料库 '+name)
        if name=='mirror':yield from records()
        else:yield from checked(name,official() if name=='sooon' else read(ROOT/(name+'.jsonl')))
def install(name,path):
    if not re.fullmatch(r'[\w-]+',name) or name in {'mirror','sooon','answers','articles','pins'}:raise ValueError('库名不可用')
    rows=list(read(path))
    list(checked(name,rows))
    ROOT.mkdir(parents=True,exist_ok=True)
    with (ROOT/(name+'.jsonl')).open('x',encoding='utf8') as out:
        for r in rows:print(json.dumps(r,ensure_ascii=False),file=out)
def grade(name,preds,answers):
    if name in ('mirror','sooon') or name not in available():raise ValueError('请选择自定义题库')
    items={str(r['id']):r['options'] for r in read(ROOT/(name+'.jsonl'))}
    if set(items)!=set(answers) or set(preds)-set(items):raise ValueError('题号不匹配')
    if any(v not in items[k] for obj in [preds,answers] for k,v in obj.items()):raise ValueError('无效选项')
    correct=sum(preds.get(k)==v for k,v in answers.items())
    return dict(total=len(items),answered=len(preds),correct=correct,accuracy=correct/len(items))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest='op',required=True)
    sub.add_parser('list')
    add=sub.add_parser('add');add.add_argument('name');add.add_argument('path',type=Path)
    g=sub.add_parser('grade');g.add_argument('name');g.add_argument('predictions',type=Path);g.add_argument('answers',type=Path)
    a=p.parse_args()
    try:
        if a.op=='list':print(*sorted(available()))
        elif a.op=='add':install(a.name,a.path)
        else:print(grade(a.name,json.loads(a.predictions.read_text()),json.loads(a.answers.read_text())))
    except (ValueError,OSError,KeyError) as e:p.error(str(e))
