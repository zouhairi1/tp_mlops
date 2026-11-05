# TP 6 — Créer et déployer un modèle via une plateforme AutoML — Compte rendu

Environnement : Windows 11, Java 17.0.20, H2O-3 3.46.0.12, MLflow 3.16.1, Python 3.11.9.

## Aide-mémoire : démarrer les serveurs du TP

Ouvrir **un terminal PowerShell par serveur**. Dans **chaque** nouveau terminal, commencer par :

```powershell
cd C:\Users\DELL\Downloads\tp_mlops\tp-mlops
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.venv\Scripts\Activate.ps1
```

Puis, dans cet ordre :

| Terminal | Rôle | Port | Commande |
|---|---|---|---|
| 1 | Plateforme H2O | 54321 | voir ci-dessous |
| 2 | Serveur MLflow | 5000 | `mlflow server --host 127.0.0.1 --port 5000` |
| 3 | Point de terminaison H2O | 8100 | voir ci-dessous |
| 4 | Point de terminaison FLAML | 8101 | voir ci-dessous |
| 5 | Client / scripts | — | `python src/client.py 8100` puis `8101` |

**Terminal 1 : H2O** (les deux lignes ; `$JAR` doit être redéfini dans chaque nouveau terminal)

```powershell
$JAR = (python -c "import h2o, os; print(os.path.dirname(h2o.__file__))") + "\backend\bin\h2o.jar"
java -Xmx2g -jar $JAR -ip 127.0.0.1 -port 54321 -name tp6
```

Ne pas ajouter `-Djava.net.preferIPv4Stack=true` (rend chaque appel via `localhost` 2 s plus
lent), et ne pas oublier `-ip 127.0.0.1` (sinon cluster fantôme de 2 nœuds et blocage).

**Terminal 2 : MLflow** (à lancer depuis `tp-mlops`, là où se trouvent `mlflow.db` et `mlartifacts`)

```powershell
mlflow server --host 127.0.0.1 --port 5000
```

**Terminal 3 : point de terminaison H2O** (une seule ligne ; attendre que les terminaux 1 et 2 tournent)

```powershell
$env:MLFLOW_TRACKING_URI = "http://127.0.0.1:5000"; mlflow models serve -m 'models:/fraude-h2o@production' -p 8100 --env-manager local
```

**Terminal 4 : point de terminaison FLAML** (une seule ligne)

```powershell
$env:MLFLOW_TRACKING_URI = "http://127.0.0.1:5000"; mlflow models serve -m 'models:/fraude-flaml@production' -p 8101 --env-manager local
```

**Terminal 5 : client**

```powershell
python src/client.py 8100     # H2O
python src/client.py 8101     # FLAML
```

Adresses utiles : H2O Flow http://127.0.0.1:54321 · MLflow http://127.0.0.1:5000 ·
santé des services http://127.0.0.1:8100/ping et http://127.0.0.1:8101/ping

Vérifications rapides :

```powershell
(Invoke-RestMethod http://127.0.0.1:54321/3/Cloud).cloud_size     # doit afficher 1
Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -in 54321,5000,8100,8101 }
```

Pièges déjà rencontrés :

| Symptôme | Cause | Solution |
|---|---|---|
| `h2o_automl.py` bloqué, `cloud_size` = 2 | H2O lancé sans `-ip 127.0.0.1` | relancer H2O avec `-ip 127.0.0.1` |
| `client.py 8100` : `Read timed out` | H2O lancé avec l'option IPv4, ou ancien service resté sur le port 8100 | relancer H2O sans l'option, fermer les anciens `mlflow models serve` |
| `Unable to access jarfile 127.0.0.1` | `$JAR` vide dans ce terminal | exécuter d'abord la ligne `$JAR = ...` |
| `tracking URI ... sqlite:/...mlflow.db` | `$env:MLFLOW_TRACKING_URI` non défini dans ce terminal | utiliser la commande en une ligne avec `$env:` |
| `Invalid value for env_manager: local\` | caractère `\` en trop | finir la commande par `local` |
| `client.py 8100` : 400 `Object ... not found` | H2O redémarré, modèle perdu | relancer le terminal 3 |
| `No module named 'mlflow'` | environnement `.venv` non activé | `.venv\Scripts\Activate.ps1` |

Arrêt en fin de séance : Ctrl+C dans les terminaux 4, 3, 1 puis 2. Les modèles restent dans le
registre MLflow.

## Étape 1 — Démarrer la plateforme H2O

Commande utilisée (terminal 1) :

```powershell
$JAR = (python -c "import h2o, os; print(os.path.dirname(h2o.__file__))") + "\backend\bin\h2o.jar"
java "-Djava.net.preferIPv4Stack=true" -Xmx2g -jar $JAR -ip 127.0.0.1 -port 54321 -name tp6
```

Problème rencontré : avec la commande du TP (`java -jar $JAR -port 54321`), H2O s'est
attaché à une carte réseau virtuelle Hyper-V (`vEthernet (switch_it)`, adresse 169.254.185.104)
et a formé un « cluster » de 2 nœuds (le même nœud vu en IPv4 et en IPv6). Le script restait
bloqué au chargement des données (`h2o.H2OFrame`), sans jamais lancer l'AutoML.

Correction : options `-ip 127.0.0.1` et `-Djava.net.preferIPv4Stack=true` ; `-Xmx2g` limite
la mémoire du serveur à 2 Go. Résultat : `H2O_cluster_total_nodes: 1`, script terminé en ~2 min.

Commande finale retenue (voir étape 5 : l'option IPv4 ralentissait les appels via `localhost`) :

```powershell
java -Xmx2g -jar $JAR -ip 127.0.0.1 -port 54321 -name tp6
```

## Étape 2 — Lancer l'AutoML et enregistrer le meilleur modèle

RÉSULTAT OBTENU

```
projet AutoML: AutoML_1_20261031_210653
                                               model_id      auc  logloss
StackedEnsemble_BestOfFamily_1_AutoML_1_20261031_210653 0.976038 0.196524
   StackedEnsemble_AllModels_1_AutoML_1_20261031_210653 0.975849 0.197359
                         GBM_1_AutoML_1_20261031_210653 0.975735 0.200406
            GBM_grid_1_AutoML_1_20261031_210653_model_1 0.973410 0.212023
                         GBM_5_AutoML_1_20261031_210653 0.971191 0.218763
                         GBM_2_AutoML_1_20261031_210653 0.970847 0.219625
            GBM_grid_1_AutoML_1_20261031_210653_model_2 0.970629 0.223359
                         GBM_3_AutoML_1_20261031_210653 0.970542 0.220892
modele retenu: StackedEnsemble_BestOfFamily_1_AutoML_1_20261031_210653 F1 test: 0.9237
Successfully registered model 'fraude-h2o'.
Created version '1' of model 'fraude-h2o'.
```

Écarts avec le TP :
- « AutoML: XGBoost is not available; skipping it » : XGBoost n'est pas disponible sous Windows
  dans H2O-3, AutoML l'a remplacé par d'autres GBM.
- Le modèle retenu est `StackedEnsemble_BestOfFamily_1` (et non `AllModels_1`) : les deux
  ensembles ne diffèrent que de 0.0002 d'AUC.
- Les scores diffèrent (AUC 0.976 contre 0.987, F1 0.9237 contre 0.8464) : notre
  `transactions.csv` contient ~55 % de fraudes (2072 / 3750 en apprentissage) contre ~12 %
  dans le TP (434 / 3750).

## Étape 3 — Explorer les résultats dans H2O Flow

1. `getLeaderboard "AutoML_1_20261031_210653@@fraude"` : 12 modèles (10 de base + 2 ensembles).

   | Rang | Modèle | AUC |
   |---|---|---|
   | 1 | StackedEnsemble_BestOfFamily_1 | 0.976038 |
   | 2 | StackedEnsemble_AllModels_1 | 0.975849 |
   | 3 | GBM_1 | 0.975735 |
   | 4 | GBM_grid_1_model_1 | 0.973410 |
   | 5 | GBM_5 | 0.971191 |
   | 6 | GBM_2 | 0.970847 |
   | 7 | GBM_grid_1_model_2 | 0.970629 |
   | 8 | GBM_3 | 0.970542 |
   | 9 | GBM_4 | 0.969038 |
   | 10 | GLM_1 | 0.964834 |
   | 11 | XRT_1 | 0.963192 |
   | 12 | DRF_1 | 0.962597 |

2. EVENT LOG : `5-fold cross-validation will be used.` et `Build control seed: 42`.
   GBM_1 a été entraîné en ~4 s (« No time limitation ») : le budget est en nombre de modèles.

3. Meilleur modèle simple : **GBM_1_AutoML_1_20261031_210653** (remplace XGBoost_2 du TP).
   Ligne du leaderboard : auc 0.9757, logloss 0.2004, aucpr 0.9808,
   mean_per_class_error 0.0846, rmse 0.2493, mse 0.0622.

RÉSULTAT OBTENU

```
Ordre des variables : montant, anciennete, freq_24h, nuit
Matrice TRAINING de GBM_1 : 1963 fraudes reconnues sur 2072, 124 fausses alertes
sur 1 678 : meilleure que la validation croisée (1892 fraudes reconnues,
138 fausses alertes), car le modèle a vu ces lignes.
Remarque : XGBoost n'est pas disponible sous Windows, GBM_1 remplace XGBoost_2.
```

4. TRAINING contre CROSS VALIDATION (GBM_1) :

   | Matrice | Fraudes reconnues | Fraudes manquées | Fausses alertes | Erreur globale | Rappel fraude |
   |---|---|---|---|---|---|
   | TRAINING | 1963 / 2072 | 109 | 124 / 1678 | 6,2 % | 0.95 |
   | CROSS VALIDATION | 1892 / 2072 | 180 | 138 / 1678 | 8,5 % | 0.91 |

   La matrice TRAINING est la plus optimiste : le modèle est évalué sur des lignes qu'il a vues
   pendant l'apprentissage. La validation croisée (5 plis) évalue chaque ligne avec un modèle qui
   ne l'a pas vue : c'est une estimation plus honnête de la performance en production.

5. Model > Run AutoML... : mêmes réglages que le script (training_frame `fraude_train`,
   response_column `fraude`, seed 42, max_models 10, exclude_algos DeepLearning,
   sort_metric AUC). Non lancé.

## Étape 4 — Promouvoir et déployer le point de terminaison

Promotion (terminal 2) : l'alias `production` désigne la dernière version de `fraude-h2o`.

RÉSULTAT OBTENU

```
version 1 promue
```

Point de terminaison (terminal 3) :

```powershell
$env:MLFLOW_TRACKING_URI = "http://127.0.0.1:5000"
mlflow models serve -m 'models:/fraude-h2o@production' -p 8100 --env-manager local
```

RÉSULTAT OBTENU

```
Checking whether there is an H2O instance running at http://localhost:54321. connected.
H2O_cluster_name:           tp6
H2O_cluster_total_nodes:    1
...
INFO:     Uvicorn running on http://127.0.0.1:8100 (Press CTRL+C to quit)
```

Constat : au chargement, MLflow ne lit pas un modèle autonome, il se connecte au serveur H2O du
terminal 1 et y recharge le modèle. Le point de terminaison dépend donc du serveur H2O.

Remarque : les lignes `GET / HTTP/1.1" 404 Not Found` viennent d'une ouverture de
`http://127.0.0.1:8100` dans le navigateur ; c'est normal, le service ne répond qu'aux requêtes
POST sur `/invocations` (et à `/ping` pour le contrôle de santé).

## Étape 5 — Consommer le point de terminaison et mesurer la latence

Premier essai : `python src/client.py 8100` a échoué avec
`ReadTimeout: HTTPConnectionPool(host='127.0.0.1', port=8100): Read timed out. (read timeout=10)`.
Au même moment, le serveur H2O était sain (1 nœud, modèles StackedEnsemble présents en mémoire)
et `GET /ping` sur le port 8100 répondait 200 en 23 ms : le service tournait, mais la première
prédiction a pris plus de 10 s.

Cause trouvée : le point de terminaison MLflow se connecte à H2O via `http://localhost:54321`.
Sous Windows, `localhost` est d'abord résolu en IPv6 (`::1`), alors qu'H2O, lancé avec
`-Djava.net.preferIPv4Stack=true`, n'écoutait qu'en IPv4. Chaque appel attendait le refus IPv6
avant de basculer sur `127.0.0.1` :

```
127.0.0.1 -> 5 ms par requete
localhost -> 2064 ms par requete
```

Une prédiction enchaîne plusieurs appels REST vers H2O (envoi des données, prédiction, lecture du
résultat), donc plus de 10 s au total. Correction : relancer H2O sans
`-Djava.net.preferIPv4Stack=true` (en gardant `-ip 127.0.0.1`), puis relancer
`mlflow models serve` pour recharger le modèle.

Après correction (H2O : `java -Xmx2g -jar $JAR -ip 127.0.0.1 -port 54321 -name tp6`,
`localhost` répond en 9 ms au lieu de 2045 ms) :

RÉSULTAT OBTENU

```
python src/client.py 8100
reponse : 200 {'predictions': [{'predict': 1, 'p0': 7.647479854666628e-05, 'p1': 0.9999235252014532}]}
mediane 465.9 ms
p95     498.8 ms
```

Transaction suspecte (8 500 MAD, client récent, nuit) classée fraude avec p1 = 0.99992.
Le modèle H2O renvoie la classe ET les deux probabilités. Latence du même ordre que le TP
(260 à 450 ms, p95 environ 470 ms).

## Étape 6 — La même chaîne avec FLAML

`python src/flaml_automl.py` (budget de 25 essais, graine 42, environ 10 s).

RÉSULTAT OBTENU

```
modele retenu : lgbm | F1 test = 0.9164
WARNING mlflow.sklearn: Saving scikit-learn models in the pickle or cloudpickle format requires
exercising caution ...
Successfully registered model 'fraude-flaml'.
Created version '1' of model 'fraude-flaml'.
```

Même modèle retenu que le TP (LightGBM). F1 différent du TP (0.8359) car notre jeu de données
diffère. L'avertissement cloudpickle est attendu : un fichier pickle peut exécuter du code à son
chargement, on ne l'accepte que de source sûre.

Promotion (terminal 2), service (terminal 4) puis client :

```powershell
mlflow models serve -m 'models:/fraude-flaml@production' -p 8101 --env-manager local
python src/client.py 8101
```

RÉSULTAT OBTENU

```
version 1 promue
reponse : 200 {'predictions': [1]}
mediane 11.7 ms
p95     31.4 ms
```

Deuxième mesure (après redémarrage des services) :

```
reponse : 200 {'predictions': [1]}
mediane 7.5 ms
p95     31.2 ms
```

Même décision que le modèle H2O (fraude). Médiane de 7.5 à 11.7 ms, conforme au TP (6 à 8 ms) ;
p95 plus élevé (31 ms contre 8 à 10 ms) à cause de la charge du poste (H2O, serveur MLflow et
deux points de terminaison en même temps). FLAML ne renvoie que la classe, sans les probabilités.

Comparaison : 465.9 / 7.5 ≈ 62 : le modèle H2O est environ 60 fois plus lent pour la même
décision (le TP annonce environ 50). Chaque prédiction H2O passe par le serveur Java (envoi des
données en REST, prédiction, relecture du résultat) ; FLAML prédit en mémoire, dans le même
processus Python.

## Étape 7 — Panne contrôlée

1. H2O arrêté (Ctrl+C) puis relancé, point de terminaison 8100 non relancé :

RÉSULTAT OBTENU

```
python src/client.py 8100
reponse : 400 {'error_code': 'BAD_REQUEST', 'message': 'Encountered an unexpected error while
evaluating the model. ...',
h2o.exceptions.H2OResponseError: Server error water.exceptions.H2OKeyNotFoundArgumentException:
  Error: Object 'StackedEnsemble_BestOfFamily_1_AutoML_1_20261031_210653' not found
  in function: predict for argument: model
  Request: POST /4/Predictions/models/StackedEnsemble_BestOfFamily_1_AutoML_1_20261031_210653/...
```

   Le point de terminaison répond (le processus uvicorn tourne toujours, `/ping` reste vert),
   mais par une erreur 400 : le modèle vivait dans la mémoire du serveur H2O et a disparu au
   redémarrage. (La « médiane » de 254 ms affichée ensuite mesure des réponses en erreur : elle
   n'est pas une latence valable.)

2. Point de terminaison relancé (`mlflow models serve`) : le modèle est rechargé depuis MLflow dans
   le nouveau serveur H2O.

```
python src/client.py 8100
reponse : 200 {'predictions': [{'predict': 1, 'p0': 7.647479854666628e-05, 'p1': 0.9999235252014532}]}
mediane 271.9 ms
p95     477.5 ms
```

3. H2O arrêté, appel du service FLAML :

```
python src/client.py 8101
reponse : 200 {'predictions': [1]}
mediane 8.6 ms
p95     26.3 ms
```

   Le service FLAML n'est pas concerné : son modèle est un fichier chargé dans le processus
   Python, sans dépendance au serveur H2O.

Conclusion : le service H2O a une dépendance cachée (un serveur Java à état) ; un simple
contrôle de santé `/ping` ne la voit pas, il faut tester une vraie prédiction.

## Étape 8 — Comparer et conclure

Tailles mesurées :

```
modele H2O   (mlartifacts/4/models/m-35ffdaee.../model.h2o)   3.8 Mo
modele FLAML (models/model_flaml.pkl)                          44 Ko
foret manuelle (models/model.pkl, pipeline DVC du TP 4)        33.6 Mo
```

| Critère | Manuel (TP 3/4) | H2O AutoML | FLAML |
|---|---|---|---|
| F1 sur le jeu test | 0.9198 | 0.9237 | 0.9164 |
| Modèle retenu | forêt 600 (prof. 20) | Stacked Ensemble (BestOfFamily) | LightGBM |
| Latence médiane | non mesurée | 272 à 466 ms | 7.5 à 11.7 ms |
| Latence p95 | non mesurée | 478 à 499 ms | 26 à 31 ms |
| Taille du modèle | 33.6 Mo | 3.8 Mo | 44 Ko |
| Dépendances en prod | Python | Python + Java + serveur H2O | Python |
| Sortie | classe | classe + p0 + p1 | classe |
| Survie à un redémarrage d'H2O | oui | non (modèle perdu) | oui |
| Explicabilité | bonne (importances) | faible (méta-modèle sur plusieurs modèles) | bonne (un seul LightGBM) |

Le tableau est aussi dans `reports/tp6_comparaison.md` (en ASCII, comme demandé par le TP).

Écarts avec le TP : notre forêt manuelle est celle du pipeline DVC (600 arbres, profondeur 20,
F1 0.9198, 33.6 Mo) et non la forêt 300 du TP (F1 0.8669, 7.8 Mo) ; le modèle H2O fait 3.8 Mo
(4.7 Mo dans le TP) car il s'agit de l'ensemble BestOfFamily, plus petit qu'AllModels.

## Questions du compte rendu

**1. Le modèle retenu par H2O est un Stacked Ensemble. Qu'est-ce que c'est, et qu'est-ce que
cela change pour expliquer une décision à un client dont la carte a été bloquée ?**

Un Stacked Ensemble combine les prédictions de plusieurs modèles de base à l'aide d'un
méta-modèle (ici un GLM, le « metalearner ») qui apprend comment pondérer chacun d'eux. Notre
modèle retenu, `StackedEnsemble_BestOfFamily_1`, prend le meilleur modèle de chaque famille
(GBM, GLM, DRF, XRT) ; `AllModels` prend les 10. Il gagne très peu : AUC 0.9760 contre 0.9757
pour GBM_1 seul, soit 0.0003. En contrepartie, expliquer une décision devient difficile : il
n'y a pas une importance des variables unique, il faut remonter dans chaque modèle de base puis
dans les poids du méta-modèle. Face à un client dont la carte a été bloquée (et à un régulateur),
on ne peut pas dire simplement « le montant de 8 500 MAD, la faible ancienneté et l'heure de
nuit ont déclenché l'alerte ». Avec GBM_1 ou le LightGBM de FLAML, on dispose d'un seul modèle
dont les importances (montant, anciennete, freq_24h, nuit) et des explications locales
(valeurs SHAP) sont directement exploitables.

**2. Pourquoi avoir fixé `max_models`, `seed` et exclu Deep Learning ? Qu'aurait-on perdu avec
`max_runtime_secs=60` ?**

Pour rendre la recherche reproductible : relancée, elle doit produire les mêmes modèles et les
mêmes scores.
- `max_models=10` fixe le budget en nombre de modèles : le résultat ne dépend pas de la vitesse
  du poste.
- `seed=42` fixe le hasard (plis de validation croisée, échantillonnage, hyperparamètres
  tirés) ; l'EVENT LOG le confirme : « Build control seed: 42 ».
- Deep Learning est exclu car il n'est pas reproductible par défaut (calcul multi-thread
  asynchrone) : deux exécutions, deux scores.

Avec `max_runtime_secs=60`, le budget est un temps : le nombre de modèles entraînés dépend de
la puissance et de la charge de la machine (un autre poste, ou le même avec un navigateur
ouvert, n'aurait pas entraîné les mêmes modèles). On aurait perdu la reproductibilité (classement
et modèle retenu différents d'une exécution à l'autre), la comparabilité entre postes et
la possibilité d'auditer ou de reconstruire le modèle.

**3. La latence du modèle H2O est environ 50 fois celle du modèle FLAML pour la même décision.
D'où vient cet écart ? Quel modèle choisiriez-vous pour autoriser un paiement en temps réel ?**

Mesures : H2O 272 à 466 ms de médiane, FLAML 7.5 à 11.7 ms, soit environ 60 fois plus (même
décision : fraude). L'écart vient de l'architecture :
- le modèle FLAML (LightGBM) est chargé dans le processus Python et prédit en mémoire ;
- pour H2O, chaque requête passe par plusieurs appels REST vers le serveur Java :
  conversion du DataFrame en `H2OFrame` (envoi et analyse des données), prédiction, puis
  relecture du résultat en pandas (avertissement « single-thread ») ;
- le modèle est un ensemble : il faut évaluer plusieurs modèles de base puis le méta-modèle.

Pour autoriser un paiement en temps réel, qui doit répondre en quelques dizaines de ms, on
choisit FLAML : latence de l'ordre de 10 ms, F1 quasi identique (0.9164 contre 0.9237), modèle
de 44 Ko, aucune dépendance à un serveur externe.

**4. À l'étape 7, que révèle le message « Object ... not found » sur l'architecture du service
H2O ? Comment détecteriez-vous automatiquement cette panne (TP 7) ?**

Le point de terminaison MLflow n'est pas autonome : il ne contient pas le modèle, il envoie les
prédictions à un serveur H2O externe qui garde le modèle en mémoire. C'est une dépendance à état,
cachée : quand H2O redémarre, sa mémoire est vide, le modèle
`StackedEnsemble_BestOfFamily_1_...` n'existe plus, et le service répond 400 alors que son
processus tourne toujours. Les deux composants doivent être redémarrés ensemble et dans l'ordre.

Détection automatique : un simple contrôle `/ping` ne suffit pas (il reste à 200). Il faut un
test de bout en bout (smoke test) qui envoie périodiquement une vraie transaction connue à
`/invocations` et vérifie le code 200 et la prédiction attendue, plus une surveillance du taux
d'erreurs 4xx/5xx et de la latence, avec alerte. Dans un workflow automatisé (TP 7), ce test
s'exécute après chaque déploiement et à intervalle régulier ; en cas d'échec, il déclenche une
alerte et/ou le redémarrage du service pour recharger le modèle.

**5. Le réglage manuel du TP 3 a le meilleur F1. Quel modèle déploieriez-vous en production,
et sur quels critères autres que le F1 ?**

Sur nos données, les trois F1 sont très proches (manuel 0.9198, H2O 0.9237, FLAML 0.9164) :
un écart inférieur à 0.01 ne suffit pas à trancher. Je déploierais le modèle FLAML (LightGBM),
sur les critères suivants :
- latence : environ 10 ms contre 270 à 470 ms pour H2O, compatible avec le temps réel ;
- taille : 44 Ko contre 3.8 Mo (H2O) et 33.6 Mo (forêt manuelle) ;
- dépendances : Python seul, pas de Java ni de serveur H2O à maintenir ;
- robustesse : survit au redémarrage d'H2O (étape 7) ;
- explicabilité : un seul modèle, importances et SHAP disponibles ;
- reproductibilité et coût de réentraînement : budget de 25 essais avec graine, environ 10 s.

La forêt manuelle serait un second choix acceptable (même famille de dépendances), mais elle est
bien plus volumineuse. Le modèle H2O est à écarter pour un service temps réel malgré son F1.

**6. Que faut-il conserver pour pouvoir reconstruire à l'identique le modèle H2O dans deux ans ?**

- le script `src/h2o_automl.py` (versionné dans Git) avec tous les paramètres : `max_models=10`,
  `seed=42`, `exclude_algos=['DeepLearning']`, `sort_metric='AUC'` ;
- les données exactes, versionnées avec DVC (`data/transactions.csv.dvc`), et le découpage
  (`test_size=0.25`, `random_state=42`) ;
- la version exacte d'H2O-3 (3.46.0.12, Python et `h2o.jar`) : le format binaire du modèle
  n'est lisible que par la même version, et l'export autonome MOJO n'est pas disponible dans
  l'édition open source ;
- la version de Java (17.0.20) et le système (Windows : XGBoost indisponible, ce qui change
  le classement) ;
- les versions des bibliothèques Python (`pip freeze` : mlflow, pandas, scikit-learn) ;
- le modèle enregistré dans MLflow (`fraude-h2o` version 1, run
  `d8e8e08d9f99400cba40cc3b9f04749c`) avec ses paramètres et sa métrique ;
- les options de démarrage du serveur (`-ip 127.0.0.1 -Xmx2g`), car un cluster mal formé
  bloque l'entraînement (étape 1).

Le plus sûr est de figer tout cela dans une image Docker (Java + H2O + Python), en plus du
script et des données versionnées.
