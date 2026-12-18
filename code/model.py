"""Panel construction. All input conversions and outward bounds use integers."""
from pathlib import Path
from decimal import Decimal
from collections import defaultdict
from functools import lru_cache
import csv, json, hashlib

ROOT = Path(__file__).resolve().parents[1]
DATA, OUT = ROOT/'data', ROOT/'results'
DOLLAR = 100                         # cents
K = 1000*DOLLAR
B = 10**9*DOLLAR
P = 10**8                            # dual quote precision (subunits per cent)
OLD = '199712'                        # latest possible month of the unobserved tail

def read(name):
    meta = json.loads((DATA/'sources.json').read_bytes())[name]
    p = DATA/(name+'.csv')
    assert hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() == meta['table_sha256']
    groups = defaultdict(dict)
    with p.open(encoding='utf8',newline='') as f:
        h = csv.reader(f)
        next(h)
        for g,t,*fields in h:
            assert t not in groups[g]
            groups[g][t] = tuple(Decimal(v) for v in fields)
    return groups

ORIG, STOCK = read('origins'), read('stocks')
DIV = sorted(k for k in ORIG if k.startswith('D'))
assert len(DIV)==9 and sorted(ORIG)==sorted(STOCK)==DIV+['USA']

def integer(x):
    assert int(x)==x
    return int(x)

def month(t):
    return int(t[:4])*12 + (int(t[-1])*3 if t[4]=='Q' else int(t[4:]))

@lru_cache(None)
def source(g,v,w=1):
    # Return capacity (loans) and a lower price (cents / loan).
    n,a,m = map(integer,ORIG[g][v])
    nl,nh = 1000*n-500*w,1000*n+500*w
    al,ah = (2*a-w)*500*K,(2*a+w)*500*K
    ml,mh = (2*m-w)*(K//2),(2*m+w)*(K//2)
    assert min(nl,al,ml)>0 and max(nl*mh,al)*ml <= min(nh*ml,ah)*mh
    cap = min(nh,ah//ml)
    assert max(nl,(al+mh-1)//mh) <= cap
    return cap,max(ml,al//cap)

@lru_cache(None)
def stock(g,t,w=1):
    n,a,h,*share = STOCK[g][t]
    n,a,h = integer(n)*1000,integer(a*B),integer(h)
    shares = tuple(2*integer(x*10) for x in share)
    assert abs(sum(shares)-2000) <= 4*w
    return n-500*w,n+500*w,a+w*(B//20),h,shares

def dates(end,history):
    return [k for k in sorted(STOCK['USA']) if k<=end and
            (k==end or history=='q' or (history=='y' and k.endswith('Q4')))]

def build(g,end,history='q',drift=1,width=1,targets=1,offset=0,
          bins=True,age=True):
    """Yields ordered cohort columns and integer survey inequalities. Mx <= b.
    Each row also carries a numerical scale used only in discovery.
    """
    assert history in ['q','y','s'] and drift>=0 and width in [1,2]
    ts=dates(end,history)
    assert 1<=targets<=len(ts) and ts[-1]==end
    months=[OLD]+[v for v in sorted(ORIG[g]) if month(v)<=month(end)]
    caps={v:source(g,v,width)[0] for v in months[1:]}
    prices={v:source(g,v,width)[1] for v in months[1:]}
    caps[OLD]=max(stock(g,t,width)[1] for t in ts)
    prices[OLD]=0
    cols=defaultdict(list)
    rows=[]
    costs=[]
    total=0
    for t in ts:
        low,high,dollars,mean,shares=stock(g,t,width)
        active=t in ts[-targets:]
        if active: total+=dollars
        left=len(costs)
        ages=[]
        for v in months:
            h=month(t)-month(v)
            if h<0: break
            cols[v].append(len(costs))
            costs.append(prices[v] if active else 0)
            ages.append(h+offset)
        def emit(label,vals,bound=0,scale=1):
            assert len(vals)==len(ages)
            rows.append((t+'_'+label,left,vals,bound,scale))
        emit('upper',[1]*len(ages),high)
        emit('lower',[-1]*len(ages),-low)
        if age:
            emit('age',[2*(a-mean-drift)-width for a in ages],scale=2)
        if not bins: continue
        # Closed on the right. Overlapping boundary choices are relaxed out.
        cut=(-100000,48,84,120,100000)
        for i in range(4):
            for j in range(i+1,5):
                if (i,j)==(0,4): continue
                s=sum(shares[i:j])
                tol=width*(j-i)
                inside=[int(cut[i]+drift<a<=cut[j]-drift) for a in ages]
                could=[int(cut[i]-drift<a<=cut[j]+drift) for a in ages]
                emit(f'in{i}{j}',[2000*z-s-tol for z in inside],scale=2000)
                emit(f'near{i}{j}',[s-tol-2000*z for z in could],scale=2000)
    assert set(cols)==set(caps)
    return caps,cols,rows,costs,total