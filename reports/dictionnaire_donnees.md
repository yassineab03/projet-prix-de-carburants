# Dictionnaire du CSV

Une ligne représente une station, un carburant et une collecte.
Les stations sans prix ne produisent pas de ligne de prix ; elles restent dans le XML.

| Colonne | Type logique | Origine et signification |
|---|---|---|
| station_id | texte | pdv/@id ; conserver comme identifiant |
| collected_at | date avec fuseau UTC | téléchargement local, manifeste JSON |
| postal_code | texte | pdv/@cp ; préserver les zéros initiaux |
| city | texte | ville déclarée |
| address | texte | adresse déclarée |
| latitude | décimal | pdv/@latitude divisé par 100000 |
| longitude | décimal | pdv/@longitude divisé par 100000 |
| road_type_raw | catégorie | pdv/@pop ; A autoroute, R route |
| services | liste JSON | services/service ; vide si aucun service déclaré |
| ruptures | liste JSON | attributs des éléments rupture |
| closures | liste JSON | attributs des éléments fermeture |
| fuel_type | catégorie | prix/@nom |
| price_eur_l | décimal | prix/@valeur, euros par litre |
| price_updated_at | date locale source | prix/@maj, dernière mise à jour déclarée |

En lisant le CSV avec pandas, préciser dtype pour station_id et postal_code.
