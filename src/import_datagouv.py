"""Conversion locale des deux exports JSON référencés sur data.gouv.fr."""
from pathlib import Path
from datetime import datetime, timezone
import csv
import json
import hashlib

DATA = Path(__file__).resolve().parents[1] / "data"
SOURCES = {
    "instantane_v2": ("prix-des-carburants-en-france-flux-instantane-v2", "prix_carburants.csv"),
    "quotidien": ("prix-carburants-quotidien", "prix_carburants_quotidien.csv"),
}


def events(value):
    items = json.loads(value) if value else []
    if isinstance(items, dict):
        items = [items]
    return [{k.lstrip("@"): v for k, v in item.items()} for item in items]


def convert(source, dataset, filename):
    raw = DATA / "raw" / (dataset + ".json")
    content = raw.read_bytes()
    records = json.loads(content)
    # Le quotidien répète chaque prix pour chaque événement de la station.
    alerts = {}
    for row in records:
        station = alerts.setdefault(row["id"], {"rupture": [], "fermeture": []})
        for field, items in station.items():
            for event in events(row.get(field)):
                if event not in items:
                    items.append(event)
    timestamp = datetime.fromtimestamp(raw.stat().st_mtime, timezone.utc).isoformat()
    output = DATA / "processed" / filename
    temp = output.with_suffix(".tmp")
    stations, keys = set(), set()
    seen = set()
    count = 0
    with temp.open("w", encoding="utf-8-sig", newline="") as stream:
        for row in records:
            geo = row["geom"] or {}
            if source == "instantane_v2":
                prices = events(row["prix"])
            else:
                prices = [dict(nom=row["prix_nom"], valeur=row["prix_valeur"], maj=row["prix_maj"])]
            for price in prices:
                if price["valeur"] is None:
                    continue
                key = (row["id"], price["nom"], price["maj"], float(price["valeur"]))
                if key in seen:
                    continue
                seen.add(key)
                entry = dict(station_id=row["id"], collected_at=timestamp, postal_code=row["cp"],
                             city=row["ville"], address=row["adresse"], latitude=geo.get("lat"),
                             longitude=geo.get("lon"), road_type_raw=row["pop"],
                             services=json.dumps(row["services_service"] or [], ensure_ascii=False),
                             ruptures=json.dumps(alerts[row["id"]]["rupture"]),
                             closures=json.dumps(alerts[row["id"]]["fermeture"]) if "fermeture" in row else None,
                             fuel_type=price["nom"], price_eur_l=float(price["valeur"]),
                             price_updated_at=price["maj"], source=source,
                             region=row.get("region") or row.get("reg_name"),
                             department=row.get("departement") or row.get("dep_name"))
                if not count:
                    writer = csv.DictWriter(stream, fieldnames=entry)
                    writer.writeheader()
                writer.writerow(entry)
                count += 1
                stations.add(row["id"])
                keys.add((row["id"], price["nom"]))
    if not count or (source == "instantane_v2" and count != len(keys)):
        raise ValueError(f"Contrôler les données de {source}")
    temp.replace(output)
    return dict(url=f"https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/{dataset}/exports/json",
                downloaded_at=timestamp, sha256=hashlib.sha256(content).hexdigest(),
                records=len(records), csv=filename, prices=count, stations_with_prices=len(stations),
                station_fuel_pairs=len(keys))


if __name__ == "__main__":
    manifest = {key: convert(key, *params) for key, params in SOURCES.items()}
    report = json.dumps(manifest, indent=2)
    (DATA / "raw/manifest.json").write_text(report, encoding="utf-8")
    print(report)
