"""Stand-alone single-date proof. Only the Python standard library is used."""
import csv
from pathlib import Path
from decimal import Decimal

data=Path(__file__).resolve().parents[1]/'data'
def main():
    with (data/'stocks.csv').open(encoding='utf8',newline='') as f:
        record,=[r for r in csv.DictReader(f) if (r['GEOID'],r['PERIOD'])==('USA','2021Q4')]
    count=int(record['TOT_LOANS'])*1000-500
    face=int(Decimal(record['TOT_LOANAMT'])*10**9)+50000000
    mean_twice=2*int(record['AVE_AGE_LOAN'])+3
    base=316550-550*mean_twice
    assert 316550-1100*288<=0 and base==250000
    cost=0
    touched=0
    years={}
    seen=set()
    with (data/'origins.csv').open(encoding='utf8',newline='') as f:
        for r in csv.DictReader(f):
            if r['GEOID']!='USA' or r['PERIOD']>'202112':continue
            v=r['PERIOD']
            h=12*(2021-int(v[:4]))+12-int(v[4:])
            assert h not in seen
            seen.add(h)
            cap=int(r['TOT_ORIG'])*1000+500
            floor=int(r['AVE_LOANAMT'])*1000-500
            penalty=cap*max(0,316550-1100*h-floor)
            if penalty:
                touched+=1
                years[v[:4]]=years.get(v[:4],0)+penalty
            cost+=penalty
    assert seen==set(range(288))
    for year,v in years.items():print(year,v)
    print('Affected vintages',touched)
    print('Before penalties (USD)',count*base-face)
    print('Total penalties (USD)',cost)
    print('Certified sorting gap (USD)',count*base-face-cost)
    assert count*base-face-cost==49621800000

if __name__=='__main__':main()
