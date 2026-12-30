import json,re,sys
d=json.load(open('/mnt/user-data/uploads/Liz/liz-python/liz/recursos/linha-do-tempo.json'))
def desc(o,n=0,k=''):
    if n>2: return
    if isinstance(o,dict):
        print(' '*n,k,'dict',len(o),list(o)[:40])
        for a in list(o)[:6]: desc(o[a],n+1,a)
    elif isinstance(o,list): print(' '*n,k,'list',len(o),str(o[:1])[:300])
    else: print(' '*n,k,str(o)[:120])
desc(d)
sys.path.insert(0,'/tmp/ono_v1')
from ono.linha import SITUACOES as S
s=d.get('situacoes') or d.get('situações')
ids=set(s) if isinstance(s,dict) else {x.get('id') or x.get('codigo') or x.get('cod') for x in s}
print('liz',len(ids),'ono',len(S),'so liz',ids-set(S),'so ono',set(S)-ids)
