import argparse,json,math,os,re
from datetime import datetime,timezone
from audit import BASE,records,norm
from collections import Counter

def key(d):
    return d['kind']+':'+str(d['id'])

def search(q,rows):
    q=re.sub(r'^(?:请|帮我|我想|想|找一下|找回|找|那篇|讲|关于|记得|有一篇)+','',q)
    q=re.sub(r'的(?:回答|文章|帖子)$','',q)
    q += ' ' + ' '.join(b for a,b in [('重新写','重构'),('重写','重构'),('模型升级','大模型 提升'),('留下来','继承 保留')] if a in q)
    q=re.sub('一遍|整个|每次|留下来|[的和都]', ' ', q)
    parts=re.findall(r'[\w]+',q.lower())
    grams={p[i:i+n] for p in parts for n in (2,3,4) for i in range(len(p)-n+1)}
    if not grams:
        return []
    pattern=re.compile('(?=('+'|'.join(map(re.escape,sorted(grams,key=len,reverse=True)))+'))')
    matches=[]
    df=Counter()
    for d in rows:
        s=(d.get('title') or '')+'\n'+(d.get('text') or '')
        terms={m[1][:n] for m in pattern.finditer(s.lower()) for n in range(2,len(m[1])+1)}
        if terms:
            matches.append((d,terms))
            df.update(terms)
    def score(pair):
        d,t=pair
        heading=(d.get('text') or '').strip().split('\n')[0][:60]
        return len(t)**0.6*sum(math.log((1+len(rows))/df[w])*min(1,2/len(w)) for w in sorted(t))/(1+len(d.get("text") or "")/1200)**0.45+40*any(norm(heading)==w for w in t)
    return [d for d,t in sorted(matches,key=score,reverse=True)]

def reflect(k,fields,path):
    if not all(x.strip() for x in fields):
        raise ValueError('请填全四项，尚未实践可写“待验证”')
    path.parent.mkdir(mode=0o700,exist_ok=True)
    event=dict(zip(('现实经历','我的理解','实践','修正'),fields))
    event.update(source=k,time=datetime.now(timezone.utc).isoformat())
    with os.fdopen(os.open(path,os.O_CREAT|os.O_APPEND|os.O_WRONLY,0o600),'a',encoding='utf8') as f:
        print(json.dumps(event,ensure_ascii=False),file=f)

def card(d,notes):
    return {'来源':key(d),'url':d['url'],'created':d['created'],'问题或标题':d.get('title'),
            '作者原文（镜像）':d.get('text'),'个人笔记':[x for x in notes if x['source']==key(d)],'模型推断':None}

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('query',help='自然语言或 kind:id')
    p.add_argument('--reflect',action='store_true',help='按精确键追加私人记录')
    p.add_argument('--demo',action='store_true')
    modes=p.add_mutually_exclusive_group()
    modes.add_argument('--semantic',action='store_true',help='按语义排序')
    modes.add_argument('--hybrid',action='store_true',help='一条篇名或词法结果，加上语义候选')
    modes.add_argument('--rag',action='store_true',help='Groq 生成，默认自建示例')
    p.add_argument('--preview',action='store_true',help='仅预览 RAG 输入，不联网')
    p.add_argument('--public',action='store_true',help='配合 --rag 使用知乎镜像公开片段')
    p.add_argument('--corpus',action='append',help='本地语料库名，可重复指定')
    args=p.parse_args()
    if args.corpus and (args.rag or args.demo):
        p.error('自选库仅用于本地检索和反思，不可外发或混用演示历史')
    if args.public and not args.rag:
        p.error('--public 需配合 --rag')
    if args.preview and not args.rag:
        p.error('--preview 仅配合 --rag 使用')
    if args.rag:
        if args.reflect or args.demo:
            p.error('--rag 与笔记和模拟历史隔离')
        if args.public:
            from public_rag import run
        else:
            from groq_demo import run
        run(args.query,args.preview)
        raise SystemExit(0)
    from corpora import load
    try:rows=list(load(args.corpus or ['mirror']))
    except (ValueError,OSError) as e:p.error(str(e))
    exact=[d for d in rows if key(d)==args.query]
    if args.reflect and (len(exact)!=1 or args.demo):
        p.error('记录须使用唯一 kind:id，且不能在演示中写入')
    if args.semantic and not exact and args.query.strip():
        from semantic import ranks
        order,scores=ranks(rows,[args.query])
        found=[rows[i] for i in order[0][:5]]
    else:
        found=exact or search(args.query,rows)
    if args.hybrid and not exact and args.query.strip():
        from semantic import hybrid
        found=hybrid(args.query,rows,found)
    if not found:
        raise SystemExit('未找到匹配，请换用至少两个连续字')
    path=BASE/'private/notes.jsonl'
    if args.reflect:
        reflect(args.query,[input(x+' > ') for x in ('现实经历','我的理解','实践','修正')],path)
    notes=[]
    if args.demo:
        notes=[{'source':'answers:2080782503896408221','模拟':True,'现实经历':'重写日记工具','我的理解':'先保留旧记录','实践':'试导入十条','修正':'还要核对时间和顺序'}]
    elif path.exists():
        notes=[json.loads(l) for l in path.read_text(encoding='utf8').splitlines()]
    result=card(found[0],notes)
    if 'metadata' in found[0]:
        result['资料正文']=result.pop('作者原文（镜像）')
        result['元数据']=found[0]['metadata']
    print(json.dumps(result,ensure_ascii=False,indent=2))
    for d in found[1:5]:
        print(key(d),d.get('title') or (d.get('text') or '')[:45],d['url'])
