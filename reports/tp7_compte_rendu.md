# TP 7 — Automatiser les workflows MLOps — Compte rendu

Environnement : Windows 11, Python 3.11.9, Prefect 3.9.1, Node.js v22.23.2, DVC 3.67.1.

## Aide-mémoire : démarrer les serveurs du TP 7

Ouvrir **un terminal PowerShell par serveur**. Dans **chaque** nouveau terminal, commencer par :

```powershell
cd C:\Users\DELL\Downloads\tp_mlops\tp-mlops
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.venv\Scripts\Activate.ps1
```

Puis, dans cet ordre :

| Terminal | Rôle | Port | Commande |
|---|---|---|---|
| 1 | Serveur Prefect (interface + API) | 4200 | `prefect server start` |
| 2 | Commandes (flow, déploiement, git) | — | voir ci-dessous |
| 3 | Worker Prefect (exécute les flows) | — | `prefect worker start --pool pool-tp` |
| 4 | Node-RED | 1880 | `node-red` |
| 5 | Serveur MLflow | 5000 | `mlflow server --host 127.0.0.1 --port 5000` |
| 6 | Modèle FLAML en service | 8101 | voir ci-dessous |

**Terminal 1 : Prefect**

```powershell
prefect server start
```

**Terminal 2 : réglage à faire une seule fois** (déjà fait, il est mémorisé dans le profil `local`)

```powershell
prefect config set PREFECT_API_URL=http://127.0.0.1:4200/api
```

**Terminal 3 : worker** (sans lui, une exécution reste « Scheduled »)

```powershell
prefect worker start --pool pool-tp
```

**Terminal 4 : Node-RED** (pas besoin d'activer `.venv`, mais `Set-ExecutionPolicy` oui)

```powershell
node-red
```

Si PowerShell refuse : `node-red.cmd`.

**Terminal 5 : MLflow** — toujours depuis `tp-mlops`, sinon il crée une base vide ailleurs
et `fraude-flaml` est introuvable.

```powershell
mlflow server --host 127.0.0.1 --port 5000
```

**Terminal 6 : modèle FLAML** (une seule ligne ; attendre que MLflow tourne)

```powershell
$env:MLFLOW_TRACKING_URI = "http://127.0.0.1:5000"; mlflow models serve -m 'models:/fraude-flaml@production' -p 8101 --env-manager local
```

Commandes utiles (terminal 2) :

```powershell
python flow_mlops.py                                              # lancer le workflow a la main
prefect deployment inspect 'reentrainement-fraude/hebdomadaire'   # retrouver l'id du deploiement
prefect deployment run 'reentrainement-fraude/hebdomadaire'       # lancer le deploiement sans l'interface
git branch --show-current                                         # doit afficher tp7
```

À ne refaire que si tout a été supprimé (déjà fait une fois) :

```powershell
prefect work-pool create --type process pool-tp
prefect --no-prompt deploy flow_mlops.py:reentrainement `
  --name hebdomadaire --pool pool-tp --cron '0 6 * * 1'
```

Si le déploiement est recréé, son identifiant change : il faut mettre le nouvel id dans l'URL du
nœud `Prefect : créer une exécution` de Node-RED.

Adresses : Prefect http://127.0.0.1:4200 · Node-RED http://127.0.0.1:1880 ·
MLflow http://127.0.0.1:5000 · modèle http://127.0.0.1:8101/ping

Identifiant du déploiement `hebdomadaire` : `41a2976e-1b78-443a-ab86-fa9144cad4d1`

Si les flux Node-RED ont disparu : menu ☰ → Import → choisir `nodered/flows.json` → Deploy.

Vérifications rapides :

```powershell
(Get-Command prefect).Source        # doit etre ...\tp-mlops\.venv\Scripts\prefect.exe
Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -in 4200,1880,5000,8101 }
python -m pip check                 # ne doit rien signaler sur opentelemetry
```

Pièges déjà rencontrés :

| Symptôme | Cause | Solution |
|---|---|---|
| `No module named 'prefect'` dans `tp-mlops` | Prefect installé dans le `.venv` d'un autre projet | activer `tp-mlops\.venv`, puis `pip install prefect` |
| `mlflow server` : `cannot import name '_ExtendedAttributes'` | `opentelemetry-api` mis à jour par Prefect, différent de `opentelemetry-sdk` | `pip install "opentelemetry-api==1.44.0"` |
| `Registered Model with name=fraude-flaml not found` | `mlflow server` lancé hors de `tp-mlops` (base vide) | Ctrl+C, `cd ...\tp-mlops`, relancer `mlflow server` |
| `tracking URI ... sqlite:/...mlflow.db` | `$env:MLFLOW_TRACKING_URI` non défini dans ce terminal | utiliser la commande en une ligne avec `$env:` |
| Panne simulée sans aucune alerte | Ctrl+C fait dans un terminal où le service n'avait pas démarré (port déjà pris) | arrêter le terminal où l'on voit `Uvicorn running on http://127.0.0.1:8101` |
| Exécution Prefect bloquée en « Scheduled » | worker arrêté | relancer le terminal 3 |
| Debug Node-RED : 404 | mauvais id de déploiement dans l'URL | `prefect deployment inspect ...` |
| Debug Node-RED : `ECONNREFUSED 127.0.0.1:4200` | serveur Prefect arrêté | relancer le terminal 1 |
| `HEAD detached` dans `git status` | ancien `git checkout v1` du TP 4 | `git switch tp7` |

Arrêt en fin de séance : Ctrl+C dans les terminaux 6, 4, 3, 5 puis 1.

## Installation

```
prefect version
Version:              3.9.1
API version:          0.8.4
Python version:       3.11.9
...
node --version
v22.23.2
```

```
npm install -g node-red
changed 285 packages in 39s
```

Prefect 3.9.1 (le TP indique 3.9.0 ou plus récent), installé dans `tp-mlops\.venv`.
Remarque : une première installation de Prefect était partie par erreur dans l'environnement
virtuel d'un autre projet ; vérifier avec `(Get-Command prefect).Source` que c'est bien
`tp-mlops\.venv\Scripts\prefect.exe` qui répond.

## Étape 1 — Démarrer le serveur d'orchestration

Terminal 1 : `prefect server start`

RÉSULTAT OBTENU

```
Configure Prefect to communicate with the server with:
    prefect config set PREFECT_API_URL=http://127.0.0.1:4200/api
View the API reference documentation at http://127.0.0.1:4200/docs
Check out the dashboard at http://127.0.0.1:4200
```

Terminal 2 : `prefect config set PREFECT_API_URL=http://127.0.0.1:4200/api`

RÉSULTAT OBTENU

```
Set 'PREFECT_API_URL' to 'http://127.0.0.1:4200/api'.
Updated profile 'local'.
```

Le profil actif est `local` (et non `ephemeral` comme dans le TP) : sans incidence. Sans ce
réglage, chaque script démarrerait son propre serveur temporaire et rien n'apparaîtrait dans
l'interface.

## Étape 2 — Écrire le workflow

Vérification des paramètres : `params.yaml` contenait `n_estimators: 600` et `max_depth: 20`
(réglages du dernier `dvc exp run` du TP 4). Valeurs de référence remises :

```powershell
(Get-Content params.yaml) -replace 'n_estimators: 600', 'n_estimators: 300' -replace 'max_depth: 20', 'max_depth: 12' |
    Set-Content -Encoding ascii params.yaml
```

```
params.yaml:5:  n_estimators: 300
params.yaml:6:  max_depth: 12
```

Workflow `flow_mlops.py` : 4 tâches (`rejouer_pipeline` avec 2 réessais, `lire_metriques`,
`valider`, `notifier`) dans le flow `reentrainement-fraude`. `python flow_mlops.py` :

RÉSULTAT OBTENU

```
Flow run 'exuberant-chamois' - Beginning flow run 'exuberant-chamois' for flow 'reentrainement-fraude'
Flow run 'exuberant-chamois' - View at http://127.0.0.1:4200/runs/flow-run/e2e6f6cc-...
Task run 'rejouer_pipeline-b0d' - 'data\transactions.csv.dvc' didn't change, skipping
  Stage 'preparer' didn't change, skipping
  Stage 'entrainer' is cached - skipping run, checking out outputs
  Stage 'evaluer' is cached - skipping run, checking out outputs
Task run 'rejouer_pipeline-b0d' - Finished in state Completed()
Task run 'lire_metriques-534' - Finished in state Completed()
Task run 'valider-77f' - F1 0.9223 >= 0.82 : modele accepte
Task run 'notifier-bee' - NOTIFICATION equipe : nouveau modele F1=0.9223
Flow run 'exuberant-chamois' - Finished in state Completed()
```

DVC a retrouvé dans son cache le modèle 300 arbres / profondeur 12 (« is cached ») sans le
réentraîner. F1 = 0.9223 au lieu de 0.8636 dans le TP : notre `transactions.csv` diffère de
celui du TP (comme au TP 6). Le workflow n'a rien réécrit : il appelle le pipeline DVC existant.

## Étape 3 — Vérifier l'arrêt automatique sur la règle de qualité

Premier essai avec la valeur du TP (`max_depth: 2`) : sur nos données, le modèle reste bon,
F1 = 0.8335 ≥ 0.82, donc il est accepté et le workflow passe au vert (exécution
`wondrous-dalmatian`). La dégradation n'était pas suffisante pour déclencher la règle.

Deuxième essai avec `max_depth: 1` (même logique : modèle trop simple ; seuil inchangé à 0.82) :

```powershell
(Get-Content params.yaml) -replace 'max_depth: 12', 'max_depth: 1' |
    Set-Content -Encoding ascii params.yaml
python flow_mlops.py
(Get-Content params.yaml) -replace 'max_depth: 1', 'max_depth: 12' |
    Set-Content -Encoding ascii params.yaml
```

RÉSULTAT OBTENU

```
Flow run 'opal-tench' - Beginning flow run 'opal-tench' for flow 'reentrainement-fraude'
Task run 'rejouer_pipeline-ce5' - Running stage 'entrainer' ... Running stage 'evaluer'
  evaluation {'f1': 0.798, 'precision': 0.7869, 'recall': 0.8095}
Task run 'rejouer_pipeline-ce5' - Finished in state Completed()
Task run 'lire_metriques-c94' - Finished in state Completed()
Task run 'valider-e4b' - Finished in state Failed('Task run encountered an exception
  ValueError: F1 0.798 < seuil 0.82 : modele refuse')
Flow run 'opal-tench' - Finished in state Failed('Flow run encountered an exception:
  ValueError: F1 0.798 < seuil 0.82 : modele refuse')
```

La tâche `valider` échoue, le workflow s'arrête : `notifier` ne s'exécute pas, aucun modèle
n'est promu. Dans l'interface, l'exécution `opal-tench` est en rouge et la tâche fautive est
identifiée.

Relance avec `max_depth: 12` remis :

```
Flow run 'nostalgic-goshawk' - Beginning flow run ...
  Stage 'entrainer' is cached - skipping run, checking out outputs
  Stage 'evaluer' is cached - skipping run, checking out outputs
Task run 'valider-453' - F1 0.9223 >= 0.82 : modele accepte
Task run 'notifier-da2' - NOTIFICATION equipe : nouveau modele F1=0.9223
Flow run 'nostalgic-goshawk' - Finished in state Completed()
```

DVC retrouve dans son cache le modèle de profondeur 12 sans le réentraîner ; le workflow repasse
au vert.

Récapitulatif sur nos données :

| max_depth | F1 | Décision |
|---|---|---|
| 12 | 0.9223 | accepté |
| 2 | 0.8335 | accepté (pas assez dégradé) |
| 1 | 0.798 | refusé |

## Étape 4 — Planifier le déclenchement automatique

Terminal 2 :

```powershell
prefect work-pool create --type process pool-tp
prefect --no-prompt deploy flow_mlops.py:reentrainement `
  --name hebdomadaire --pool pool-tp --cron '0 6 * * 1'
```

RÉSULTAT OBTENU

```
Created work pool 'pool-tp'!
└── UUID: cd95bc14-bd95-4a67-8cbd-48fe191088f6
└── Type: process
Unable to read the specified config file. Reason: [Errno 2] No such file or directory: 'prefect.yaml'. Skipping.
Your Prefect workers will attempt to load your flow from: C:\Users\DELL\Downloads\tp_mlops\tp-mlops\flow_mlops.py.
Deployment 'reentrainement-fraude/hebdomadaire' successfully created with id '41a2976e-1b78-443a-ab86-fa9144cad4d1'.
```

Identifiant du déploiement (utilisé à l'étape 7) : **`41a2976e-1b78-443a-ab86-fa9144cad4d1`**.
Le message sur `prefect.yaml` est normal (`--no-prompt`) : le worker charge le flux depuis le
dossier local. Planification `0 6 * * 1` : chaque lundi à 6 h.

Terminal 3 : `prefect worker start --pool pool-tp`

```
Discovered type 'process' for work pool 'pool-tp'.
Worker 'ProcessWorker 3383ea44-8158-4b53-a6c7-3fea93a8efbe' started!
```

Le worker est le processus qui exécute les workflows planifiés ; sans lui, une exécution
planifiée reste « Scheduled ».

## Étape 5 — Déclencher une exécution depuis l'interface

Sans commande : Deployments → hebdomadaire → Run → Quick run. L'exécution apparaît
immédiatement, passe par Running puis Completed.

RÉSULTAT OBTENU (terminal 3, worker)

```
Worker 'ProcessWorker 3383ea44-...' submitting flow run '9b983b8c-48f6-45f8-a7bd-87f04cf57bc3'
Flow run 'gainful-tench' submitted to infrastructure
Flow run 'gainful-tench' - Executing deployment step: set_working_directory
Flow run 'gainful-tench' - Beginning flow run 'gainful-tench' for flow 'reentrainement-fraude'
Task run 'rejouer_pipeline-b6c' - Data and pipelines are up to date.
Task run 'valider-abb' - F1 0.9223 >= 0.82 : modele accepte
Task run 'notifier-25d' - NOTIFICATION equipe : nouveau modele F1=0.9223
Flow run 'gainful-tench' - Finished in state Completed()
```

Le clic dans l'interface crée l'exécution ; c'est le worker (terminal 3) qui l'exécute, dans le
dossier `tp-mlops` (étape `set_working_directory`). DVC indique « Data and pipelines are up to
date » : rien n'a changé depuis la dernière exécution, aucun réentraînement.

## Étape 6 — Installer et démarrer Node-RED

Terminal 4 : `node-red` → `Server now running at http://127.0.0.1:1880/`. Interface ouverte,
visite guidée fermée, onglet Debug ouvert, onglet `Flow 1` renommé `Réentraîner d'un clic`.

## Étape 7 — Flux 1 : relancer le réentraînement d'un clic

Identifiant du déploiement (étape 4) : `41a2976e-1b78-443a-ab86-fa9144cad4d1`.

Flux 1 : inject `Lancer le réentraînement` (payload JSON `{}`) → http request
`Prefect : créer une exécution` (POST
`http://127.0.0.1:4200/api/deployments/41a2976e-1b78-443a-ab86-fa9144cad4d1/create_flow_run`,
parsed JSON) → change `Résumé` (J: `'Exécution ' & payload.name & ' créée, état : ' &
payload.state.name`) → debug `Réponse de Prefect` (affichage aussi sous le nœud).

RÉSULTAT OBTENU

Barre Debug : `"Exécution paper-muskox créée, état : Scheduled"`

Journal de l'exécution (worker) :

```
11:29:30 Worker 'ProcessWorker 3383ea44-...' submitting flow run '88aeca46-...'
11:29:31 Flow run 'paper-muskox' submitted to infrastructure
11:29:35 Executing deployment step: set_working_directory
11:29:44 Beginning flow run 'paper-muskox' for flow 'reentrainement-fraude'
11:29:49 'data\transactions.csv.dvc' didn't change, skipping
11:29:49 F1 0.9223 >= 0.82 : modele accepte
11:29:50 NOTIFICATION equipe : nouveau modele F1=0.9223
11:29:50 Finished in state Completed()
```

Un premier clic à 10:56 avait déjà produit l'exécution `normal-hare` (Completed). Le clic crée
l'exécution dans Prefect (état Scheduled) ; c'est le worker (terminal 3) qui l'exécute.
Le profil métier n'a eu besoin ni du terminal ni de l'interface Prefect.

## Étape 8 — Flux 2 : surveiller le modèle en service

Problème rencontré au démarrage du serveur MLflow :

```
ImportError: cannot import name '_ExtendedAttributes' from 'opentelemetry.util.types'
```

Cause : l'installation de Prefect a mis à jour `opentelemetry-api` en 1.45.2 alors que
`opentelemetry-sdk` (utilisé par MLflow) était resté en 1.44.0 ; les deux doivent avoir la même
version (`pip check`). Correction : `pip install "opentelemetry-api==1.44.0"` (Prefect accepte
toute version ≥ 1.27).

Services démarrés : serveur MLflow (port 5000) puis point de terminaison FLAML (terminal 5) :

```powershell
$env:MLFLOW_TRACKING_URI = "http://127.0.0.1:5000"
mlflow models serve -m 'models:/fraude-flaml@production' -p 8101 --env-manager local
```

Flux 2 dans l'onglet `Surveiller le modèle` : inject `Toutes les 10 s` → http request
`Modèle : /invocations` → switch `Fraude prédite ?` (règle 1 `== 1`, règle 2 `== 0`, de type
number) → `Message d'alerte` + debug `Alerte fraude` / debug `Transaction normale` ; catch
`Erreur d'appel` (seulement le nœud http request) → change `Horodater l'incident` → debug
`Alerte service` + write file `reports/alertes.log` (append, add newline, create directory).

RÉSULTAT OBTENU — service en marche (barre Debug, toutes les 10 s)

```
11/3/2026, 10:57:35 AM  node: Alerte fraude   msg.payload : string[39]
"Transaction suspecte : 8500 MAD la nuit"
11/3/2026, 10:57:45 AM  node: Alerte fraude   "Transaction suspecte : 8500 MAD la nuit"
11/3/2026, 10:57:55 AM  node: Alerte fraude   "Transaction suspecte : 8500 MAD la nuit"
```

Panne simulée : Ctrl+C dans le terminal 5 (le service lancé à 10:55, processus 17740).

```
INFO:     Shutting down
INFO:     Finished server process [17740]
Aborted!
```

Remarque : un premier essai n'avait rien produit, car le Ctrl+C avait été fait dans un second
terminal où `mlflow models serve` n'avait jamais pu démarrer (port 8101 déjà occupé par le
premier service). Il faut arrêter le processus qui écoute réellement sur le port.

RÉSULTAT OBTENU — `reports/alertes.log` (une ligne toutes les 10 s, aussi dans la barre Debug)

```
2026-11-03T11:09:56.280Z ALERTE service du modele indisponible : RequestError: connect ECONNREFUSED 127.0.0.1:8101
2026-11-03T11:10:06.291Z ALERTE service du modele indisponible : RequestError: connect ECONNREFUSED 127.0.0.1:8101
```

Pendant la panne, dans Node-RED : statut rouge `ECONNREFUSED` sous `Modèle : /invocations`,
statut `RequestError: connect ECONNREFUSED...` sous `Alerte service`, et rien dans
`Transaction normale`.

Relance du service : le serveur MLflow avait été relancé depuis le dossier parent
`tp_mlops` ; il avait créé une base vide (`tp_mlops\mlflow.db`) et le service échouait avec
`RESOURCE_DOES_NOT_EXIST: Registered Model with name=fraude-flaml not found`. Correction :
relancer `mlflow server` depuis `tp-mlops` (où se trouve la vraie base), puis
`mlflow models serve`. Le service répond de nouveau `{"predictions": [1]}` ; la dernière alerte
du journal est à 11:26:51, plus aucune ensuite : les alertes de panne ont cessé et
« Transaction suspecte : 8500 MAD la nuit » est revenu dans la barre Debug.
Au total, 102 lignes d'incident ont été écrites dans `reports/alertes.log` pendant la panne.

La panne est détectée par le nœud catch (erreur du nœud http request), horodatée et écrite dans
le journal. Grâce à la règle 2 `== 0` (et non « otherwise »), le message d'erreur que le nœud
http request transmet aussi n'est pas classé en « Transaction normale ».

## Étape 9 — Versionner le flux low-code et conclure

Export : menu ☰ → Export → all flows → Download → `tp-mlops/nodered/flows.json` (16 objets :
2 onglets et 14 nœuds).

Dans le fichier, chaque nœud est un objet JSON (type, nom, réglages, liens `wires`). On y
retrouve directement :

```
"url": "http://127.0.0.1:4200/api/deployments/41a2976e-1b78-443a-ab86-fa9144cad4d1/create_flow_run"
"url": "http://127.0.0.1:8101/invocations"
switch "Fraude prédite ?" : [{"t":"eq","v":"1","vt":"num"}, {"t":"eq","v":"0","vt":"num"}]
```

L'adresse de Prefect et l'identifiant du déploiement sont écrits en dur dans le flux.

```powershell
git add flow_mlops.py nodered/flows.json
git commit -m 'auto: workflow Prefect et flux Node-RED'
```

RÉSULTAT OBTENU

```
58520a3 auto: workflow Prefect et flux Node-RED
 flow_mlops.py      |  30 +++++
 nodered/flows.json | 332 +++++++++++++++++++++++++++++++++++++++++++++++++++++
 2 files changed, 362 insertions(+)
```

Synthèse comparative : voir `reports/tp7_synthese.md`.

## Questions du compte rendu

**1. Quelle différence de rôle entre un orchestrateur (Prefect), un outil d'automatisation
low-code (Node-RED) et une chaîne d'intégration continue ?**

- **Prefect (orchestrateur)** exécute des traitements de données récurrents écrits en Python,
  découpés en tâches observables : il gère l'ordre des tâches, les réessais, la planification
  (cron), l'historique des exécutions et leurs journaux. Ici : rejouer le pipeline DVC, lire
  les métriques, valider (F1 ≥ 0.82), notifier.
- **Node-RED (low-code)** relie des événements à des actions, à la souris : un bouton, une
  minuterie, une erreur. Il ne fait pas le calcul lui-même : il déclenche (appel API de
  Prefect) ou surveille (appel du modèle en service toutes les 10 s).
- **La CI** (GitHub Actions, GitLab CI) se déclenche sur une modification du **code** (push,
  pull request) : elle lance tests et contrôles pour empêcher qu'un code cassé soit fusionné
  ou déployé.

En résumé : la CI valide le code, Prefect exécute les traitements, Node-RED branche les
traitements sur des événements. Ils sont complémentaires.

**2. Le workflow échoue à 6 h du matin un lundi. Comment l'équipe l'apprend-elle, et que
doit-elle trouver ? Comment Node-RED pourrait-il aider ?**

Telle quelle, l'équipe ne l'apprend que si quelqu'un ouvre l'interface Prefect : l'exécution y
est en rouge (`Failed`). La tâche `notifier` ne s'exécute qu'en cas de succès, donc un échec
ne prévient personne. Il faut ajouter une notification d'échec (automatisation Prefect sur
l'état `Failed`, ou hook `on_failure` qui envoie un e-mail ou un message Slack/Teams).

L'équipe doit trouver dans Prefect : quelle exécution, quelle tâche a échoué (ex. `valider`),
le message d'erreur (`F1 0.798 < seuil 0.82 : modele refuse`), les journaux de la tâche, le
nombre de réessais, et si l'échec vient du code, des données ou de l'infrastructure (worker
arrêté, DVC). Elle doit aussi vérifier qu'aucun modèle n'a été promu.

Node-RED peut aider : un flux qui interroge régulièrement l'API de Prefect
(`/api/flow_runs/filter` sur l'état `Failed`), ou qui reçoit un webhook de Prefect, puis envoie
une alerte (e-mail, chat), écrit un journal horodaté comme `reports/alertes.log`, et propose
éventuellement un bouton pour relancer après correction.

**3. Pourquoi avoir mis deux réessais sur la tâche de pipeline, mais aucun sur la tâche de
validation ?**

Les échecs de `rejouer_pipeline` peuvent être **transitoires** : fichier verrouillé, disque ou
réseau momentanément indisponible, processus DVC concurrent. Réessayer 10 s plus tard a une
chance de réussir.

L'échec de `valider` est **déterministe** : c'est une décision métier sur un modèle déjà
calculé. Avec les mêmes métriques, le F1 resterait 0.798 < 0.82 à chaque essai. Réessayer ne
servirait à rien, retarderait l'alerte, et pourrait laisser croire qu'un modèle refusé
pourrait passer « à force d'essayer ». Un refus de qualité doit arrêter le flux immédiatement.

**4. Le bouton du flux 1 permet à n'importe qui de relancer le réentraînement. Quels risques
voyez-vous, et quelles protections ajouteriez-vous ?**

Risques :
- l'éditeur Node-RED et l'API de Prefect sont ouverts sans authentification : n'importe qui
  peut cliquer, modifier le flux ou appeler l'URL du déploiement ;
- clics répétés : exécutions en rafale, consommation de ressources, file du worker saturée ;
- réentraînement au mauvais moment (données en cours de mise à jour) ou avec des paramètres
  modifiés ;
- aucune traçabilité de qui a déclenché quoi ;
- l'identifiant du déploiement est en clair dans `flows.json`.

Protections :
- authentification de l'éditeur Node-RED (`adminAuth`) et d'un tableau de bord séparé pour
  les utilisateurs métier, avec rôles ;
- authentification de l'API Prefect (clé d'API, réseau privé) ;
- anti-rebond : refuser une nouvelle exécution si une autre est déjà en cours (limite de
  concurrence du work pool ou du déploiement) ;
- journaliser l'auteur et l'heure de chaque déclenchement ;
- garder la règle de qualité et une validation humaine avant toute promotion en production :
  le bouton relance l'entraînement, il ne déploie pas.

**5. Expliquez l'incident de la règle « otherwise » (étape 8). Quelle leçon en tirer pour toute
surveillance automatique ?**

Quand le service tombe, le nœud http request ne fait pas que lever une erreur : il transmet
aussi un message dont `msg.payload` contient le texte de l'erreur. Ce message arrive au switch :
`predictions[0]` n'existe pas, il ne vaut ni 1 ni 0. Avec une règle « otherwise », il partait
dans la deuxième sortie et s'affichait comme « Transaction normale » : la panne était classée
comme un cas normal. Avec la règle `== 0`, ce message ne correspond à aucune règle et est
ignoré, et la panne n'est signalée que par le catch. Dans notre test, pendant la panne,
`Transaction normale` est resté vide.

Leçon : une surveillance doit traiter explicitement chaque cas attendu et ne jamais ranger
« tout le reste » dans le cas normal ; un résultat inattendu doit être traité comme une
anomalie. Et il faut **tester le cas de panne** (arrêter réellement le service) : une
surveillance qui n'a jamais vu de panne n'est pas validée. Une surveillance qui classe une
panne en cas normal est pire que pas de surveillance, car elle rassure à tort.

**6. Quels avantages et quels risques voyez-vous à configurer un flux dans une interface
graphique plutôt que dans un fichier versionné ? L'export JSON règle-t-il tous les
problèmes ?**

Avantages : rapide à construire, visuel (on voit le chemin des messages et l'état de chaque
nœud, comme `ECONNREFUSED`), accessible à des profils non développeurs, modifiable et testable
immédiatement (Deploy, bouton inject).

Risques : la modification est faite directement « en production », sans revue ni historique ;
les réglages sont cachés dans les fenêtres des nœuds (URL, identifiant de déploiement, seuils) ;
on ne sait pas qui a changé quoi ; le flux n'existe que dans Node-RED tant qu'il n'est pas
exporté.

L'export JSON ne règle pas tout :
- il faut penser à réexporter et à commiter après chaque changement : le dépôt peut décrire un
  flux qui n'est plus celui qui tourne ;
- les `git diff` sont difficiles à relire (positions `x`/`y`, identifiants générés, ordre des
  nœuds) ;
- les valeurs propres à l'environnement sont écrites en dur (`127.0.0.1`, identifiant
  `41a2976e-...`, chemin `C:\Users\DELL\...\alertes.log`) : le flux ne marche pas tel quel sur
  un autre poste ;
- il faudrait aussi versionner les modules de palette installés, et ne pas y laisser de secrets.

**7. Quel événement, autre qu'une date ou un clic, pourrait déclencher le réentraînement ?
Comment le détecteriez-vous ?**

- **Arrivée de nouvelles données** : nouvelle version de `data/transactions.csv` (le hash du
  fichier `.dvc` change après `dvc add` / `dvc push`), nouveau fichier dans un dossier ou un
  bucket. Détection : un nœud Node-RED (watch) sur le dossier, un webhook du dépôt Git, ou un
  capteur Prefect qui compare le hash DVC.
- **Dérive des données (data drift)** : la distribution des entrées en production (montant,
  ancienneté, freq_24h, nuit) s'éloigne de celle d'entraînement. Détection : calcul régulier
  d'indicateurs (PSI, test de Kolmogorov-Smirnov, Evidently) sur les requêtes reçues, alerte
  au-delà d'un seuil.
- **Baisse de performance en production** : le F1 calculé sur les transactions dont la vraie
  étiquette est connue après coup (fraude confirmée ou non) passe sous 0.82, ou la proportion
  d'alertes fraude change brutalement (sur notre service, le taux de prédictions « 1 » est
  observable par Node-RED).
- **Modification du code ou des paramètres** (`src/entrainer.py`, `params.yaml`) : détectée par
  la chaîne CI sur le push, qui lance le pipeline.

Dans tous les cas, la détection appelle l'API de Prefect (comme le flux 1) pour créer une
exécution du déploiement `hebdomadaire`, et la règle de qualité décide si le nouveau modèle est
accepté.
