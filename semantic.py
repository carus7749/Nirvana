from audit import BASE,records
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
import hashlib,csv,json,re,zipfile
from urllib.parse import urlparse
ort.disable_telemetry_events()
D=BASE/'data'
M=D/'bge'
options=ort.SessionOptions()
options.intra_op_num_threads=4
options.log_severity_level=3
model=ort.InferenceSession(str(M/'model_quantized.onnx'),options,providers=['CPUExecutionProvider'])
tok=Tokenizer.from_file(str(M/'tokenizer.json'))
tok.enable_truncation(max_length=96)
tok.enable_padding()
def encode(strings):
    batches=[]
    for i in range(0,len(strings),48):
        batch=tok.encode_batch(strings[i:i+48])
        feed={k:np.array([getattr(t,v) for t in batch],dtype=np.int64) for k,v in [('input_ids','ids'),('attention_mask','attention_mask'),('token_type_ids','type_ids')]}
        z=model.run(None,{x.name:feed[x.name] for x in model.get_inputs()})[0][:,0,:]
        batches.append(z/np.linalg.norm(z,axis=1,keepdims=True))
    return np.vstack(batches)

def index(rows):
    texts=[(r.get('title') or '').strip() or (r.get('text') or '').strip()[:64] for r in rows]
    h=hashlib.sha256(json.dumps(texts,ensure_ascii=False).encode())
    for f in ['model_quantized.onnx','tokenizer.json']:
        h.update((M/f).read_bytes())
    path=M/(h.hexdigest()+'.npy')
    valid=[i for i,t in enumerate(texts) if t]
    if not path.exists():
        order=sorted(valid,key=lambda i:len(texts[i]))
        z=encode([texts[i] for i in order])
        mat=np.zeros((len(rows),z.shape[1]),np.float32)
        mat[order]=z
        tmp=path.with_suffix('.tmp.npy')
        np.save(tmp,mat)
        tmp.replace(path)
    return np.load(path,allow_pickle=False)

def ranks(rows,queries):
    mat=index(rows)
    q=encode(['为这个句子生成表示以用于检索相关文章：'+s for s in queries])
    scores=q@mat.T
    scores[:,~mat.any(axis=1)]=-np.inf
    return np.argsort(-scores,axis=1,kind='stable'),scores

if __name__=='__main__':
    rows=list(records())
    cases=list(csv.reader((BASE/'lab/queries.tsv').read_text().splitlines(),delimiter='\t'))
    order,scores=ranks(rows,[q for _,q in cases])
    keys=[(r['kind'],str(r['id'])) for r in rows]
    print(len(rows),np.isfinite(scores[0]).sum(),index(rows).shape)
    ranks_out=[]
    for (target,q),o in zip(cases,order):
        rank=list(o).index(keys.index(('answers',target)))+1
        ranks_out.append(rank)
        print(rank,keys[o[0]],q)
    print('hit@5',sum(n<=5 for n in ranks_out[3:]))

def hybrid(query,rows,lexical):
    # Preserve a unique official title match or one lexical result.
    names=re.findall('《([^》]+)》',query)
    archive=D/'ps_2026-12-27.zip'
    matches=set()
    if names and archive.exists():
        with zipfile.ZipFile(archive) as z:
            for d in json.loads(z.read('ps_2026-12-27.json')):
                url=urlparse(d['url'] or '')
                m=re.search(r'/(answer|p)/(\d+)',url.path)
                if d['title'] in names and m and url.hostname in ('www.zhihu.com','zhuanlan.zhihu.com'):
                    matches.add(('answers' if m[1]=='answer' else 'articles',m[2]))
    exact=[d for d in rows if (d['kind'],str(d['id'])) in matches]
    first=exact if len(matches)==1 and exact else lexical[:1]
    order,scores=ranks(rows,[query])
    return first+[rows[i] for i in order[0][:12] if np.isfinite(scores[0,i]) and rows[i] not in first]
