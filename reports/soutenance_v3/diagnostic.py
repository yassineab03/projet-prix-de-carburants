"""Depuis la racine du dépôt : python reports/soutenance_v3/diagnostic.py"""
from pathlib import Path
import csv
from statistics import mean, median
out=Path(__file__).resolve().parent
root=out.parents[1]
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
rows=[]
for m in ['instantane_v2','quotidien']:
    tests=read(root/'reports/modelisation'/f'{m}_test.csv')
    roads={r['station_id']:r['road_type_raw'] for r in read(root/'data/processed/enriched'/m/'prices.csv') if r['fuel_type']=='Gazole'}
    assert len({r['station_id'] for r in tests})==len(tests)
    for code in ['A','R']:
        errors=[float(r['prix_predit'])-float(r['prix_reel']) for r in tests if roads[r['station_id']]==code]
        rows.append([m,code,len(errors),mean(errors),mean(map(abs,errors)),median(map(abs,errors)),mean(abs(e)>10 for e in errors)*100])
    for i in '012':
        selected=[r for r in tests if r['classe_reelle']==i]
        print(m,i,len(selected),sum(r['classe_predit']==i for r in selected))
with (out/'erreurs_routes.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f)
    w.writerow(['flux','route','stations','biais_ct','MAE_ct','mediane_abs_ct','plus_de_10_pct'])
    w.writerows(rows)

