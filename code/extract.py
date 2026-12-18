"""Rebuild the frozen decimal tables from FHFA's public aggregate archives.
FHFA and NMDB are federally registered trademarks of the Federal Housing Finance
Agency. Independent research. No agency affiliation or endorsement.
    python code/extract.py [path_to_archives] [--download]
No account, API key, browser, or microdata required. Never overwrite the extract.
"""
from pathlib import Path
from decimal import Decimal
import csv, hashlib, io, json, sys, urllib.request, zipfile

root = Path(__file__).resolve().parents[1]
manifest = json.loads((root / 'data/sources.json').read_bytes())
divs = ['DENC','DESC','DMA','DMTN','DNE','DPAC','DSA','DWNC','DWSC']
measures = {'origins': ['TOT_ORIG','TOT_LOANAMT','AVE_LOANAMT'],
            'stocks': ['TOT_LOANS','TOT_LOANAMT','AVE_AGE_LOAN',
                       'PCT_TENURE_1_4','PCT_TENURE_5_7','PCT_TENURE_8_10','PCT_TENURE_11PL']}
def rebuild(archive, name):
    cols = measures[name]
    rows = {}
    with zipfile.ZipFile(archive) as arc:
        member, = arc.namelist()
        assert member == manifest[name]['member']
        with arc.open(member) as f:
            header = f.readline().decode('utf-8-sig').rstrip().split(',')
            assert header[3:7] == ['GEOID','GEONAME','MARKET','PERIOD']
            assert header[10:14] == ['SUPPRESSED','SERIESID','VALUE1','VALUE2']
            # The selected geographies and the All Mortgages label have no embedded commas.
            for row in f:
                if b',All Mortgages,' not in row:
                    continue
                v = row.decode().rstrip().split(',')
                assert len(v) == len(header)
                g, market, period, k = v[3], v[5], v[6], v[11]
                if g not in ['USA']+divs or market != 'All Mortgages' or k not in cols or int(period[:4]) > 2025:
                    continue
                assert v[10] == '0' and Decimal(v[12]).is_finite()
                cell = rows.setdefault((g,period), {})
                assert k not in cell
                cell[k] = v[12]
    dates = ([f'{y}{m:02d}' for y in range(1998,2026) for m in range(1,13)] if name == 'origins'
             else [f'{y}Q{m}' for y in range(2013,2026) for m in range(1,5)])
    assert set(rows) == {(g,t) for g in ['USA']+divs for t in dates}
    out = io.StringIO(newline='')
    writer = csv.writer(out,lineterminator='\n')
    writer.writerow(['GEOID','PERIOD',*cols])
    for g,t in sorted(rows):
        writer.writerow([g,t]+[rows[g,t][k] for k in cols])
    return out.getvalue().encode()

def main():
    if not __debug__: raise RuntimeError("Run Python without -O")
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    cache = Path(args[0]) if args else root/'archives'
    for name in measures:
        item = manifest[name]
        dest = cache / item['url'].rsplit('/',1)[-1]
        if '--download' in sys.argv and not dest.exists():
            cache.mkdir(parents=True,exist_ok=True)
            req = urllib.request.Request(item['url'],headers={'User-Agent':'NMDB aggregate replication'})
            with urllib.request.urlopen(req,timeout=120) as r:
                data = r.read()
            dest.write_bytes(data)
        digest = hashlib.sha256(dest.read_bytes()).hexdigest()
        if digest != item['archive_sha256']:
            raise SystemExit(f'Archive differs for {name}. Rolling URLs may be revised. Keep the frozen extracts.')
        tab = rebuild(dest,name)
        assert hashlib.sha256(tab).hexdigest() == item['table_sha256']
        assert tab == (root/'data'/(name+'.csv')).read_bytes()
        print(name, len(tab.splitlines())-1, 'observations, byte match')
if __name__ == '__main__':
    main()