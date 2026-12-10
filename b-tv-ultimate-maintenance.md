# B-TV ULTIMATE · maintenance locale

Outil : `b-tv-ultimate-maintenance.py`, Python 3.9 ou plus récent, sans bibliothèque supplémentaire. Il s'exécute depuis le dépôt ou un répertoire de travail. Il ne modifie jamais le M3U, ne supprime pas de chaîne, ne recherche pas de clés, ne contourne pas les géorestrictions et ne publie rien sur GitHub.

## Vérifier la liste

```sh
python3 b-tv-ultimate-maintenance.py b-tv-ultimate.m3u \
  --report verification-locale.json --probe
```

Sans `--probe`, la vérification ne contactera aucun flux. Avec `--probe`, l'outil vérifie la syntaxe, signale les doublons d'URL exacts, refuse les liens avec identifiants/jetons ou menant à certains lecteurs web, puis contrôle un petit échantillon de données. Un résultat positif indique un en-tête média reconnu (dont MPEG-TS, MP4/ISO-BMFF ou WebM) ; un flux HLS est suivi jusqu'à sa première variante et un segment. Pour une entrée déclarée VOD HLS, le manifeste doit annoncer une fin. Les flux chiffrés ne déclenchent aucune recherche de clé. Ce test **ne prouve pas** la lecture intégrale, la présence de l'audio français, la compatibilité avec le téléviseur, l'offre disponible dans chaque pays ou les droits de diffusion.

Si l'environnement impose un proxy HTTPS de confiance qui filtre les réseaux privés et ne laisse pas résoudre localement les hôtes publics, ajouter `--proxy-dns`. Ne pas activer cette option derrière un proxy non filtrant.

Un incident HTTP, DNS, de format ou un délai d'attente reste **à vérifier**, pas **à supprimer**. Une vérification simultanée est limitée par défaut à quatre requêtes ; réduire `--jobs` à 1 ou 2 si une plateforme limite les requêtes. Relire les échecs, tester à plusieurs heures et conserver la dernière version saine. Le rapport ne contient pas les URL des flux. Réutilise le même chemin de rapport pour les contrôles réseau : après trois échecs consécutifs, l'entrée est signalée pour revue manuelle sans être supprimée. Utilise des chemins différents pour le contrôle syntaxique et les prochains contrôles réseau si tu veux conserver le compteur.

## Régénérer un guide EPG filtré

```sh
python3 b-tv-ultimate-maintenance.py b-tv-ultimate.m3u \
  --epg-source 'https://raw.githubusercontent.com/juliebgh/playlist-fr/main/epg.xml.gz' \
  --epg-out b-tv-ultimate-epg.xml.gz \
  --report verification-locale.json
```

Le guide est limité aux `tvg-id` des chaînes en direct et aux programmes à venir sur sept jours. Pas de grille fictive, pas de guide pour la VOD. Si la source est vide, périmée, trop volumineuse ou couvre moins de 60 % des identifiants déclarés dans les 24 prochaines heures, l'ancien guide est conservé et la commande retourne le code 2. La couverture doit être appréciée par rapport aux identifiants pour lesquels la source fournit réellement un programme ; on peut adapter `--min-coverage` après vérification manuelle, sans utiliser un guide vide.

Une sauvegarde locale dans `.versions/` est créée avant le remplacement du XMLTV ou du rapport. Le M3U initial n'est jamais réécrit. Les URL HTTPS publiques sans jetons sont les seules candidates à une publication manuelle. Pour un ajout, vérifier également la légitimité de la source, la piste française et l'absence de protection avant de l'intégrer au même fichier permanent. Ne pas versionner les journaux bruts, URL temporaires ou jetons.

## Routine suggérée

- Vérifier les flux périodiquement, conserver les résultats localement et inspecter les échecs répétés avant toute décision.
- Actualiser l'EPG après renouvellement de la source. Contrôler la couverture et les dates, puis ne publier que le nouveau XMLTV validé.
- Ajouter par lots les nouvelles sources vérifiées, sous le même nom de M3U. Conserver les anciennes versions avec Git et actualiser TiviMate sans nouvel import.
- Aucun minuteur ni mécanisme de publication automatique n'est installé par ce script.
