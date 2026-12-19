"""XML instantané vers table station × carburant × collecte."""
import json
import xml.etree.ElementTree as ET
import pandas as pd
from collect import ROOT

def parse_file(path):
    metadata = json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
    rows = []
    for station in ET.parse(path).getroot().findall('pdv'):
        def coordinate(name):
            value = station.get(name)
            return float(value) / 100000 if value else None
        base = dict(station_id=station.get('id'), collected_at=metadata['collected_at'],
                    postal_code=station.get('cp'), city=station.findtext('ville'),
                    address=station.findtext('adresse'), latitude=coordinate('latitude'),
                    longitude=coordinate('longitude'), road_type_raw=station.get('pop'),
                    services=json.dumps([s.text for s in station.findall('services/service')], ensure_ascii=False),
                    ruptures=json.dumps([r.attrib for r in station.findall('rupture')], ensure_ascii=False),
                    closures=json.dumps([r.attrib for r in station.findall('fermeture')], ensure_ascii=False))
        for price in station.findall('prix'):
            rows.append(dict(base, fuel_type=price.get('nom'),
                             price_eur_l=float(price.get('valeur')),
                             price_updated_at=price.get('maj')))
    return pd.DataFrame(rows)

def parse_all():
    files = sorted((ROOT / 'data/raw').glob('prix_carburants_*.xml'))
    if not files:
        raise FileNotFoundError('Lancer collect.py avant parse.py')
    frame = pd.concat([parse_file(path) for path in files], ignore_index=True)
    output = ROOT / 'data/processed/prix_carburants.csv'
    output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output, index=False, encoding='utf-8-sig')
    print(f'{len(frame)} observations : {output}')
    return frame

if __name__ == '__main__':
    parse_all()
