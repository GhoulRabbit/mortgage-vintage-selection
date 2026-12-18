"""Construct and audit discrete no-legacy histories in the separate panels.
Positions are numbers of sampled loans before the expansion by 20. Prices are cents.
"""
from model import *
from fractions import Fraction
import sys

DATES=sorted(STOCK['USA'])
T0,T1='2019Q4','2021Q4'

@lru_cache(None)
def pair(g,v):
    # Select close to the reported count subject to *both* origination amount fields.
    n,a,m=map(integer,ORIG[g][v])
    choices=sorted(range(1000*n-500,1000*n+500,20),key=lambda k:abs(k-1000*n))
    for q in choices:
        l=max((2*a-1)*500*K,q*(2*m-1)*(K//2))
        u=min((2*a+1)*500*K,q*(2*m+1)*(K//2))
        if u-l<=2*q:continue
        volume=max(l+q,min(a*1000*K,u-q))
        k=q//20
        r=k//2
        low=(volume+q)//(2*q)
        high=(volume-20*r*low+10*(k-r))//(20*(k-r))
        return ((r,low),(k-r,high))
    raise ValueError((g,v))

def price(g,v):
    (r,l),(s,h)=pair(g,v)
    return Fraction(r*l+s*h,r+s)

def find(g,direction):
    import numpy as np
    from scipy.optimize import linprog
    from scipy.sparse import coo_matrix
    orig=sorted(ORIG[g])
    cap=[]; amount=[]
    for v in orig:
        for cnt,amt in pair(g,v):
            cap.append(cnt);amount.append(amt)
    prior={}
    rhs=[];bounds=[];ii=[];jj=[];zz=[];cost=[];cells={}
    def upper(pairs,bound):
        k=len(rhs)
        for pos,u in pairs:
            if u:
                ii.append(k);jj.append(pos);zz.append(u)
        rhs.append(bound)
    for t in DATES:
        n,_,h,*sh=map(float,STOCK[g][t])
        cur={}
        sign=(int(t==T1)-int(t==T0))*direction
        dollars=[]
        for v in orig:
            if month(v)>month(t): break
            for typ,(qty,amt) in enumerate(pair(g,v)):
                key=(v,typ)
                if key in prior:upper([(len(bounds),1),(prior[key],-1)],0)
                cur[key]=len(bounds)
                bounds.append((0,qty*20/1000))
                cost.append(sign*float(price(g,v)-amt)/K)
                dollars.append(amt/K)
        for d in (1,-1):
            upper(((x,d*amt/250) for x,amt in zip(cur.values(),dollars)),(d*float(STOCK[g][t][1])*1000+5)/250)
        ages=[month(t)-month(v) for v,k in cur]
        for d in (1,-1):
            upper(((x,d) for x in cur.values()),n*d+.20)
            upper(((x,d*(a-h)-.48) for x,a in zip(cur.values(),ages)),0)
        for l,u,pt in zip((-10,48,84,120),(48,84,120,999),sh):
            for d in (1,-1):
                upper(((x,d*(int(l<a<=u)-pt/100)-.00034) for x,a in zip(cur.values(),ages)),0)
        prior=cur
        cells[t]=list(cur.values())
    A=coo_matrix((zz,(ii,jj)),shape=(len(rhs),len(bounds))).tocsr()
    res=linprog(cost,A_ub=A,b_ub=rhs,bounds=bounds,method='highs-ipm')
    if not res.success:raise RuntimeError((g,direction,res.message))
    # Coherent rounding along a monotone chain, followed by small within-date
    # adjustments in order of available slack. No target is accepted without audit.
    val=np.zeros((len(cells),len(cap)))
    for t,ix in enumerate(cells.values()):
        val[t,:len(ix)]=res.x[ix]*50
        val[t,len(ix):]=cap[len(ix):]
    cap=np.array(cap,dtype=np.int64)
    amount=np.array(amount,dtype=np.int64)
    rg=np.random.default_rng(58163)
    for trial in range(250):
        phase=np.full(len(cap),.5) if trial==0 else rg.uniform(size=len(cap))
        mat=np.floor(val+phase).astype(np.int64)
        for at,t in enumerate(DATES):
            prev=mat[at-1] if at>0 else cap
            nxt=mat[at+1] if at+1<len(DATES) else np.zeros(len(cap),dtype=np.int64)
            count=len(cells[t])
            vec=mat[at]
            want=integer(STOCK[g][t][1]*B)
            err=want-int(vec[:count]@amount[:count])*20
            if abs(err)>=B//20:
                step=1 if err>0 else -1
                room=(prev-vec if step>0 else vec-nxt)[:count]
                for k in np.argsort(-room):
                    if room[k]==0 or abs(err)<B//30: break
                    size=int(amount[k])*20
                    units=min(int(room[k]),(abs(err)+size//2)//size)
                    vec[k]+=step*units
                    err-=step*units*size
        candidate={t:mat[j,:len(ix)].tolist() for j,(t,ix) in enumerate(cells.items())}
        try:audit(g,candidate)
        except AssertionError:continue
        return candidate
    raise RuntimeError(('Rounding failed',g,direction))

def audit(g,paths):
    orig=sorted(ORIG[g])
    cap=[];amt=[];mu=[];times=[]
    for v in orig:
        n,a,m=map(integer,ORIG[g][v])
        (r,l),(s,h)=pair(g,v)
        q=20*(r+s)
        volume=20*(r*l+s*h)
        assert -500<=q-1000*n<500
        assert 2*abs(volume-1000*K*a)<1000*K
        assert 2*abs(volume-q*K*m)<q*K
        avg=price(g,v)
        assert r>0 and s>0 and 49*avg<100*l<51*avg and 149*avg<100*h<151*avg
        cap.extend((r,s));amt.extend((l,h));mu.extend((avg,avg));times.extend((month(v),)*2)
    assert sorted(paths)==DATES
    prior=cap
    signed={}
    for t in DATES:
        x=paths[t]
        assert len(x)==sum(v<=month(t) for v in times)
        assert all(type(z) is int and 0<=z<=p for z,p in zip(x,prior))
        n,a,h,*sh=STOCK[g][t]
        total=sum(x)
        assert abs(20*total-integer(n)*1000)<500
        volume=20*sum(y*w for y,w in zip(x,amt))
        assert 20*abs(volume-integer(a*B))<B
        age=[month(t)-v for v in times[:len(x)]]
        assert 2*abs(sum((b-integer(h))*y for b,y in zip(age,x)))<total
        for left,right,p in zip((-10,48,84,120),(48,84,120,999),sh):
            share=sum(y for y,b in zip(x,age) if left<b<=right)
            assert abs(2000*share-2*integer(p*10)*total)<total
        if t in (T0,T1,'2025Q4'):
            signed[t]=20*sum(y*w for y,w in zip(x,mu))-volume
        prior=x+cap[len(x):]
    return signed

def main():
    if not __debug__: raise RuntimeError('Run Python without -O')
    OUT.mkdir(exist_ok=True)
    target=OUT/'histories.json'
    cache=Path(sys.argv[2]) if len(sys.argv)==3 and sys.argv[1]=='--resume' else None
    if cache: cache.mkdir(exist_ok=True,parents=True)
    docs={} if '--audit' not in sys.argv else json.loads(target.read_bytes())
    for g in ['USA']+DIV:
        for d in (1,-1):
            name=g+('_a' if d>0 else '_b')
            if '--audit' not in sys.argv:
                p=cache/(name+'.json') if cache else None
                doc=json.loads(p.read_bytes()) if p and p.exists() else find(g,d)
                docs[name]=doc
                if p:p.write_text(json.dumps(doc),encoding='utf8')
            results=audit(g,docs[name])
            delta=results[T1]-results[T0]
            print(name,*(round(float(q/B),5) for q in results.values()),'change',round(float(delta/B),5),flush=True)
    if '--audit' not in sys.argv:
        target.write_text(json.dumps(docs,separators=(',',':'),sort_keys=True)+'\n',encoding='utf8',newline='\n')

if __name__=='__main__':
    main()