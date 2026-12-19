# Source et conventions

Page officielle : https://www.prix-carburants.gouv.fr/rubrique/opendata/
Flux : https://donnees.roulez-eco.fr/opendata/instantane
Format : ZIP contenant un XML. Licence ouverte indiquée par le producteur.

Chaque collecte dispose d'un manifeste JSON avec son horodatage UTC et son URL.
Les dates XML de mise à jour sont conservées telles quelles ; les contrôles
les interprètent en Europe/Paris. Elles diffèrent de l'heure de téléchargement.

Selon la documentation officielle : prix en euros par litre ; coordonnées source
à diviser par 100000 ; pop A = autoroute et R = route.
La source ne fournit ni nom ni marque de station. Ne pas inventer l'enseigne.
La région devra être enrichie avec un référentiel géographique adapté ; un code
postal ne constitue pas toujours une clé suffisante pour une jointure communale.

Les prix sont déclaratifs. Une collecte peut inclure des prix anciens.
Les ruptures et fermetures sont conservées : leur traitement sera nécessaire
pour distinguer un prix déclaré d'un carburant effectivement disponible.
