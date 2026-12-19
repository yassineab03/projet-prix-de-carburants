"""Construire l'historique hors ligne depuis les archives quotidiennes du ministère."""
from pathlib import Path
from datetime import datetime, timedelta, timezone
import csv
import gzip
import hashlib
import json
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data/raw/historique'
DEST = ROOT / 'data/processed/historique'
FIRST = datetime(2026, 11, 12)
FUELS = {'Gazole','SP95','SP98','E10','E85','GPLc'}


def active(events, cutoff, fuel=None):
    for event in events:
        if fuel and event.get('nom', event.get('fuel')) != fuel:
            continue
        start, end = event.get('debut'), event.get('fin')
        if not start or (end and end < start):
            return True  # intervalle ambigu, exclusion prudente
        if datetime.fromisoformat(start) <= cutoff and (not end or cutoff < datetime.fromisoformat(end)):
            return True
    return False


def build():
    DEST.mkdir(parents=True, exist_ok=True)
    manifest = []
    output = DEST / 'prix_journaliers.csv.gz'
    temp = DEST / 'prix_journaliers.tmp.gz'
    with gzip.open(temp, 'wt', encoding='utf8', newline='', compresslevel=4) as stream:
        writer = csv.writer(stream)
        writer.writerow(['date','station_id','fuel_type','price_eur_l','price_updated_at','road','status'])
        for i in range(30):
            day = FIRST + timedelta(days=i)
            cutoff = day + timedelta(days=1) - timedelta(seconds=1)
            stamp = day.strftime('%Y%m%d')
            path = RAW / (stamp+'.zip')
            with ZipFile(path) as z:
                xml = z.read(f'PrixCarburants_quotidien_{stamp}.xml')
            root = ET.fromstring(xml)
            seen = {}
            duplicates = 0
            kept = 0
            for station in root.findall('pdv'):
                sid = station.attrib['id']
                closed = active(station.findall('fermeture'), cutoff)
                events = station.findall('rupture')
                for p in station.findall('prix'):
                    fuel, price, updated = (p.attrib[k] for k in ['nom','valeur','maj'])
                    if seen.get((sid,fuel)) == (updated,price):
                        duplicates += 1
                        continue
                    if (sid,fuel) in seen or fuel not in FUELS or not sid:
                        raise ValueError((stamp,sid,fuel))
                    seen[sid,fuel] = updated,price
                    age = cutoff - datetime.fromisoformat(updated)
                    if not 0 < float(price) <= 5:
                        reason = 'prix_invalide'
                    elif age < timedelta(0):
                        reason = 'futur'
                    elif closed:
                        reason = 'fermeture'
                    elif active(events, cutoff, fuel):
                        reason = 'rupture'
                    elif age > timedelta(days=7):
                        reason = 'ancien'
                    else:
                        reason = 'ok'
                        kept += 1
                    writer.writerow([day.date(),sid,fuel,price,updated,station.get('pop'),reason])
            if not kept:
                raise ValueError(stamp)
            manifest.append(dict(date=str(day.date()),url='https://donnees.roulez-eco.fr/opendata/jour/'+stamp,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                downloaded_at=datetime.fromtimestamp(path.stat().st_mtime,timezone.utc).isoformat(),
                rows=len(seen),duplicates=duplicates,eligible=kept))
    temp.replace(output)
    (RAW/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
    print(len(manifest),sum(m['rows'] for m in manifest),sum(m['eligible'] for m in manifest))


if __name__ == '__main__':
    build()
