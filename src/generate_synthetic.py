"""Simulation pédagogique explicite, sans modification des relevés officiels."""
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
SEED = 42
DAYS = 30
MAX_STATIONS = 2000


def generate():
    rng = np.random.default_rng(SEED)
    source = ROOT / 'data/processed/prix_carburants.csv'
    out = ROOT / 'data/synthetic'
    out.mkdir(parents=True, exist_ok=True)
    real = pd.read_csv(source, dtype={'station_id': str, 'postal_code': str})
    # Dernière observation disponible par couple, sans compter plusieurs fois les tests.
    latest = (real.sort_values('collected_at')
              .drop_duplicates(['station_id', 'fuel_type'], keep='last'))
    candidates = latest.drop_duplicates('station_id').sort_values('station_id')
    stations = candidates.sample(n=min(MAX_STATIONS, len(candidates)), random_state=SEED).copy()
    stations = stations.sort_values('station_id').reset_index(drop=True)
    stations = stations[['station_id', 'postal_code', 'city', 'latitude', 'longitude',
                         'road_type_raw', 'services']]
    stations = stations.rename(columns={'station_id': 'source_station_id'})
    stations.insert(0, 'station_id', [f'SYN_{i:05d}' for i in range(len(stations))])
    stations['is_synthetic'] = True
    stations['services_count'] = stations.services.map(lambda v: len(json.loads(v)) if pd.notna(v) else 0)
    # Zones fictives : catégories spatiales, PAS des régions administratives.
    lat = pd.to_numeric(stations.latitude, errors='coerce')
    lon = pd.to_numeric(stations.longitude, errors='coerce')
    lat_group = pd.cut(lat.rank(pct=True), [0, 1/3, 2/3, 1], labels=[0, 1, 2], include_lowest=True).astype(float).fillna(1).astype(int)
    lon_group = (lon.fillna(lon.median()) > lon.median()).astype(int)
    zone = lat_group.to_numpy() * 2 + lon_group.to_numpy()
    stations['zone_simulee'] = [f'Zone_fictive_{z+1}' for z in zone]
    brand = rng.choice(4, len(stations), p=[.35, .30, .25, .10])
    stations['enseigne_simulee'] = np.array(['Fictive_Eco', 'Fictive_Standard', 'Fictive_Services', 'Fictive_Premium'])[brand]
    stations['station_random_offset'] = rng.normal(0, .035, len(stations))
    stations['road_effect'] = np.where(stations.road_type_raw.eq('A'), .08, 0)
    stations['brand_effect'] = np.array([-.04, 0, .025, .06])[brand]
    stations['zone_effect'] = np.array([-.025, -.015, 0, .01, .02, .03])[zone]
    stations['services_effect'] = .002 * stations.services_count.clip(upper=15)
    stations['station_effect'] = stations[['station_random_offset', 'road_effect', 'brand_effect', 'zone_effect', 'services_effect']].sum(axis=1)
    pairs = latest[['station_id', 'fuel_type', 'price_eur_l']].rename(columns={'station_id': 'source_station_id', 'price_eur_l': 'source_price_eur_l'})
    pairs = stations.merge(pairs, on='source_station_id', validate='one_to_many')
    # Calibration uniquement du niveau central des carburants ; aucun effet réel estimé.
    centers = latest.groupby('fuel_type').price_eur_l.median().to_dict()
    pairs['fuel_reference_eur_l'] = pairs.fuel_type.map(centers)
    pairs['pair_random_offset'] = rng.normal(0, .012, len(pairs))
    pairs['price_scale'] = np.where(pairs.fuel_type.isin(['E85', 'GPLc']), .65, 1.)
    previous = (pairs.fuel_reference_eur_l + pairs.price_scale *
                (pairs.station_effect + pairs.pair_random_offset)).to_numpy()
    previous = np.round(np.maximum(previous, .10), 3)
    anchor = pd.to_datetime(real.collected_at, utc=True).max().date()
    dates = pd.date_range(pd.Timestamp(anchor) + pd.Timedelta(days=1), periods=DAYS)
    last_update = np.repeat(str(dates[0].date()), len(pairs)).astype(object)
    common = np.cumsum(rng.normal(0, .007, DAYS))
    frames = []
    curves = []
    for day, date in enumerate(dates):
        # Persistance : certains prix ne changent pas chaque jour.
        target = (pairs.fuel_reference_eur_l + pairs.price_scale *
                  (pairs.station_effect + pairs.pair_random_offset + common[day]) +
                  rng.normal(0, .006, len(pairs))).to_numpy()
        change = rng.random(len(pairs)) < .35
        if day == 0:
            change[:] = True
        new = np.round(np.maximum(target, .10), 3)
        actual_change = change & (new != previous)
        last_update[actual_change] = str(date.date())
        previous = np.where(change, new, previous)
        frame = pairs[['station_id', 'source_station_id', 'fuel_type', 'zone_simulee',
                       'enseigne_simulee', 'road_type_raw', 'services_count']].copy()
        frame['simulation_date'] = str(date.date())
        frame['simulation_day'] = day + 1
        frame['price_eur_l'] = previous
        frame['simulated_price_updated_on'] = last_update.copy()
        frame['is_synthetic'] = True
        frame['data_origin'] = 'simulation_seed_42'
        frame['availability_assumption'] = 'available_no_shortage_simulated'
        frames.append(frame)
        curves.append(dict(day=day+1, common_price_component=float(common[day])))
    data = pd.concat(frames, ignore_index=True)
    assert not data.duplicated(['station_id', 'fuel_type', 'simulation_date']).any()
    assert data.groupby('station_id').simulation_date.nunique().eq(DAYS).all()
    assert data.is_synthetic.all() and data.price_eur_l.gt(0).all()
    assert not data[['station_id', 'fuel_type', 'price_eur_l', 'zone_simulee', 'enseigne_simulee']].isna().any().any()
    data.to_csv(out / 'prix_synthetiques_30_jours.csv', index=False, encoding='utf-8-sig')
    stations.to_csv(out / 'stations_synthetiques.csv', index=False, encoding='utf-8-sig')
    pd.DataFrame(curves).to_csv(out / 'composante_temporelle_simulee.csv', index=False)
    daily = data.groupby(['simulation_date', 'fuel_type']).price_eur_l.mean().unstack()
    daily.to_csv(out / 'prix_moyens_simules.csv')
    fig, ax = plt.subplots(figsize=(10, 5))
    daily.plot(ax=ax)
    ax.set(title='DONNÉES SYNTHÉTIQUES — évolution simulée sur 30 jours', xlabel='Date fictive', ylabel='Prix simulé (€/L)')
    fig.tight_layout()
    fig.savefig(out / 'evolution_simulee.png', dpi=140)
    plt.close(fig)
    metadata = dict(seed=SEED, days=DAYS, stations=len(stations), rows=len(data),
                    station_fuel_pairs=len(pairs), source_file=str(source.relative_to(ROOT)),
                    source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                    simulation_start=str(dates[0].date()), simulation_end=str(dates[-1].date()),
                    fuel_medians_from_source=centers,
                    validation='passed: unique keys, 30 days/station, positive prices, synthetic flags, required fields',
                    caveat='All generated prices, dates, brands and zones are synthetic. No causal or real-world validation.')
    (out / 'manifest.json').write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(metadata, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    generate()
