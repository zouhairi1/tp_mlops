# TP 10 — Construire, déployer et sécuriser l'API REST du modèle — Compte rendu

Environnement : Windows 11, Python 3.11.9 (`tp-mlops\.venv`), FastAPI 0.141.1, uvicorn 0.53.0,
Flask 3.1.3, scikit-learn 1.9.1, Docker 29.9.3. Dossier du TP : `tp-mlops/tp10-api`.

Modèle : `models/model.pkl`, forêt de 300 arbres, profondeur 12. Pour le dossier de Mme Benali
(1 800 MAD, 30 mois, 4 opérations, nuit), il donne **P = 1.0** au lieu de 0,8899 dans le TP :
notre `transactions.csv` diffère de celui du TP (déjà constaté au TP 8). Le test
`test_prediction_benali` vérifie donc 1.0.

**Particularité Windows rencontrée** : avec l'adresse `localhost`, chaque requête prenait
2 secondes. Windows essaie d'abord l'adresse IPv6 `::1`, alors qu'uvicorn n'écoute qu'en IPv4 ;
il attend le refus avant de passer à `127.0.0.1` :

```
127.0.0.1  : 8 ms par requete
localhost  : 2040 ms par requete
```

Toutes les commandes ont donc été lancées avec `127.0.0.1` (le certificat HTTPS couvre
`localhost`, `127.0.0.1` et `::1`).

## Partie A — Flask contre FastAPI

### Étapes 1 et 2

```
$ python appel.py POST http://localhost:5000/predict
200 OK
{"fraude":true,"probabilite":1.0}

$ python appel.py POST http://localhost:5000/predict montant=abc
500 INTERNAL SERVER ERROR
<!doctype html>
<html lang=en>
<title>500 Internal Server Error</title>
<h1>Internal Server Error</h1>

$ python appel.py POST http://localhost:8000/predict
200 OK
{"fraude":true,"probabilite":1.0}

$ python appel.py POST http://localhost:8000/predict montant=abc
422 Unprocessable Entity
{"detail":[{"type":"float_parsing","loc":["body","montant"],"msg":"Input should be a valid number, unable to parse string as a number","input":"abc"}]}
```

Terminal de Flask : `WARNING: This is a development server. Do not use it in a production deployment.`

Pour la même erreur du client, Flask répond 500 (« le serveur a planté ») avec une page HTML ;
FastAPI répond 422 en JSON et désigne le champ fautif (`loc: body, montant`), grâce au schéma
`Transaction`.

## Partie B — L'API en six étapes

### Étapes 3 et 4 : codes HTTP

```
$ curl.exe -sv http://localhost:8000/health
> GET /health HTTP/1.1
> Host: localhost:8000
> User-Agent: curl/8.16.0
< HTTP/1.1 200 OK
< server: uvicorn
< content-type: application/json
{"statut":"ok","modele_charge":true}

$ python appel.py GET  http://localhost:8000/health              -> 200 {"statut":"ok","modele_charge":true}
$ python appel.py GET  http://localhost:8000/v1/model-info       -> 200 {"version_modele":"1.0.0","variables":["montant","anciennete","freq_24h","nuit"]}
$ python appel.py POST http://localhost:8000/v1/predict          -> 200 {"fraude":true,"probabilite":1.0,"version_modele":"1.0.0","id_requete":"2ec5aeb4"}
$ python appel.py POST http://localhost:8000/v1/predict montant=-5 -> 422 {"type":"greater_than","loc":["body","montant"],"msg":"Input should be greater than 0"}
$ python appel.py POST http://localhost:8000/v1/predict pays=MA  -> 422 {"type":"extra_forbidden","loc":["body","pays"],"msg":"Extra inputs are not permitted"}
$ python appel.py GET  http://localhost:8000/v1/predict          -> 405 {"detail":"Method Not Allowed"}
$ python appel.py POST http://localhost:8000/predict             -> 404 {"detail":"Not Found"}
```

### Étape 5 : tests automatiques

```
python -m pytest -q
5 passed, 1 warning in 3.54s
```

### Étape 6 : charger le modèle une seule fois

```
rapide (8000) : 200 requetes, 1 clients : 24 req/s, mediane 40.7 ms, p95 54.3 ms
lent   (8001) : 200 requetes, 1 clients : 7 req/s, mediane 145.4 ms, p95 167.4 ms
```

Recharger le fichier du modèle (14,9 Mo) à chaque requête multiplie la latence par **3,6**
(TP : ×3,8). Les deux versions donnent la même probabilité.

### Étape 7 : plusieurs processus

```
1 processus : 400 requetes, 20 clients : 33 req/s, mediane 606.8 ms, p95 816.3 ms
2 processus : 400 requetes, 20 clients : 24 req/s, mediane 744.4 ms, p95 1617.4 ms

INFO:     Started parent process [19868]
INFO:     Started server process [13356]
INFO:     Application startup complete.
INFO:     Started server process [2384]
INFO:     Application startup complete.
```

Différence avec le TP (×3 sous Linux) : sous Windows, uvicorn lance bien deux processus, mais le
système ne répartit pas les connexions entre eux ; le second processus n'apporte rien et ajoute
même de la contention (p95 plus élevé). La répartition de charge se fait correctement sous Linux,
par exemple dans un conteneur ou avec plusieurs répliques Kubernetes (TP 9).

## Partie C — Attaque puis protection

### Étape 8 : le terrain

```
Terminal 2 :
INFO:     Loading environment from '.env'
INFO:     Uvicorn running on https://127.0.0.1:8443 (Press CTRL+C to quit)

$ python appel.py GET  https://127.0.0.1:8443/health                 -> 200 {"statut":"ok","modele_charge":true}
$ python appel.py POST https://127.0.0.1:8443/v1/predict --cle $CLE  -> 200 {"fraude":true,"probabilite":1.0,"version_modele":"1.0.0","id_requete":"99b8e3b4"}
$ python appel.py POST http://127.0.0.1:8001/v1/predict --cle admin  -> 200 {"fraude":true,"probabilite":1.0}
```

Clé de 43 caractères aléatoires dans `.env` ; certificat local `trustme` dans `certs/` ; les deux
sont exclus de Git (`.gitignore`) et des images (`.dockerignore`).

### Étape 9 — Pratique 1 : HTTPS (`attaques/espion.py`)

Espion devant le brouillon (HTTP) :

```
espion en ecoute sur 9001, relaie vers 8001
--- client -> serveur : 287 octets ---
POST /v1/predict HTTP/1.1
Host: 127.0.0.1:9001
User-Agent: python-requests/2.34.2
X-API-Key: admin
Content-Type: application/json

{"montant": 1800, "anciennete": 30, "freq_24h": 4, "nuit": 1}
```

Espion devant la version sécurisée (HTTPS) :

```
espion en ecoute sur 9443, relaie vers 8443
--- client -> serveur : 517 octets ---
16 03 01 02 00 01 00 01 fc 03 03 70 0d 83 52 37 9a 3f 60 ce c2 b2 7f 2b ...
--- client -> serveur : 80 octets ---
14 03 03 00 01 01 17 03 03 00 45 ff 76 65 aa 09 23 4b f0 4a 1a a8 e2 a0 ...
--- client -> serveur : 369 octets ---
17 03 03 01 19 a9 27 bb 6a d0 53 83 2a 59 8f e4 b1 30 c9 85 ee 8c 6d fc ...
la cle apparait-elle chez l'espion ? 0 fois
```

En HTTP, l'espion lit la clé et le dossier de la cliente. En HTTPS, il ne voit que des octets
chiffrés (`16 03 01` : poignée de main TLS, `17 03 03` : données chiffrées), et le client obtient
pourtant sa réponse normalement.

### Étape 10 — Pratique 2 : clé d'API (`attaques/deviner_cle.py`)

```
Brouillon :
essai  1  cle=''              -> 401
...
essai 10  cle='cle'           -> 401
essai 11  cle='admin'         -> 200
CLE TROUVEE en 11 essais : 'admin'

Version securisee :
essai  1  cle=''              -> 401
...
essai 14  cle='cle-tp-2026'   -> 401
echec : aucune des 14 cles n'a fonctionne
```

### Étape 11 — Pratique 3 : secrets dans le code et l'image

```
api/brouillon.py:12:CLE_API = "admin"
api/main_securisee.py:14:CLE_API = os.environ["API_KEY"]

Construction de fraude-api:mauvais :
 1 warning found (use docker --debug to expand):
 - SecretsUsedInArgOrEnv: Do not use ARG or ENV instructions for sensitive data (ENV "API_KEY") (line 8)

docker history --no-trunc fraude-api:mauvais | Select-String API_KEY
<missing> About a minute ago ENV API_KEY=k3y-ex3mple-2026
docker run --rm fraude-api:mauvais printenv API_KEY
k3y-ex3mple-2026

docker history --no-trunc fraude-api:securisee | Select-String API_KEY   -> (aucune ligne)
docker run --rm fraude-api:securisee printenv API_KEY                    -> (rien, code de sortie 1)
```

Écart avec le TP : image de départ `python:3.11-slim` et versions des bibliothèques identiques à
l'environnement d'entraînement (scikit-learn 1.9.1, pandas 3.0.6), pour que le modèle sérialisé se
recharge à l'identique.

### Étape 12 — Pratique 4 : validation (`attaques/entrees_piegees.py`)

```
Brouillon :
montant negatif      -> 200  {"fraude":false,"probabilite":0.065}
nuit = 7             -> 200  {"fraude":true,"probabilite":1.0}
montant gigantesque  -> 500  Traceback (most recent call last):   File "C:\Users\DELL
champ en plus        -> 200  {"fraude":true,"probabilite":1.0}
montant texte        -> 500  Traceback (most recent call last):   File "C:\Users\DELL
champ manquant       -> 500  Traceback (most recent call last):   File "C:\Users\DELL

Version securisee :
montant negatif      -> 422  {"detail":[{"type":"greater_than","loc":["body","montant
nuit = 7             -> 422  {"detail":[{"type":"less_than_equal","loc":["body","nuit
montant gigantesque  -> 422  {"detail":[{"type":"less_than_equal","loc":["body","mont
champ en plus        -> 422  {"detail":[{"type":"extra_forbidden","loc":["body","role
montant texte        -> 422  {"detail":[{"type":"float_parsing","loc":["body","montan
champ manquant       -> 422  {"detail":[{"type":"missing","loc":["body","nuit"],"msg"
```

### Étape 13 — Pratique 5 : limite de débit (`attaques/inonder.py`)

```
Brouillon :          100 requetes en 1.5 s    HTTP 200 : 100
Version securisee :  100 requetes en 1.1 s    HTTP 200 : 60   HTTP 429 : 40
$ python appel.py POST https://127.0.0.1:8443/v1/predict --cle $CLE
429 Too Many Requests
{"detail":"trop de requetes, reessayez dans une minute"}
```

(Mesure faite après une minute d'attente, pour partir d'une fenêtre vide : exactement 60
acceptées.)

### Étape 14 — Pratique 6 : erreurs discrètes (`attaques/provoquer_erreur.py`)

```
Brouillon (debug=True) :
HTTP 500 - 5160 caracteres de reponse
chemin et ligne du code : File "C:\Users\DELL\Downloads\tp_mlops\tp-mlops\tp10-api\api\brouillon.py", line 20, in predict
instruction fautive     : p = float(modele.predict_proba(X)[0, 1])
bibliotheques visibles  : anyio, fastapi, pandas, sklearn, starlette
derniere ligne          : ValueError: could not convert string to float: 'abc'

Version securisee :
HTTP 422 - 151 caracteres de reponse

Brouillon corrige (debug=False) :
HTTP 500 - 21 caracteres de reponse
reponse                 : Internal Server Error
Journal du serveur : ERROR: Exception in ASGI application ... ValueError: could not convert string to float: 'abc'
```

### Étape 15 — Pratique 7 : conteneur sans privilèges

```
$ python appel.py POST http://127.0.0.1:8082/v1/predict --cle $CLE
200 OK
{"fraude":true,"probabilite":1.0,"version_modele":"1.0.0","id_requete":"c619a71f"}

conteneur mauvais :   whoami -> root
  -rwxr-xr-x 1 root root 14869081 Nov  3 10:38 model.pkl
  -rw-r--r-- 1 root root        0 Dec  1 11:43 modele_pirate.pkl
conteneur securisee : whoami -> app
  touch: cannot touch 'models/modele_pirate.pkl': Permission denied
  -rwxr-xr-x 1 root root 14869081 Nov  3 10:38 model.pkl
```

### Étape 16 — Pratique 8 : journal

```
Terminal 1 (brouillon) :
2026-12-01 11:34:33,999 INFO cle=admin donnees={'montant': 1800, 'anciennete': 30, 'freq_24h': 4, 'nuit': 1}
INFO:     127.0.0.1:63327 - "POST /v1/predict HTTP/1.1" 200 OK

Terminal 2 (version securisee) :
2026-12-01 11:34:33,472 INFO prediction id=99b8e3b4 version=1.0.0 proba=1.0000 duree_ms=126.9
INFO:     127.0.0.1:57176 - "POST /v1/predict HTTP/1.1" 401 Unauthorized
INFO:     127.0.0.1:53998 - "POST /v1/predict HTTP/1.1" 422 Unprocessable Entity
INFO:     127.0.0.1:63836 - "POST /v1/predict HTTP/1.1" 429 Too Many Requests
totaux : 200 : 63   401 : 14   422 : 7   429 : 41
la vraie cle apparait dans le journal securise : 0 fois
```

Le journal du brouillon contient la clé et le dossier client ; celui de la version sécurisée
n'écrit que l'identifiant, la version, la probabilité et la durée, et ses codes 401 (14 essais de
clé), 422 (données piégées) et 429 (débit) racontent l'attaque.

### Étape 17 — Bilan et nettoyage

Bilan dans `tp10-api/bilan-tp10.md`. Conteneurs `mauvais` et `securisee` supprimés, image
`fraude-api:mauvais` supprimée ; `fraude-api:securisee` conservée pour les TP suivants.

## Questions du compte rendu

**1. Pour `montant=abc`, Flask a répondu 500 et FastAPI 422. Lequel aide le développeur de
l'application cliente, et pourquoi ?**

FastAPI. Le 422 dit que **l'erreur vient du client** (sa requête est invalide), en JSON, et
précise le champ (`body, montant`), le problème (« Input should be a valid number ») et la valeur
reçue (`abc`) : le développeur sait exactement quoi corriger. Le 500 de Flask dit seulement « le
serveur a planté », dans une page HTML : le client croit à une panne du service et ne sait pas que
c'est sa donnée qui est en cause.

**2. Expliquez la différence entre les codes 404, 405 et 422 obtenus à l'étape 4.**

- **404 Not Found** : l'adresse n'existe pas (`/predict` : seule `/v1/predict` existe).
- **405 Method Not Allowed** : l'adresse existe, mais pas avec cette méthode (GET au lieu de POST).
- **422 Unprocessable Entity** : bonne adresse, bonne méthode, mais le contenu ne respecte pas le
  schéma (montant négatif, champ inconnu `pays`).

**3. Donnez vos deux médianes de l'étape 6 et leur rapport. Pourquoi les cinq tests de l'étape 5
passent-ils quand même avec `main_lent.py` ? Quel type de test aurait détecté le problème ?**

40,7 ms (chargé une fois) contre 145,4 ms (rechargé à chaque appel) : rapport de **3,6**. Les tests
de l'étape 5 vérifient le **comportement** (codes, probabilité, validation) : la version lente
donne exactement les mêmes réponses, elle est seulement plus lente. Il faut un **test de
performance** (ou de charge) avec un seuil, par exemple « la médiane doit rester sous 60 ms pour
200 requêtes », exécuté automatiquement (CI).

**4. Donnez vos deux débits de l'étape 7. Avec `--workers 2`, la limite de 60 requêtes par minute
de l'étape 13 est-elle encore respectée exactement ? Pourquoi ?**

33 req/s avec 1 processus, 24 req/s avec 2 processus (sous Windows, les connexions ne sont pas
réparties ; sous Linux on attend environ ×3). **Non**, la limite ne serait plus exacte : le
compteur `appels` est un dictionnaire en mémoire, **propre à chaque processus**. Avec 2 processus,
chacun autorise 60 requêtes par minute, donc jusqu'à 120 au total selon la répartition. Pour une
limite globale, il faut un compteur partagé (Redis) ou une passerelle devant l'API.

**5. L'espion de l'étape 9 a lu la clé `admin`. Une clé de 43 caractères aléatoires aurait-elle été
protégée en HTTP ? Que faut-il donc toujours combiner ?**

Non. L'espion ne devine pas la clé : il la **lit** dans l'en-tête `X-API-Key`, quelle que soit sa
longueur ; il pourrait ensuite la réutiliser. Il faut toujours combiner **une clé forte** (contre
la devinette) **et HTTPS** (contre l'écoute du réseau).

**6. À l'étape 10, les 14 essais reçoivent 401 avant d'être comptés par `limiter_debit`. Un
attaquant peut donc essayer des millions de clés. Proposez une protection.**

Limiter aussi les **échecs d'authentification**, par adresse IP : par exemple 5 clés invalides
par minute, puis 429 ou blocage temporaire de l'adresse (avec délai croissant). On peut ajouter un
journal et une alerte sur les rafales de 401. Avec une clé aléatoire de 43 caractères, l'attaque
reste de toute façon impossible en pratique, mais la limitation évite la charge et signale
l'attaque.

**7. Pourquoi `.env` figure-t-il à la fois dans `.gitignore` et dans `.dockerignore` ? Où placer la
clé en production ?**

Ce sont deux fuites différentes : `.gitignore` l'empêche d'entrer dans le **dépôt Git** (et son
historique, partagé avec d'autres) ; `.dockerignore` l'empêche d'être copié dans l'**image**
(n'importe qui peut lire les fichiers d'une image avec `docker history`, `docker run` ou en
l'exportant). En production, la clé vient d'un **coffre à secrets** (Vault, gestionnaire de secrets
du fournisseur cloud) ou d'un **Secret Kubernetes**, injecté au lancement comme variable
d'environnement.

**8. Le brouillon a renvoyé une probabilité pour `nuit = 7` (étape 12). Pourquoi est-ce plus
dangereux qu'une erreur 500 ?**

Une erreur 500 se voit : le client sait que la requête a échoué. Une prévision pour une donnée
absurde est une **réponse fausse qui a l'air valide** : elle est utilisée (paiement bloqué ou
accepté) sans que personne ne s'en aperçoive, et le modèle extrapole hors de ce qu'il a appris. Une
erreur silencieuse est plus dangereuse qu'une erreur visible.

**9. Parmi les 8 pratiques, lesquelles sont assurées par le code de l'API, et lesquelles par la
façon de la déployer (serveur, conteneur, réseau) ?**

- **Par le code de l'API** : 2 clé d'API (vérification), 4 validation (schéma), 5 limite de
  débit, 6 erreurs discrètes (`debug=False`, réponses génériques), 8 journal sans données
  personnelles.
- **Par le déploiement** : 1 HTTPS (certificat sur uvicorn, ou passerelle/Ingress devant l'API),
  3 secrets (fournis par l'environnement, `.env` hors de Git et de l'image, coffre à secrets),
  7 conteneur sans privilèges (instruction `USER` du Dockerfile).
- La pratique 3 est mixte : le code lit la clé dans l'environnement (`os.environ`), le déploiement
  la fournit.
