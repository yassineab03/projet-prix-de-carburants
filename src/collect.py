"""Collecte officielle : un XML immuable et un manifeste par téléchargement."""
from pathlib import Path
from datetime import datetime, timezone
import csv
import hashlib
import io
import json
import zipfile
import xml.etree.ElementTree as ET
import requests

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'https://donnees.roulez-eco.fr/opendata/instantane'

def collect():
    raw = ROOT / 'data/raw'
    reports = ROOT / 'reports'
    raw.mkdir(parents=True, exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    stamp = now.strftime('%Y-%m-%d_%H%M%S_%fZ')
    record = dict(collected_at=now.isoformat(), source_url=SOURCE,
                  file_name='', status='error', file_size_bytes=0, error='')
    try:
        response = requests.get(SOURCE, timeout=(15, 120))
        response.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            members = [n for n in archive.namelist() if n.lower().endswith('.xml')]
            if len(members) != 1:
                raise ValueError('Un seul XML attendu dans le ZIP')
            payload = archive.read(members[0])
        tree = ET.fromstring(payload)
        if tree.tag != 'pdv_liste' or not tree.findall('pdv'):
            raise ValueError('Structure XML officielle non reconnue')
        path = raw / f'prix_carburants_{stamp}.xml'
        with path.open('xb') as handle:
            handle.write(payload)
        record.update(file_name=path.name, status='ok', file_size_bytes=len(payload))
        metadata = dict(record, sha256=hashlib.sha256(payload).hexdigest(),
                        source_page='https://www.prix-carburants.gouv.fr/rubrique/opendata/')
        path.with_suffix('.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
        print(f'Collecte OK : {path}')
        return path
    except Exception as exc:
        record['error'] = str(exc)
        raise
    finally:
        log = reports / 'collect_log.csv'
        exists = log.exists()
        with log.open('a', newline='', encoding='utf-8') as handle:
            writer = csv.DictWriter(handle, fieldnames=list(record))
            if not exists:
                writer.writeheader()
            writer.writerow(record)

if __name__ == '__main__':
    collect()
