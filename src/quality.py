"""Contrôle descriptif initial, sans suppression des données."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from collect import ROOT

def quality():
    df = pd.read_csv(ROOT / 'data/processed/prix_carburants.csv',
                     dtype={'station_id': str, 'postal_code': str})
    reports = ROOT / 'reports'
    summary = df.groupby('fuel_type')['price_eur_l'].agg(['count', 'min', 'median', 'max'])
    summary.to_csv(reports / 'resume_par_carburant.csv')
    df.isna().mean().mul(100).rename('missing_percent').to_csv(reports / 'valeurs_manquantes.csv')
    # Les dates XML sans fuseau sont interprétées en heure locale française.
    updated = pd.to_datetime(df.price_updated_at, errors='coerce')
    updated = updated.dt.tz_localize('Europe/Paris', ambiguous='NaT', nonexistent='NaT')
    collected = pd.to_datetime(df.collected_at, utc=True)
    ages = (collected - updated.dt.tz_convert('UTC')).dt.total_seconds() / 86400
    ages.describe().to_csv(reports / 'anciennete_prix_jours.csv')
    duplicates = int(df.duplicated(['station_id', 'fuel_type', 'collected_at']).sum())
    invalid = int(((df.price_eur_l <= 0) | (df.price_eur_l > 5)).sum())
    df.loc[(df.price_eur_l <= 0) | (df.price_eur_l > 5)].to_csv(reports / 'prix_a_verifier.csv', index=False)
    gas = df.loc[df.fuel_type.eq('Gazole'), 'price_eur_l']
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.hist(gas, bins=50, edgecolor='white')
    ax.set(title='Distribution des prix du gazole', xlabel='Prix (€/L)', ylabel='Observations')
    fig.tight_layout()
    fig.savefig(reports / 'histogramme_gazole.png', dpi=160)
    plt.close(fig)
    text = f'''# Contrôle initial

- Stations avec prix : {df.station_id.nunique()}
- Observations : {len(df)}
- Collectes distinctes : {df.collected_at.nunique()}
- Doublons station/carburant/collecte : {duplicates}
- Prix hors intervalle de vérification ]0, 5] €/L : {invalid}
- Dates de mise à jour illisibles ou ambiguës : {updated.isna().sum()}
- Prix mis à jour il y a plus de 7 jours : {(ages > 7).sum()}
- Dates de mise à jour postérieures à la collecte : {(ages < 0).sum()}

Le seuil de 5 €/L sert uniquement à signaler, sans supprimer.
Les ruptures et fermetures sont conservées et devront être traitées avant analyse.
Une photographie ne permet pas encore d'étudier l'évolution.
L'enseigne et la région nécessitent un enrichissement ultérieur.
'''
    (reports / 'controle_initial.md').write_text(text, encoding='utf-8')
    print(text)

if __name__ == '__main__':
    quality()
