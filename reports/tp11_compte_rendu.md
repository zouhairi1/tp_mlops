# TP 11 — Applications web et mobile pour le modèle — Compte rendu

**Environnement** : Windows 11, Python 3.11 (`tp-mlops\.venv`), FastAPI, Flask 3.1.3, Django 5.2.20,
Node.js 22, Expo SDK 58, Docker 29.9.3. **Dossier du projet** : `tp-mlops/tp11-projet`.
**Parcours mobile choisi** : React Native.

## L'idée du TP en une minute

On a déjà un modèle qui détecte la fraude. Ici, on le met entre les mains d'utilisateurs, de trois façons :

```
Site Flask ───────────► model.pkl          (le modèle est copié dans le site)

Site Django ──────────┐
                      ├──► API FastAPI ──► model.pkl     (un seul modèle, partagé)
Application mobile ───┘    (port 8000)
```

| Programme | Port | Rôle |
|---|---|---|
| API FastAPI | 8000 | reçoit une transaction, renvoie le verdict |
| Site Flask | 5000 | page web avec le modèle à l'intérieur |
| Site Django | 8085 | page web qui appelle l'API et garde un historique |
| Application React Native | 8081 | écran mobile, ouvert ici dans le navigateur |
| Serveur muet | 8998 | faux serveur qui ne répond jamais, pour tester le délai d'attente |

**Deux différences avec l'énoncé**
- Mme Benali obtient **1.0** au lieu de 0.8899 : nos données d'entraînement diffèrent (déjà vu aux TP 8 et 10).
- Django tourne sur **8085** au lieu de 8080, déjà occupé par Airflow sur ce poste.

---

## Partie A — Préparer l'API

### Étape 1 — Préparer le dossier

**Ce qu'on fait** : copier dans `tp11-projet/api` le modèle, le Dockerfile et les fichiers utiles du TP 10.
**Pourquoi** : le projet doit pouvoir être relancé seul.

```
Dockerfile:12:CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**C'est correct si** la ligne contient `api.main:app` et non plus `api.main_securisee:app`.

### Étape 2 — L'API avec CORS

**Ce qu'on fait** : reprendre l'API sécurisée du TP 10 et y ajouter la liste des pages web autorisées,
lue dans `.env` (`ORIGINES_WEB`).
**Pourquoi** : un navigateur interdit à une page d'appeler un autre serveur, sauf si ce serveur l'autorise.
C'est la règle **CORS**.

```python
ORIGINES = [o.strip() for o in os.getenv("ORIGINES_WEB", "").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=ORIGINES, ...)
```

```
origines web autorisees (CORS) : ['http://localhost:8081', 'http://localhost:8082']

$ python appel.py GET http://localhost:8000/health
200 OK
{"statut":"ok","modele_charge":true}

$ python appel.py POST http://localhost:8000/v1/predict --cle cle-app-mobile-tp11
200 OK
{"fraude":true,"probabilite":1.0,"version_modele":"1.0.0","id_requete":"88e1d1f0"}

$ python verifier_cors.py
http://localhost:8081    -> 200 autorisee
http://localhost:8082    -> 200 autorisee
http://localhost:9999    -> 400 REFUSEE
```

**C'est correct si** 8081 et 8082 sont autorisés et si 9999, une page inconnue, est **refusée**.

**Problème rencontré** : `Path '.env' does not exist` au lancement. Le fichier `.env` n'avait pas encore été
créé ; il suffisait de l'écrire avant de lancer l'API.

### Étape 3 — Le contrat et l'adresse

**Ce qu'on fait** : noter ce que l'API attend et renvoie, puis l'appeler par l'adresse wifi du poste.
**Pourquoi** : un téléphone ne peut pas utiliser `localhost`, qui désigne le téléphone lui-même.

```
$ python appel.py GET http://10.22.60.76:8000/health
200 OK
{"statut":"ok","modele_charge":true}
```

| Envoyé | Bornes | | Renvoyé | Type |
|---|---|---|---|---|
| `montant` | > 0, ≤ 1 000 000 | | `fraude` | booléen |
| `anciennete` | 0 à 600 mois | | `probabilite` | nombre |
| `freq_24h` | 0 à 500 | | `version_modele` | texte |
| `nuit` | 0 ou 1 | | `id_requete` | texte |

Codes : **200** prédiction, **401** mauvaise clé, **422** données refusées, **429** trop d'appels.

---

## Partie B — Les sites web

### Étape 4 — Flask, version 1

**Ce qu'on fait** : une page avec un formulaire. Flask charge lui-même `model.pkl` et prédit, sans l'API.

```
montant 1800 -> Fraude probable : probabilite 1.0
montant -5   -> Transaction normale : probabilite 0.065
montant abc  -> Tous les champs doivent etre des nombres.
```

**Ce qu'il faut voir** : un montant de **-5** n'existe pas, et pourtant le site répond « Transaction normale ».
Le modèle répond toujours, même à une donnée absurde.

![Flask v1, montant -5](../tp11-projet/captures/flask_v1_moins5.png)

### Étape 5 — Flask, version 2

**Ce qu'on fait** : vérifier les bornes **avant** de prédire.

```python
hors = [c for c, (mini, maxi) in BORNES.items() if not mini <= donnees[c] <= maxi]
```

```
montant 1800 -> Fraude probable : probabilite 1.0
montant -5   -> Valeur hors bornes : montant
montant abc  -> Tous les champs doivent etre des nombres.
```

**C'est correct si** -5 est maintenant refusé et si Mme Benali garde le même résultat.

![Flask v2, montant -5](../tp11-projet/captures/flask_v2_moins5.png)

### Étapes 6 à 8 — Créer le site Django

**Ce qu'on fait** : un site qui n'a **pas** de modèle. Il appelle l'API et enregistre chaque vérification.

| Fichier | Rôle |
|---|---|
| `fraude/models.py` | la table de l'historique |
| `fraude/forms.py` | les champs du formulaire et leurs bornes |
| `fraude/views.py` | appelle l'API, puis enregistre le résultat |
| `banque/urls.py` | quelle adresse ouvre quelle page |
| `fraude/admin.py` | affiche l'historique dans l'administration |
| `banque/settings.py` | réglages ; la clé de l'API est lue dans `api/.env` |

```
$ python manage.py check
System check identified no issues (0 silenced).
$ python manage.py makemigrations fraude
    + Create model Verification
$ python manage.py migrate
  Applying fraude.0001_initial... OK
$ python manage.py createsuperuser
Superuser created successfully.
```

### Étape 9 — Tester Django et retrouver l'historique

```
Benali               : Fraude probable : probabilite 1,0 - modele 1.0.0, reference 9175329c
-5 (navigateur)      : Value must be greater than or equal to 0.01.
-5 (serveur Django)  : Assurez-vous que cette valeur est supérieure ou égale à 0.01.
250, 84, 1, jour     : Transaction normale : probabilite 0,0224 - reference 35e39b29
12000, 2, 15, nuit   : Fraude probable : probabilite 0,9933 - reference 92c6c3a9
API arrêtée          : Service de prediction indisponible, reessayez plus tard.
```

Journal de l'API au même moment :

```
prediction id=9175329c version=1.0.0 proba=1.0000 duree_ms=259.1
prediction id=35e39b29 version=1.0.0 proba=0.0224 duree_ms=12.5
prediction id=92c6c3a9 version=1.0.0 proba=0.9933 duree_ms=24.4
```

**C'est correct si** les mêmes références apparaissent sur le site, dans l'administration et dans le journal.
Le test -5 n'est dans aucun des deux : Django l'a refusé sans appeler l'API.

![Django, Mme Benali](../tp11-projet/captures/django_benali.png)
![Django, API arrêtée](../tp11-projet/captures/django_api_arretee.png)
![Administration Django](../tp11-projet/captures/django_admin.png)

La capture de l'administration a été prise à la fin du TP : elle contient aussi deux vérifications
supplémentaires de Mme Benali (`fde7d66d` et `5457e159`).

---

## Partie C — L'application mobile (React Native)

### Étapes 10 et 11 — Le projet, la configuration et la couche service

**Ce qu'on fait** : séparer l'application en trois fichiers.

| Fichier | Rôle |
|---|---|
| `src/config.js` | l'adresse et la clé de l'API, et rien d'autre |
| `src/service.js` | le seul fichier qui parle à l'API ; traduit les erreurs en messages clairs |
| `App.js` | l'écran |

**Pourquoi** : si l'adresse de l'API change, on ne modifie qu'un seul fichier.

### Étape 12 — Tester sans écran

```
$ node --no-warnings essai.mjs
1. dossier Benali  -> fraude=true probabilite=1 version=1.0.0 ref=4e220432          (282 ms)
2. montant = -5    -> message affiche : "Donnees saisies invalides."                (12 ms)
3. mauvaise cle    -> message affiche : "Application non autorisee."                (6 ms)
4. API arretee     -> message affiche : "Pas de connexion au service."              (5 ms)
5. API muette (3 s) -> message affiche : "Le service ne repond pas, reessayez."     (3013 ms)
```

**C'est correct si** chaque panne donne un message compréhensible, et si le cas 5 s'arrête après 3 s.

### Étapes 13 et 14 — L'écran à quatre états

| 1. Saisie | 2. Chargement | 3. Résultat | 4. Erreur |
|---|---|---|---|
| ![](../tp11-projet/captures/mobile_etat1_saisie.png) | ![](../tp11-projet/captures/mobile_etat2_chargement.png) | ![](../tp11-projet/captures/mobile_etat3_benali.png) | ![](../tp11-projet/captures/mobile_etat4_moins5.png) |

Journal de l'API :

```
"OPTIONS /v1/predict HTTP/1.1" 200 OK          <- le navigateur demande l'autorisation (CORS)
prediction id=eee8c39b version=1.0.0 proba=1.0000 duree_ms=54.6
"POST /v1/predict HTTP/1.1" 200 OK
```

**C'est correct si** la référence à l'écran (`eee8c39b`) est celle du journal. `expo-doctor` : 20/20 contrôles.

---

## Partie D — Le projet complet

### Étape 15 — L'API dans un conteneur

**Ce qu'on fait** : remplacer l'API lancée à la main par la même API dans Docker.

```
$ docker build -t fraude-api:tp11 .
$ docker run -d --name fraude-tp11 -p 8000:8000 --env-file .env fraude-api:tp11
fraude-tp11 Up 7 seconds 0.0.0.0:8000->8000/tcp
$ python appel.py POST http://localhost:8000/v1/predict --cle cle-app-mobile-tp11
200 OK
{"fraude":true,"probabilite":1.0,"version_modele":"1.0.0","id_requete":"a4c6face"}
```

**C'est correct si** Django et l'application mobile continuent de marcher **sans aucune modification**.
Le conteneur tourne avec l'utilisateur `app` (pas root) et ne contient pas de fichier `.env`.

### Étape 16 — Suivre une prédiction de bout en bout

```
Application mobile : ref. 04bb57cc        Site Django : reference 5457e159

$ docker logs fraude-tp11
"OPTIONS /v1/predict HTTP/1.1" 200 OK
prediction id=04bb57cc version=1.0.0 proba=1.0000 duree_ms=180.0     <- application mobile
prediction id=5457e159 version=1.0.0 proba=1.0000 duree_ms=75.7      <- site Django
```

**Ce qu'il faut voir** : la ligne `OPTIONS` n'existe que pour l'application ouverte dans le navigateur. Django
appelle l'API de serveur à serveur, donc sans CORS. Le journal ne contient aucune donnée du client.

### Étape 17 — Le plan de tests

| # | Test | Résultat obtenu | |
|---|---|---|---|
| 1 | Mme Benali | Fraude probable, 1, modèle 1.0.0, réf. 04bb57cc | ✅ |
| 2 | montant = -5 | Donnees saisies invalides. | ✅ |
| 3 | mauvaise clé | Application non autorisee. | ✅ |
| 4 | conteneur arrêté | mobile : Pas de connexion au service. / Django : Service de prediction indisponible | ✅ |
| 5 | API muette | bouton désactivé, puis « Le service ne repond pas, reessayez. » après 8,4 s | ✅ |
| 6 | sans CORS | Pas de connexion au service. | ✅ |
| 7 | Django, montant -5 | refusé, aucune ligne dans le journal | ✅ |
| 8 | téléphone en mode avion | **non joué** : demande un vrai téléphone avec Expo Go | ⏳ |

Détail du test 6 :

```
Console du navigateur : Access to fetch at 'http://localhost:8000/v1/predict' from origin
'http://localhost:8081' has been blocked by CORS policy [...]
docker logs sans-cors : origines web autorisees (CORS) : AUCUNE
                        "OPTIONS /v1/predict HTTP/1.1" 400 Bad Request
```

Cette erreur se corrige dans l'API (`ORIGINES_WEB`, puis redémarrage), jamais dans l'application.

### Étape 18 — Livrer

`README.md` (comment relancer le projet), `.gitignore` et `bilan-tp11.md` sont dans `tp11-projet`.
La clé (`api/.env`) et la base (`db.sqlite3`) ne sont pas suivies par Git.
Le bonus (APK Android) n'a pas été fait.

---

## Réponses aux questions

**1. Pourquoi le modèle ne proteste-t-il pas avec -5 ? Où vérifie-t-on les données ?**
Une forêt compare des nombres à des seuils ; elle donne donc une réponse pour n'importe quel nombre. On vérifie
maintenant dans Flask (`BORNES`), dans Django (`forms.py`) et dans l'API (Pydantic), qui protège aussi l'application mobile.

**2. Flask (modèle dans le site) ou Django (appel de l'API) quand une nouvelle version du modèle arrive ?**
Avec Flask, il faut remplacer le fichier et redéployer chaque application qui en a une copie. Avec Django, on
met à jour l'API une seule fois et toutes les applications utilisent le nouveau modèle.

**3. Rôle des fichiers Django ? Que garde la base que le journal ne garde pas ?**
`models.py` : la table ; `forms.py` : les champs et leurs bornes ; `views.py` : le traitement ; `urls.py` : les
adresses ; `admin.py` : l'affichage de l'historique. La base garde le dossier (montant, ancienneté, opérations, nuit),
utile au métier et protégé par un compte. Le journal technique, lu et copié plus largement, ne garde que la
référence, la version, la probabilité et la durée, pour ne pas exposer de données personnelles.

**4. Pourquoi CORS seulement dans le navigateur ? Et pour une page sur le port 8090 ?**
C'est le navigateur qui applique CORS. Django (serveur à serveur) et une application installée sur un téléphone
n'ont pas cette règle. Pour 8090 : ajouter `http://localhost:8090` à `ORIGINES_WEB`, puis redémarrer l'API.

**5. `localhost`, `10.0.2.2` et `kIsWeb` ?**
Dans l'émulateur, `localhost` est l'émulateur lui-même, et `10.0.2.2` désigne le poste. Cette adresse n'existe pas
pour Chrome, où l'appel attend puis échoue. `kIsWeb` (Flutter) vaut vrai dans un navigateur et choisit alors
`localhost`. Pour un vrai téléphone : l'adresse wifi du poste (ici `http://10.22.60.76:8000`).

**6. Pourquoi tester la couche service avant l'écran ? Et sans délai d'attente ?**
Si un problème apparaît ensuite, on sait qu'il vient de l'écran. Sans délai, au cas 5, l'application resterait
bloquée sur le chargement, sans message.

**7. Les quatre états de l'écran ? Pourquoi désactiver le bouton ?**
Saisie, chargement, résultat, erreur. Le bouton désactivé évite d'envoyer deux fois la même demande.

**8. Pourquoi le passage au conteneur n'a-t-il rien changé pour les applications ?**
Le contrat est resté le même : même adresse, même port, même clé, mêmes champs. Les applications ne savent pas
comment l'API est lancée.

**9. Quand la clé reste-t-elle secrète ? Que faire pour le grand public ?**
Elle reste secrète dans Django, car elle ne quitte pas le serveur. Dans l'application mobile, n'importe qui peut
l'extraire. Pour le grand public : connexion de chaque utilisateur, jetons personnels de courte durée, limite
d'appels par utilisateur et possibilité de révoquer un accès.

**10. Que changer avant de publier l'application ?**
Côté API : HTTPS avec un certificat reconnu. Côté application : une adresse `https://` et aucune autorisation du
HTTP en clair (`usesCleartextTraffic`).

---

## Relancer le projet pour une démonstration

Docker Desktop doit être démarré. Depuis `C:\Users\DELL\Downloads\tp_mlops\tp-mlops\tp11-projet` :

```powershell
# terminal 1 : l'API
docker start fraude-tp11

# terminal 2 : Django -> http://localhost:8085
..\.venv\Scripts\Activate.ps1
cd web_django
python manage.py runserver 8085

# terminal 3 : application mobile -> http://localhost:8081
cd app_mobile
npm run web

# terminal 4 (facultatif) : Flask -> http://localhost:5000
..\.venv\Scripts\Activate.ps1
flask --app web_flask/app run --port 5000
```
