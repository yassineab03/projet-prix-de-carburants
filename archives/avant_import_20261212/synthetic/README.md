# Jeu SYNTHÉTIQUE — simulation pédagogique

Ces données ne sont pas des relevés officiels. Ne pas les concaténer avec
data/processed/prix_carburants.csv pour tirer des conclusions sur la France.

## Reproduire

Depuis la racine du projet :
`.venv\Scripts\python.exe src\generate_synthetic.py`

Graine aléatoire 42. À entrée et environnement identiques, la génération est
reproductible. Le script réécrit uniquement ses fichiers dans data/synthetic.
Les fichiers réels et la tâche quotidienne désactivée ne sont pas modifiés.

## Contenu et provenance

- prix_synthetiques_30_jours.csv : panel de prix entièrement simulés, sur 30 jours
  consécutifs fictifs, après la dernière collecte réelle. Aucun téléchargement futur.
- stations_synthetiques.csv : 2 000 stations échantillonnées au maximum ; identifiants
  SYN distincts. Source_station_id permet la traçabilité. Localisation, code de route,
  services et carburants proposés proviennent de la base existante, sans vérification
  géographique supplémentaire. L'indicateur is_synthetic concerne la ligne générée.
- manifest.json : taille réelle du résultat, dates fictives, paramètres et empreinte source.
- composante_temporelle_simulee.csv : marche aléatoire commune utilisée.
- prix_moyens_simules.csv et evolution_simulee.png : aperçu de la simulation.

## Hypothèses, pas résultats observés

Les médianes réelles par carburant servent de niveaux de référence. Les prix réels
individuels ne sont pas prolongés : il s'agit d'une nouvelle population simulée.
Les effets suivants sont ajoutés par construction : autoroute +0,08 €/L ; enseignes
Fictive_Eco -0,04, Standard 0, Services +0,025, Premium +0,06 ; six zones entre
-0,025 et +0,03 ; services +0,002 par service, plafonné à 15. Les zones sont des
groupes spatiaux fictifs : elles ne correspondent PAS aux régions administratives.
Les enseignes sont attribuées au hasard et ne décrivent PAS les vraies stations.

Un décalage station normal (écart-type 0,035), un décalage station/carburant
(0,012), une composante temporelle commune (incréments 0,007) et un bruit journalier
(0,006) apportent de la variation. Les effets structurels et temporels sont réduits
par un facteur 0,65 pour E85/GPLc. Probabilité quotidienne de mise à jour : 35 %.
Prix arrondis à 0,001 €/L, plancher 0,10. Disponibilité constante supposée ; aucune
rupture ni fermeture simulée. La vraisemblance n'est pas une validation économique.

## Utilisation dans le projet

Ce panel suffit en volume pour un exercice de statistiques, régression et clustering.
La question étudiée devient : « Les méthodes retrouvent-elles les relations du
scénario simulé ? ». Il ne répond pas empiriquement à la problématique nationale.
Pour une analyse par vraie région et vraie enseigne, enrichir les données réelles.
Demander à l'enseignant si un volet synthétique est accepté pour le rendu.

Pour les modèles : séparer apprentissage/test par station pour tester la
généralisation à de nouvelles stations, ou par date pour une évaluation temporelle.
Éviter un découpage aléatoire des lignes qui partage la même station entre les deux.
Ne pas utiliser source_station_id, station_id ou les colonnes *_effect et
*_offset comme variables explicatives : elles exposent le mécanisme générateur.
Ces dernières sont fournies uniquement pour auditer la simulation.

Pour le clustering : agréger à une ligne par station et choisir les variables
selon l'objectif. Des profils détectés ne constituent pas une segmentation réelle
validée ; aucune classe cible n'est fournie et aucun nombre de groupes n'est imposé.

## Mention à inclure dans le rapport

« Nous avons utilisé un jeu synthétique de 30 jours, calibré sur les médianes
de prix d'un échantillon officiel. Les prix, dates, enseignes et zones du scénario
sont simulés. Les relations détectées reflètent les hypothèses du générateur et
ne démontrent pas de relations réelles ou causales sur le marché français. »
