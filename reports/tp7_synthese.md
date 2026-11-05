# TP 7 — Synthèse : Prefect, Node-RED et intégration continue

| Critère | Prefect (orchestrateur) | Node-RED (low-code) | Chaîne CI (GitHub Actions, GitLab CI) |
|---|---|---|---|
| Ce qui déclenche l'exécution | une planification (cron `0 6 * * 1`, chaque lundi 6 h), un clic Run / Quick run dans l'interface, un appel API, ou `python flow_mlops.py` | un événement : un bouton (inject), une minuterie (toutes les 10 s), une erreur (catch), un message HTTP | une modification du code : push, pull request, merge, tag (et parfois une planification) |
| Qui peut la modifier | un développeur : le workflow est du code Python (`flow_mlops.py`) | n'importe quel utilisateur ayant accès à l'éditeur web, à la souris, sans code | un développeur, via un fichier YAML du dépôt (`.github/workflows/*.yml`), relu en pull request |
| Ce qui se passe en cas d'échec | réessais automatiques (2 sur `rejouer_pipeline`), tâche fautive identifiée, exécution en rouge (`Failed`) avec ses journaux dans l'interface ; la règle de qualité arrête le flux et rien n'est promu | rien par défaut : l'erreur reste dans le nœud ; il faut la prévoir (nœud catch → alerte Debug + journal `reports/alertes.log`) ; un mauvais aiguillage peut masquer la panne (piège « otherwise ») | le job échoue, le commit ou la pull request est marqué en rouge, l'auteur est notifié, la fusion ou le déploiement est bloqué |
| Comment on la versionne | naturellement : `flow_mlops.py` est un fichier Python dans Git | par export manuel du JSON (`nodered/flows.json`) puis commit ; rien n'oblige à réexporter après une modification dans l'interface | naturellement : le YAML est dans le dépôt, versionné avec le code qu'il teste |
| Type de tâche adapté | traitements récurrents et longs écrits en Python : réentraînement, pipeline DVC, ETL, avec dépendances entre tâches, réessais, historique | brancher des traitements sur des événements, sans code : bouton métier, surveillance d'un service, alertes, intégrations HTTP simples | valider le CODE à chaque modification : tests, lint, construction d'image, déploiement contrôlé |

## Conclusion

Prefect exécute et surveille des **traitements** récurrents écrits en Python (ici le
réentraînement et sa règle de qualité F1 ≥ 0.82). Node-RED branche ces traitements sur des
**événements** (un bouton, une minuterie, une erreur) sans code : il a relancé le
réentraînement d'un clic (exécution `paper-muskox`) et détecté l'arrêt du modèle en service
(102 incidents horodatés dans `reports/alertes.log`). Une chaîne d'intégration continue
valide le **code** à chaque modification. Les trois sont complémentaires : la CI garantit que
le code est sain, Prefect exécute de façon fiable et observable, Node-RED rend l'ensemble
accessible et réactif aux événements.
