"""Nettoyage auditable utilisé par le notebook, sans modifier les sources."""
import json
from functools import lru_cache
import numpy as np
import pandas as pd

FUELS = {'Gazole', 'SP95', 'SP98', 'E10', 'E85', 'GPLc'}
FUEL_IDS = {'Gazole': '1', 'SP95': '2', 'E85': '3', 'GPLc': '4', 'E10': '5', 'SP98': '6'}

def parse_list(value):
    try:
        parsed = json.loads(value) if isinstance(value, str) else value
        return parsed if isinstance(parsed, list) else None
    except (ValueError, TypeError):
        return None

@lru_cache(maxsize=50000)
def source_time(value):
    ts = pd.to_datetime(value, errors='coerce') if value else pd.NaT
    if pd.isna(ts):
        return pd.NaT
    return ts.tz_localize('Europe/Paris', ambiguous='NaT', nonexistent='NaT').tz_convert('UTC') if ts.tzinfo is None else ts.tz_convert('UTC')

def availability(events, fuel, observed_at, is_rupture):
    """Intervalle début inclus, fin exclue ; booléen nullable si ambigu."""
    if events is None or pd.isna(observed_at):
        return pd.NA
    unknown = False
    for event in events:
        if not isinstance(event, dict):
            unknown = True
            continue
        if is_rupture:
            event_id, name = str(event.get('id', '')), event.get('nom')
            if not event_id and not name:
                unknown = True
                continue
            if event_id != FUEL_IDS.get(fuel) and name != fuel:
                continue
        start, end = source_time(event.get('debut')), source_time(event.get('fin'))
        if pd.isna(start) or (event.get('fin') and pd.isna(end)) or (pd.notna(end) and end < start):
            unknown = True
            continue
        if start <= observed_at and (pd.isna(end) or observed_at < end):
            return True
    return pd.NA if unknown else False

FILES = {'instantane_v2': 'prix_carburants.csv', 'quotidien': 'prix_carburants_quotidien.csv'}


def clean_dataset(root, mode='instantane_v2', max_age_days=7):
    path = root / 'data/processed' / FILES[mode]
    df = pd.read_csv(path, dtype={'station_id': 'string', 'postal_code': 'string'})
    if df.empty or not df.source.eq(mode).all():
        raise ValueError(f'Flux vide ou incorrect dans {path}')
    input_rows = len(df)
    df['source_row'] = np.arange(len(df))
    df['observed_at'] = pd.to_datetime(df.collected_at, errors='coerce', utc=True)
    df['updated_at'] = pd.to_datetime(df.price_updated_at.map(source_time), utc=True)
    for col in ['region', 'department', 'station_id', 'fuel_type', 'road_type_raw', 'city', 'postal_code']:
        df[col] = df[col].astype('string').str.strip().replace('', pd.NA)
    df['road_type_raw'] = df.road_type_raw.str.upper()
    for col in ['latitude', 'longitude', 'price_eur_l']:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    valid_gps = df.latitude.between(-90, 90) & df.longitude.between(-180, 180) & ~(df.latitude.eq(0) & df.longitude.eq(0))
    df['flag_invalid_gps'] = ~valid_gps
    df.loc[~valid_gps, ['latitude', 'longitude']] = np.nan
    df['flag_invalid_postal_code'] = ~df.postal_code.str.fullmatch(r'\d{5}', na=False)
    df.loc[df.flag_invalid_postal_code, 'postal_code'] = pd.NA
    df['flag_unknown_road'] = ~df.road_type_raw.isin(['A', 'R'])
    df.loc[df.flag_unknown_road, 'road_type_raw'] = pd.NA
    services = df.services.map(parse_list)
    df['flag_invalid_services'] = services.map(lambda x: x is None or any(not isinstance(s, str) for s in x))
    services = services.map(lambda x: sorted(set(s.strip() for s in (x or []) if isinstance(s, str) and s.strip())))
    df['services_count'] = services.map(len).astype(float)
    df.loc[df.flag_invalid_services, 'services_count'] = np.nan
    terms = {'shop': 'boutique', 'wash': 'lavage', 'restaurant': 'restauration', 'atm': 'distributeur automatique de billets', 'automate_24h': 'automate cb 24/24'}
    service_cols = []
    for name, term in terms.items():
        col = 'service_' + name
        service_cols.append(col)
        df[col] = services.map(lambda values: float(any(term in s.lower() for s in values)))
        df.loc[df.flag_invalid_services, col] = np.nan
    df['services'] = services.map(lambda x: json.dumps(x, ensure_ascii=False))
    df['age_days'] = (df.observed_at - df.updated_at).dt.total_seconds() / 86400
    df['flag_invalid_key'] = df.station_id.isna() | ~df.fuel_type.isin(FUELS) | df.observed_at.isna()
    df['flag_invalid_price'] = ~np.isfinite(df.price_eur_l) | df.price_eur_l.le(0)
    df['flag_price_to_review'] = df.price_eur_l.gt(5)
    df['flag_invalid_updated_at'] = df.updated_at.isna() | df.age_days.lt(0)
    df['flag_stale_price'] = df.age_days.gt(max_age_days)
    df['observation_date'] = df.observed_at.dt.tz_convert('Europe/Paris').dt.strftime('%Y-%m-%d')
    for field, output in [('ruptures', 'active_rupture'), ('closures', 'active_closure')]:
        if field == 'closures' and mode == 'instantane_v2':
            df[output] = pd.array([pd.NA] * len(df), dtype='boolean')
        else:
            df[output] = pd.array([availability(parse_list(events), fuel, timestamp, field == 'ruptures')
                for events, fuel, timestamp in zip(df[field], df.fuel_type, df.observed_at)], dtype='boolean')
    df['closure_not_reported'] = mode == 'instantane_v2'
    df['flag_availability_unknown'] = df.active_rupture.isna() | df.active_closure.isna()
    df['availability_pass'] = (~df.active_rupture.fillna(True) &
                               (df.closure_not_reported | ~df.active_closure.fillna(True)))
    df['flag_missing_region'] = df.region.isna()
    df['flag_missing_department'] = df.department.isna()
    key = ['station_id', 'fuel_type', 'observed_at']
    df['flag_duplicate'] = df.duplicated(key, keep='last')
    df['flag_conflicting_duplicate'] = df.groupby(key, dropna=False).price_eur_l.transform('nunique').gt(1)
    structural = ~(df.flag_invalid_key | df.flag_invalid_price | df.flag_duplicate | df.flag_conflicting_duplicate)
    df['structurally_valid'] = structural
    latest = df.loc[structural].groupby('observation_date').observed_at.max()
    df['selected_daily_snapshot'] = structural & df.observed_at.eq(df.observation_date.map(latest))
    df['eligible_price_analysis'] = (df.selected_daily_snapshot & ~df.flag_invalid_updated_at &
        ~df.flag_stale_price & ~df.flag_price_to_review & df.availability_pass)
    flags = [c for c in df if c.startswith('flag_')]
    audit = df[flags].sum().astype(int).rename('rows_flagged').to_frame()
    daily = df.loc[df.selected_daily_snapshot].copy()
    eligible = daily.loc[daily.eligible_price_analysis].copy()
    report = dict(mode=mode, input_rows=input_rows, flags_may_overlap=True,
        daily_rows=len(daily), eligible_rows=len(eligible), eligible_stations=int(eligible.station_id.nunique()),
        days=int(daily.observation_date.nunique()), max_age_days=max_age_days, service_features=service_cols)
    return df, daily, eligible, audit, report
