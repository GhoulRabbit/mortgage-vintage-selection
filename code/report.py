"""Make the paper's numerical tables from the checked prices and sample counts."""
from model import *
from witness import audit,T0,T1
from fractions import Fraction
import io
import math

def save(name,rows):
    stream=io.StringIO(newline='')
    csv.writer(stream,lineterminator='\n').writerows(rows)
    (OUT/(name+'.csv')).write_bytes(stream.getvalue().encode('utf8'))

def fixed(x,precision=6):
    k=10**precision
    value=math.floor(x*k)
    return ('-' if value<0 else '')+str(abs(value)//k)+'.'+str(abs(value)%k).zfill(precision)

def main():
    if not __debug__: raise RuntimeError('Run Python without -O')
    docs=json.loads((OUT/'certificates.json').read_bytes())
    labels=list(dict.fromkeys(k.rsplit('_',1)[0] for k in docs))
    def dollars(label,g):
        doc=docs[label+'_'+g]
        assert doc['spec']['g']==g
        return Fraction(doc['integer_bound'],DOLLAR*P*doc['spec'].get('targets',1))
    def bn(label,groups):
        return fixed(sum(dollars(label,g) for g in groups)/10**9)
    def positive(label):
        return [g for g in DIV if dollars(label,g)>0]
    standard=[['case','USA_bn','division_sum_bn','sum_positive_bn','positive_divisions']]
    fees=[['history','fee_usd','penalized_bn','required_increases_loans_lower']]
    for label in labels:
        if 'fee' in label:
            fee=docs[label+'_'+DIV[0]]['fee']
            total=sum(dollars(label,g) for g in DIV)
            fees.append(['quarterly' if label.startswith('q') else 'annual',fee,
                         fixed(total/10**9),max(0,math.ceil(total/fee))])
        else:
            standard.append([label,bn(label,['USA']),bn(label,DIV),bn(label,positive(label)),len(positive(label))])
    save('bounds',standard)
    save('increases',[fees[0]]+sorted(fees[1:],key=lambda r:(r[0],r[1])))
    cols=['single','years','quarters','eight','qwide','qtwo','qexact']
    save('geography',[['group',*cols]]+[[g,*[bn(col,[g]) for col in cols]] for g in ['USA']+DIV])
    save('year_ends',[['year',*standard[0][1:]]]+[[yr,*next(x[1:] for x in standard if x[0]==('years' if yr==2021 else 'y'+str(yr)))] for yr in range(2013,2026)])
    rows=[['group','count_upper','volume_upper_usd','gap_per_loan_usd','relative_tail_percent','absolute_gap_pp',
           'sd_5pct_usd','tail_100k','tail_250k','tail_500k','tail_1m']]
    for label,groups in [('USA',['USA']),('DIV',DIV)]:
        bound=sum(dollars('quarters',g) for g in groups)
        n=sum(stock(g,T1)[1] for g in groups)
        a=sum(stock(g,T1)[2] for g in groups)//DOLLAR
        submitted=sum((2*integer(ORIG[g][v][1])+1)*500000 for g in groups for v in ORIG[g] if month(v)<=month(T1))
        threshold=math.isqrt(int(bound*bound/(19*20*n)))
        row=[label,n,a,fixed(bound/n),fixed(100*bound/(bound+a)),fixed(100*bound/submitted),threshold]
        for sd in (10**5,250000,500000,10**6):
            var=20*n*sd**2
            row.append(f'{math.ceil(10**7*var/(var+bound**2))/10**7:.7f}')
        rows.append(row)
    save('scale',rows)
    histories=json.loads((OUT/'histories.json').read_bytes())
    audited={k:audit(k.split('_')[0],paths) for k,paths in histories.items()}
    assert len(audited)==20
    for key,obs in audited.items():
        g=key.split('_')[0]
        assert obs[T1]/DOLLAR>=dollars('quarters',g)
        assert obs[T0]/DOLLAR>=dollars('y2019',g)
        assert obs['2025Q4']/DOLLAR>=dollars('y2025',g)
    dates=[T0,T1,'2025Q4']
    rows=[['unit','history',*dates,'change_2020_21_bn']]
    for unit in ['USA']+DIV+['DIV']:
        for tag in ['a','b']:
            selected=DIV if unit=='DIV' else [unit]
            vals=[sum(audited[g+'_'+tag][t] for g in selected) for t in dates]
            rows.append([unit,tag,*[fixed(v/B) for v in vals+[vals[1]-vals[0]]]])
            if unit in ['USA','DIV']:
                assert vals[0]>vals[1] if tag=='a' else vals[0]<vals[1]
    save('examples',rows)
    print(len(docs),'bounds,',len(histories),'histories, six tables.')

if __name__=='__main__': main()