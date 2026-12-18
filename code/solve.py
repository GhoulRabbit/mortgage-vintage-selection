"""Find moment prices and recheck each bound without floating point arithmetic."""
from model import *
from verify import verify
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
import sys,time

def solve(spec,fee=None):
    prob=build(**spec)
    caps,cols,rows,costs,total=prob
    i,j,z,rhs=[],[],[],[]
    c=[v/K for v in costs]
    bounds=[None]*len(c)
    for key,pos,vals,b,scale in rows:
        k=len(rhs)
        i.extend([k]*len(vals))
        j.extend(range(pos,pos+len(vals)))
        z.extend(x/scale for x in vals)
        rhs.append(b/(1000*scale))
    for v,chain in cols.items():
        for p in chain:
            bounds[p]=(0,caps[v]/1000)
        if fee==0: continue
        for a,b in zip(chain,chain[1:]):
            k=len(rhs)
            i.extend((k,k))
            j.extend((a,b))
            z.extend((-1,1))
            if fee is not None:
                i.append(k)
                j.append(len(c))
                z.append(-1)
                c.append(fee/1000)
                bounds.append((0,None))
            rhs.append(0)
    A=coo_matrix((z,(i,j)),shape=(len(rhs),len(c))).tocsr()
    A.eliminate_zeros()
    method='highs-ipm' if spec.get('history','q')=='q' else 'highs-ds'
    r=linprog(c,A_ub=A,b_ub=rhs,bounds=bounds,method=method)
    if not r.success: raise RuntimeError((spec,fee,r.message))
    quotes={}
    for q,row in zip(r.ineqlin.marginals,rows):
        price=max(0,round(-float(q)*K*P/row[-1]))
        if price: quotes[row[0]]=price
    item=dict(spec=spec,fee=fee,quotes=quotes)
    val=verify(item,prob)
    item['integer_bound']=val
    # Isolate the exact bound from the floating-point guide.
    lp=r.fun/1000-total/B
    gap=lp-val/(P*B)
    if abs(gap)>0.00005: raise ArithmeticError((spec,fee,lp,gap))
    return item,gap

def cases():
    # Primary contrasts. All documents use the geography's own origination means.
    for label,opts in [('single',dict(history='s')),('years',dict(history='y')),
                       ('quarters',dict(history='q')),('eight',dict(history='q',targets=8))]:
        for g in ['USA']+DIV:
            yield label+'_'+g,dict(g=g,end='2021Q4',**opts),None
    for year in range(2013,2026):
        if year==2021:continue
        for g in ['USA']+DIV:
            yield f'y{year}_'+g,dict(g=g,end=f'{year}Q4',history='y'),None
    for label,opts in [('exact',dict(drift=0)),('wide',dict(width=2)),
                       ('two',dict(drift=2)),('noage',dict(age=False)),('nobins',dict(bins=False)),
                       ('minus',dict(drift=0,offset=-1)),('plus',dict(drift=0,offset=1))]:
        for g in ['USA']+DIV:
            yield label+'_'+g,dict(g=g,end='2021Q4',history='y',**opts),None
    for fee in [5000,10000,20000,40000,80000,160000]:
        for g in DIV:
            yield f'fee{fee}_'+g,dict(g=g,end='2021Q4',history='y'),fee

    for label,opts in [('qwide',dict(width=2)),('qtwo',dict(drift=2)),('qexact',dict(drift=0))]:
        for g in ['USA']+DIV:
            yield label+'_'+g,dict(g=g,end='2021Q4',history='q',**opts),None
    for fee in [2500,5000,7500,10000,15000,20000,30000]:
        for g in DIV:
            yield f'qfee{fee}_'+g,dict(g=g,end='2021Q4',history='q'),fee

def main():
    if not __debug__: raise RuntimeError('Run Python without -O')
    OUT.mkdir(exist_ok=True)
    docs={}
    path=OUT/'certificates.json'
    start=time.perf_counter()
    maxgap=0
    cache=Path(sys.argv[2]) if len(sys.argv)==3 and sys.argv[1]=='--resume' else None
    if cache:cache.mkdir(exist_ok=True,parents=True)
    for code,spec,fee in cases():
        fn=cache/(code+'.json') if cache else None
        if fn and fn.exists():
            item,gap=json.loads(fn.read_bytes())
            assert item['spec']==spec and item['fee']==fee and verify(item)==item['integer_bound']
        else:
            item,gap=solve(spec,fee)
            if fn:fn.write_text(json.dumps([item,gap]),encoding='utf8')
        docs[code]=item
        maxgap=max(abs(gap),maxgap)
        if len(docs)%10==0 or len(docs)<41:
            print(len(docs),code,round(item['integer_bound']/(B*P),5),round(time.perf_counter()-start,1),flush=True)
    print('Largest absolute difference from discovery LP in dollars',round(maxgap*10**9,3))
    path.write_text(json.dumps(docs,indent=1,sort_keys=True)+'\n',encoding='utf8',newline='\n')

if __name__=='__main__':
    main()