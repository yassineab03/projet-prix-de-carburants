# Prix des carburants en France — import du 12 décembre 2026

Les exports JSON et le manifeste de provenance sont dans data/raw. Pour reconstruire les CSV depuis ces fichiers, exécuter `.venv\Scripts\python.exe src/import_datagouv.py`.

- [Instantané v2](https://www.data.gouv.fr/datasets/prix-des-carburants-en-france-flux-instantane-v2-amelioree) → data/processed/prix_carburants.csv
- [Quotidien](https://www.data.gouv.fr/datasets/prix-des-carburants-en-france-flux-quotidien-1) → data/processed/prix_carburants_quotidien.csv

Chaque CSV conserve la première occurrence par station, carburant, date de mise à jour et montant. Les ruptures sont regroupées par station avant dédoublonnage. Les stations sans prix restent dans les JSON. Le flux instantané ne renseigne pas les fermetures. collected_at indique le téléchargement, price_updated_at la mise à jour du prix. Ne pas additionner les flux.

Les anciens jeux et matrices sont archivés sous archives/avant_import_20261212. Le notebook 01_nettoyage_pretraitement.ipynb traite les deux flux séparément. Exécuter toutes ses cellules avec le noyau du projet. Les résultats se trouvent dans data/processed/preprocessing/{instantane_v2,quotidien} et reports/preprocessing. Les anciens rapports hors de ce dossier décrivent la phase précédente. Éviter run_daily.py et parse.py qui ciblent l’ancien flux XML et peuvent remplacer le CSV instantané.

## Analyses après le nettoyage

Exécuter dans l’ordre les notebooks 02, 03 et 04 avec le noyau du projet. Depuis la racine, le lanceur accepte aussi le nom du fichier, par exemple `.venv\Scripts\python.exe src/execute_preprocessing_notebook.py 03_modelisation_supervisee.ipynb`.

- 02 enrichit les stations par identifiant et distance maximale de 200 m et exporte les tables dans data/processed/enriched. Référentiel Chiffrex, © contributeurs OpenStreetMap, ODbL. Consulter reports/exploration/sources.json pour la provenance.
- 03 compare les modèles sur trois plis groupés par station. Les pipelines sauvegardés dans reports/modelisation concernent le gazole et utilisent des centimes par litre. Les codes de classe 0, 1 et 2 désignent les prix économiques, intermédiaires et élevés.
- 04 compare quatre méthodes sur échantillon puis décrit le réseau complet avec K-Means. Les fichiers reports/clustering/*_stations.csv donnent le groupe de chaque station. Les silhouettes de 0,24 et 0,29 indiquent un chevauchement des groupes. Ces profils restent exploratoires.

## 05 · Évolution des prix sur 30 jours

Les 30 ZIP quotidiens du 12 novembre au 11 décembre 2026 sont conservés dans data/raw/historique avec leurs URL et empreintes SHA-256. Le flux quotidien déjà importé recouvre le dernier jour. Le notebook ne le compte pas deux fois.

Pour reconstruire les résultats hors ligne depuis la racine, exécuter les deux commandes suivantes.

```powershell
.venv\Scripts\python.exe src/build_history.py
.venv\Scripts\python.exe src/execute_preprocessing_notebook.py 05_analyse_temporelle.ipynb
```

La table data/processed/historique/prix_journaliers.csv.gz inclut les exclusions. Consulter [la synthèse](reports/temporal/synthese.md) et les tableaux de reports/temporal. Les notebooks 01 à 04 restent centrés sur les deux exports initiaux.

## Documentation historique
# Prix des carburants en France — première phase

## Notebook de nettoyage et prétraitement

Ouvrir `notebooks/01_nettoyage_pretraitement.ipynb` et sélectionner le noyau
`.venv/Scripts/python.exe`, puis **Run All**. Le notebook est commenté en français.
Les dépendances supplémentaires sont dans `requirements-notebook.txt`.

Il traite séparément les données officielles et synthétiques, produit des
indicateurs d'anomalies, choisit une photographie par jour, filtre les prix anciens
et indisponibles et prépare des matrices pour régression et clustering.
Le seuil d'ancienneté (7 jours par défaut) est paramétrable et une comparaison
3/7/14 jours est affichée. Les matrices de régression sont ajustées sur les
stations d'apprentissage seulement. Aucun modèle n'est encore entraîné.

Exports : `data/processed/preprocessing/official/` et `synthetic/`.
Audits, bilan et manifeste : `reports/preprocessing/`.
Les sources sont préservées et leur empreinte est vérifiée par le notebook.

Pour le vérifier sans l'interface :
`.venv\Scripts\python.exe src\execute_preprocessing_notebook.py`
Le fichier `src/build_preprocessing_notebook.py` reconstruit une version sans
résultats ; ne pas le relancer pour conserver des modifications manuelles du notebook.

## Jeu synthétique pédagogique ajouté

Le dossier `data/synthetic/` contient un panel de 30 jours fictifs : 2 000
stations, 6 705 couples station/carburant et 201 150 observations. Les dates
du 11 novembre au 10 décembre 2026 sont simulées, y compris les dates futures.
Voir `data/synthetic/README.md` pour la méthode, les limites et la mention
à inclure dans le rapport. Génération : `.venv\Scripts\python.exe src\generate_synthetic.py`.
Les données officielles sont conservées séparément.

La collecte quotidienne a été désactivée à la demande de l'utilisateur.
La section historique ci-dessous décrit sa configuration initiale, pas son état actuel.

Projet préparé dans le dossier existant « Projet - Prix de carburants ».

## Démarrer dans PyCharm

Ouvrir ce dossier. Dans Settings > Project > Python Interpreter, sélectionner
`.venv/Scripts/python.exe` (Python 3.14). Ouvrir `src/run_daily.py`, puis Run.
Le script collecte une photographie officielle, reconstruit le CSV de toutes
les collectes locales et produit les contrôles. Les chemins sont calculés depuis
les scripts : le répertoire de travail n'affecte pas les résultats.

Dans le terminal PowerShell, la même opération est :

```powershell
.\.venv\Scripts\python.exe src\run_daily.py
```

## Organisation

- data/raw : XML originaux et manifestes JSON (date UTC, URL, empreinte SHA-256).
- data/processed : CSV reconstruit à partir des XML, encodage UTF-8 avec BOM.
- src/collect.py : téléchargement ; parse.py : extraction ; quality.py : contrôles.
- src/run_daily.py : exécution de la première phase en une commande.
- clean.py, features.py, explain.py, cluster.py : emplacements des phases futures.
- notebooks : explorations futures ; reports : contrôles, graphiques et documentation.
- requirements.txt : bibliothèques ; requirements-lock.txt : versions installées.

## Collecte à plusieurs dates

Lancer run_daily.py quotidiennement à heure fixe, par exemple 18 h, heure du Maroc.
Deux exécutions le même jour vérifient le fonctionnement mais ne remplacent pas
plusieurs jours d'observation. Conserver tous les fichiers bruts.

Pour automatiser avec le Planificateur de tâches Windows :
1. Créer une tâche quotidienne à 18 h.
2. Programme : chemin absolu vers `.venv/Scripts/python.exe`.
3. Arguments : chemin absolu vers `src/run_daily.py`, entre guillemets.
4. Démarrer dans : racine du projet.
5. Tester et vérifier reports/collect_log.csv. Le PC doit être allumé et connecté.

La tâche Windows `Carburants-Datamining-Collecte-Quotidienne` a été enregistrée
et testée avec succès (code retour 0). Prochaine exécution prévue le
10 novembre 2026 à 18 h, heure locale du PC (Casablanca).
Elle fonctionne lorsque la session utilisateur est ouverte ; si une échéance
est manquée, Windows tentera le lancement dès que possible.
Les trois relevés du premier jour sont des tests techniques, pas trois jours
d'historique. Le journal conserve aussi les échecs réseau des essais initiaux.

## Validation avant la suite

- [ ] Interpréteur PyCharm sélectionné et exécution réussie.
- [ ] XML et manifeste sauvegardés sans écrasement.
- [ ] CSV et contrôle initial disponibles.
- [ ] Dates de collecte et de mise à jour comprises.
- [ ] Prochaine collecte quotidienne organisée.
- [ ] Prix suspects, ruptures et fermetures examinés avant modélisation.

L'analyse descriptive peut commencer pendant la constitution de l'historique.
L'évolution temporelle requiert plusieurs dates. Aucun modèle n'est entraîné ici.




