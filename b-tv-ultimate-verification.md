# B-TV ULTIMATE · rapport de vérification
Contrôles du 10 décembre 2026. Ce fichier décrit la version publiée, pas les disponibilités futures.

## Adresses permanentes
- M3U : https://raw.githubusercontent.com/juliebgh/playlist-fr/main/b-tv-ultimate.m3u
- EPG : https://raw.githubusercontent.com/juliebgh/playlist-fr/main/b-tv-ultimate-epg.xml.gz

**107 chaînes en direct**, dont les 69 de la version élargie et 38 nouvelles dans ce livrable ; **8 documentaires/reportages individuels**, **2 films et 0 épisodes de séries** à la demande. Les chaînes cinéma ou séries qui diffusent en continu restent comptées en direct, pas comme des films ou épisodes à choisir.

EPG : 81 chaînes reliées, 1045 programmes dans cette première extraction, dernières données jusqu’au 13/12/2026. L’EPG ne contient pas de données inventées et ne couvre pas la VOD. Un flux sans grille peut rester lisible.

## Groupes présents
- 01 - Mes chaînes préférées : 5
- 02 - Télévision française : 43
- 03 - Crimes et enquêtes : 7
- 06 - Grands reportages et investigations : 6
- 07 - Psychologie et comportement humain : 1
- 09 - Mystères, sciences et découvertes : 6
- 10 - Nature, animaux et monde sauvage : 5
- 11 - Maison et décoration : 1
- 12 - Bricolage, jardin et astuces pratiques : 1
- 13 - Consommation et vie quotidienne : 2
- 14 - Films psychologiques et thrillers : 3
- 15 - Films incontournables : 13
- 16 - Séries incontournables : 19
- 19 - Divertissement et jeunesse : 4
- 20 - Sport et autres chaînes francophones : 1

Les groupes vides ne sont pas affichés dans TiviMate. Les titres à la demande portent leur propre entrée, logo quand le diffuseur le fournit, type et groupe ; le classement dans l’onglet VOD dépend de la version du lecteur. La [fiche officielle de TiviMate](https://play.google.com/store/apps/details?gl=FR&hl=fr&id=ar.tvplayer.tv) annonce EPG et M3U ; le téléviseur de l’utilisatrice n’a pas été testé.

## Contrôles effectués
- Playlist d’origine : 810 entrées passées en revue par format, provenance, langue/catégorie, doublons et présence de paramètres d’accès. Candidats sur des hôtes de diffusion plausibles ou une chaîne FAST gratuite ; pas de republication de jeton Plex, de chaîne payante non confirmée, ni de relais IP sans provenance. Les chaînes dont le financement ou l’audio ne sont pas vérifiables restent à confirmer. L’original et les versions précédentes restent intégralement intacts.
- Directs retenus : 69 déjà testés dans la version précédente (manifeste HLS), les nouveaux ont renvoyé un manifeste de média en direct, éventuellement après suivi d’une variante, ou figurent en double test audio et vidéo positif dans le [rapport V19](https://github.com/juliebgh/playlist-fr/blob/de6ca690fb92239bcd80a6367bd17dd8cb4bb455/v19-report.csv), cité dans l’inventaire. La dernière liste V19 a été reprise de façon sélective pour les sources gratuites identifiées, pas importée intégralement : le succès d’un flux ne prouve pas qu’il est libre d’accès ni autorisé à la redistribution. Aucun flux chiffré ou géobloqué n’a été forcé. Réseau de test et télévision peuvent avoir des résultats différents.
- VOD libre : licence explicite et attribution documentées dans le CSV et les crédits ; en-tête média et pistes analysés avec ffprobe. Les documentaires sont en français lorsque la source ou sa narration le confirme ; les films muets patrimoniaux sont indiqués. Le décodage WebM dépend du téléviseur. Les replays ARTE étaient techniquement accessibles pour une partie des tests, mais ne sont pas repris dans cette édition : les [CGU d’ARTE, §5.1](https://corporate.arte.tv/fr/conditions-generales-dutilisation-cgu/) réservent l’intégration hors plateforme à leur propre lecteur. Ils restent dans l’inventaire avec leurs liens officiels. Le test ne prouve pas la lecture intégrale sur le téléviseur.
- Les pages YouTube, les fiches d’émission, les vidéos de plateformes sous abonnement ou protégées, les extraits non compatibles et les liens temporaires ne sont pas déguisés en flux. Le catalogue web précédent et l’inventaire restent secondaires et ne sont pas nécessaires pour utiliser le M3U.
- [Crimes Enquêtes Faits Divers](https://www.samsung.com/fr/tvs/smart-tv/samsung-tv-plus/) : chaîne 4308 confirmée chez Samsung France. Première entrée des favoris : le [rapport V19 du dépôt](https://github.com/juliebgh/playlist-fr/blob/de6ca690fb92239bcd80a6367bd17dd8cb4bb455/v19-report.csv) documente deux lectures avec pistes vidéo et audio pour le même flux. Nos sondes indépendantes n’ont pas reproduit ces résultats depuis leur réseau. Disponibilité selon appareil, région et réseau, sans lecture promise. Le flux distinct d’Enquêtes de Choc a passé notre test HLS.
- Voyage au bout de l’enfer et Ultimate Airport Colombie/Pérou : pas de saison complète VF ou d’extrait avec flux externe public validé pour cette édition. Les liens des diffuseurs restent dans l’inventaire ; Ultimate Airport USA n’a pas été privilégié.
- Une panne, un changement de région, une restriction ou un code 429 dans l’environnement de test n’est pas la preuve qu’un programme a été retiré. Les candidats non sûrs restent dans l’inventaire ou les versions d’origine. Pas de promesse de plusieurs centaines de vidéos sans flux externe durable et vérifié.

## Suivi
Le script de maintenance local teste la structure, distingue un échec temporaire, conserve les versions et ne retire aucun flux. Le guide repart du fichier epg.xml.gz existant, avec garde-fou si la source est vide, trop ancienne ou si la couverture récente est trop faible. Les ajouts aux chaînes et vidéos restent validés avant l’écriture dans la même URL.
Un workflow GitHub est livré pour demander la régénération du seul EPG chaque jour et permettre un lancement manuel. Le premier passage n’est pas confirmé par ce rapport. Aucune autre playlist ne sera modifiée par ce workflow.
