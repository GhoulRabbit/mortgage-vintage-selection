"""Solver-free checker for lower bounds, with exact integer arithmetic."""
from model import *
from itertools import product

def chain(scores,fee):
    """Minimise over binary strings, charging fee per 0->1 after the initial bit."""
    if fee is None:
        best = running = 0
        for x in scores:
            running += x
            best = min(best,running)
        return best
    assert fee>=0
    no,yes=0,scores[0]
    for x in scores[1:]:
        no,yes=min(no,yes),x+min(no+fee,yes)
    return min(no,yes)

def verify(item,prob=None,details=False):
    spec=item['spec']
    caps,cols,rows,costs,total=build(**spec) if prob is None else prob
    quotes=item['quotes']
    assert all(type(q) is int and q>0 for q in quotes.values())
    fee=item['fee']
    assert fee is None or (type(fee) is int and fee>=0)
    residual=[P*c for c in costs]
    scalar=-P*total
    seen=set()
    for label,first,values,b,scale in rows:
        assert label not in seen
        seen.add(label)
        q=quotes.get(label,0)
        if q==0: continue
        scalar-=q*b
        for i,v in enumerate(values,first):
            residual[i]+=q*v
    assert set(quotes)<=seen
    parts={}
    for v,indices in cols.items():
        scores=[residual[j] for j in indices]
        parts[v]=caps[v]*chain(scores,None if fee is None else fee*DOLLAR*P)
    result=scalar+sum(parts.values())
    if details:return result,scalar,parts
    return result

def test():
    checked=0
    for n in range(1,7):
        paths=list(product((0,1),repeat=n))
        for vec in product((-2,0,3),repeat=n):
            for toll in (None,0,1,4,10):
                values=[]
                for p in paths:
                    rises=sum(x<y for x,y in zip(p,p[1:]))
                    if toll is None and rises: continue
                    values.append(sum(x*y for x,y in zip(vec,p))+(toll or 0)*rises)
                assert min(values)==chain(vec,toll)
                checked+=1
    return checked

def main():
    if not __debug__: raise RuntimeError('Run Python without -O')
    print(test(),'enumerated score and fee combinations match.')
    for g in ORIG:
        for w in (1,2):
            for v in ORIG[g]: source(g,v,w)
            for t in STOCK[g]: stock(g,t,w)
    print('All input rounding boxes are individually consistent.')
    docs=json.loads((OUT/'certificates.json').read_bytes())
    for label,item in docs.items():
        assert verify(item)==item['integer_bound'],label
    print(len(docs),'lower bounds matched exactly.')
    for name in ('single','years','quarters','eight'):
        print(name,end='  ')
        for groups in (['USA'],DIV):
            items=[docs[name+'_'+g] for g in groups]
            x=sum(d['integer_bound'] for d in items)
            k=items[0]['spec'].get('targets',1)
            print(f'{x*10000//(k*B*P)/10000:.4f}',end='  ')
        print('billion dollars per observation, rounded down')

if __name__=='__main__':
    main()