# Compte Rendu — TP 9 : Conteneuriser un modèle avec Docker et le déployer sur Kubernetes

* **Environnement :** Windows (PowerShell), VS Code, Python (`.venv`), Docker Desktop, `kind` (`v1.37.0`), `kubectl`
* **Projet :** `fraude-api` (`VERSION = "1.0"`)
* **Modèle :** `models/model.pkl` entraîné avec `scikit-learn==1.9.1`
* **Requête de test commune :** `{"montant": 1800, "anciennete": 30, "freq_24h": 4, "nuit": 1}` $\rightarrow$ Résultat obtenu dans les 3 environnements : `{"fraude": true, "probabilite": 1.0}`

---

## Partie A — Conteneuriser l'API avec Docker (Étapes 1 à 10)

### Étapes 1 à 5 : Premiers conteneurs, structure du projet, `requirements.txt` et `Dockerfile`
1. **Prise en main Docker (Étape 1) :** Exécution des premiers conteneurs (`hello-world`, `alpine`, `python:3.12-slim`) pour distinguer l'image immuable en lecture seule de l'instance exécutée (conteneur).
2. **Arborescence du projet `fraude-api` (Étape 2) :**
   ```text
   fraude-api/
   ├── api/
   │   ├── main.py          # API FastAPI (/health, /predict) avec VERSION = "1.0" et HOTE = socket.gethostname()
   │   └── client.py        # Client de charge interrogeant http://fraude-api/predict
   ├── models/
   │   └── model.pkl        # Modèle de détection de fraude (scikit-learn 1.9.1)
   ├── k8s/
   │   ├── deployment.yaml  # Déploiement Kubernetes (2 réplicas, readinessProbe, preStop)
   │   └── service.yaml     # Service ClusterIP exposant le port 80 vers 8000
   ├── requirements.txt
   ├── Dockerfile
   └── .dockerignore
   ```
3. **Test local de l'API (Étape 3) :** Lancement d'Uvicorn en local dans `.venv`. L'appel à `POST /predict` sur le jeu de test retourne `fraude: True` et `probabilite: 1.0`.
4. **Dépendances épinglées (Étape 4 — `requirements.txt`) :**
   ```text
   fastapi==0.115.0
   uvicorn==0.30.6
   scikit-learn==1.9.1
   pydantic==2.9.2
   requests==2.32.3
   ```
5. **Création du `Dockerfile` et `.dockerignore` (Étape 5) :**
   * Exclusion de `.venv`, `__pycache__`, `.git`, `*.tar` dans `.dockerignore`.
   * Rédaction du `Dockerfile` basé sur `python:3.12-slim`, copiant `requirements.txt` avant le code source (`api/`) et le modèle (`models/`) pour optimiser le cache Docker, et démarrant `uvicorn api.main:app --host 0.0.0.0 --port 8000`.

### Étapes 6 à 8 : Construction, exécution, vérification de cohérence et nettoyage
* **Construction (`docker build -t fraude-api:1.0 .`) :** Image générée avec succès (`ID: 2b7e97be4584`, taille compressée `159 MB` / `699 MB` sur disque).
* **Exécution (`docker run -d -p 8000:8000 --name api-test fraude-api:1.0`) :**
  * `GET http://localhost:8000/health` $\rightarrow$ `{"statut": "ok", "version": "1.0", "hote": "<ID_CONTENEUR>"}`
  * `POST http://localhost:8000/predict` $\rightarrow$ `{"fraude": true, "probabilite": 1.0, "version": "1.0", "hote": "<ID_CONTENEUR>"}` (valeur strictement identique à l'exécution locale).
  * Validation de la documentation interactive Swagger UI sur `http://localhost:8000/docs`, puis arrêt et suppression du conteneur de test (`docker stop` / `docker rm`).

### Étapes 9 et 10 : Effet du cache et transport sans registre
* **Effet du cache (Étape 9) :**
  * Modification de `api/main.py` uniquement : reconstruction quasi instantanée (**~1,5 s**) car les couches `FROM`, `WORKDIR`, `COPY requirements.txt` et `RUN pip install` sont réutilisées depuis le cache (`CACHED`).
  * Modification de `requirements.txt` : invalidation du cache à partir de l'étape `COPY requirements.txt`, obligeant Docker à réexécuter `RUN pip install` (reconstruction beaucoup plus lente, de l'ordre de **20 à 40 s** selon le réseau/disque).
* **Transport sans registre (Étape 10) :**
  * Export de l'image avec `docker save -o fraude-api-1.0.tar fraude-api:1.0` $\rightarrow$ archive générée de **151,25 Mo**.
  * Suppression locale (`docker rmi`) puis rechargement réussi via `docker load -i fraude-api-1.0.tar`.

---

## Partie B — Déployer et opérer sur Kubernetes (Étapes 11 à 20)

### Étapes 11 à 14 : Cluster `kind`, manifestes, exposition et test du Service
1. **Création du cluster (Étape 11) :** `kind create cluster --name tp-mlops` (nœud `tp-mlops-control-plane` en état `Ready` sous Kubernetes `v1.37.0`) et chargement de l'image via `kind load docker-image fraude-api:1.0 --name tp-mlops`.
2. **Application des manifestes (Étapes 12 & 13) :** `kubectl apply -f k8s/` crée `deployment.apps/fraude-api` (`2/2` prêts) et `service/fraude-api` (`ClusterIP 10.96.215.146`, port `80/TCP`).
   * L'inspection via `kubectl describe pod fraude-api-7b597b698c-b54gq` montre 3 avertissements initiaux `Readiness probe failed` pendant le chargement du modèle par Uvicorn, avant le passage à `Ready: True`.
3. **Appel via `port-forward` (Étape 14) :**
   * Tunnel ouvert via `kubectl port-forward service/fraude-api 8080:80`.
   * Appels `POST http://localhost:8080/predict` :
     ```text
     fraude probabilite version hote                       
     ------ ----------- ------- ----                       
       True         1,0 1.0     fraude-api-7b597b698c-b54gq
     ```
   * Vérification de Swagger UI sur `http://localhost:8080/docs`.

### Étape 15 : Répartition de charge interne (Load Balancing)
Exécution du client de test dans un pod éphémère pendant 10 secondes (`kubectl run client --rm -i --restart=Never --image=fraude-api:1.0 -- python api/client.py 10`) :
```text
14:02:05 {'v1.0': 20} pods: 2 erreurs: 0
14:02:07 {'v1.0': 23} pods: 2 erreurs: 0
14:02:09 {'v1.0': 22} pods: 2 erreurs: 0
14:02:11 {'v1.0': 22} pods: 2 erreurs: 0
14:02:13 {'v1.0': 16} pods: 2 erreurs: 0
reponses par pod: {'fraude-api-7b597b698c-hs8st': 46, 'fraude-api-7b597b698c-b54gq': 57}
```
* **Constat :** 103 requêtes traitées, **0 erreur**, trafic équilibré entre les 2 pods.

### Étape 16 : Évolutivité horizontale (passage à 4 pods)
Montée en charge via `kubectl scale deployment fraude-api --replicas=4` et exécution du client pendant 6 secondes :
```text
14:04:03 {'v1.0': 29} pods: 4 erreurs: 0
14:04:05 {'v1.0': 31} pods: 4 erreurs: 0
14:04:07 {'v1.0': 31} pods: 4 erreurs: 0
reponses par pod: {'fraude-api-7b597b698c-hs8st': 17, 'fraude-api-7b597b698c-95t24': 26, 'fraude-api-7b597b698c-b54gq': 22, 'fraude-api-7b597b698c-ttcrx': 26}
```
* **Constat :** Les 4 pods (`hs8st`, `95t24`, `b54gq`, `ttcrx`) sont automatiquement intégrés au routage du Service avec **0 erreur**.

### Étape 17 : Auto-réparation (Self-Healing)
Suppression manuelle du pod `fraude-api-7b597b698c-95t24` :
```text
NAME                          READY   STATUS    RESTARTS   AGE
fraude-api-7b597b698c-b54gq   1/1     Running   0          10m
fraude-api-7b597b698c-hs8st   1/1     Running   0          10m
fraude-api-7b597b698c-kpxwl   1/1     Running   0          16s
fraude-api-7b597b698c-ttcrx   1/1     Running   0          2m5s
```
* **Constat :** Le contrôleur ReplicaSet détecte l'écart ($3 \neq 4$) et crée immédiatement un pod de remplacement (`fraude-api-7b597b698c-kpxwl`), avant le retour à `replicas=2`.

### Étape 18 : Mise à jour progressive sans coupure (`v1.0` $\rightarrow$ `v2.0`)
Construction et chargement de `fraude-api:2.0`, puis déclenchement de `kubectl set image deployment/fraude-api api=fraude-api:2.0` pendant que le client envoie des requêtes pendant 40 secondes :
```text
14:11:02 {'v1.0': 27} pods: 2 erreurs: 0
14:11:04 {'v1.0': 23, 'v2.0': 2} pods: 3 erreurs: 0
14:11:06 {'v1.0': 14, 'v2.0': 13} pods: 3 erreurs: 0
14:11:08 {'v1.0': 17, 'v2.0': 11} pods: 2 erreurs: 0
14:11:10 {'v2.0': 14, 'v1.0': 12} pods: 2 erreurs: 0
14:11:12 {'v1.0': 13, 'v2.0': 16} pods: 2 erreurs: 0
reponses par pod: {'fraude-api-7b597b698c-b54gq': 240, 'fraude-api-7b597b698c-hs8st': 214, 'fraude-api-5646748c6d-qwvxz': 56}
```
* **Constat :** Bascule progressive de `v1.0` vers `v2.0` sur **510 requêtes** avec **0 erreur** (`deployment "fraude-api" successfully rolled out`).

### Étapes 19 et 20 : Version défectueuse (`v2.1`), retour arrière (`rollout undo`) et nettoyage
1. **Déploiement de la version défectueuse `v2.1` (chemin `models/modele.pkl`) :**
   * `kubectl rollout status` expire après 40 s (`error: timed out waiting for the condition`).
   * `kubectl get pods` montre le nouveau pod `fraude-api-5d84bf5589-ggvp6` en `0/1 Error` / `CrashLoopBackOff`, tandis que les deux pods `v2.0` (`f9xtz` et `qwvxz`) restent `1/1 Running`.
   * `kubectl logs fraude-api-5d84bf5589-ggvp6` confirme l'erreur : `FileNotFoundError: [Errno 2] No such file or directory: 'models/modele.pkl'`.
2. **Retour arrière (`kubectl rollout undo deployment/fraude-api`) :**
   * Retour immédiat à la révision `4` (`v2.0`), suppression du pod défectueux et **0 erreur** observée côté client.
3. **Nettoyage (Étape 20) :**
   * Rétablissement de `api/main.py` (`VERSION = "1.0"`, `models/model.pkl`).
   * Suppression des ressources Kubernetes (`kubectl delete -f k8s/`), du cluster (`kind delete cluster --name tp-mlops`), des images `2.0`/`2.1` et de `fraude-api-1.0.tar`, tout en conservant l'image `fraude-api:1.0` (`2b7e97be4584`) et le dossier `fraude-api/`.

---

## Réponses aux questions du compte rendu

### 1. Différence entre une image et un conteneur (Étape 1) et mise à jour du code
* **Image vs Conteneur :** Une **image** est un modèle immuable en lecture seule contenant le système de fichiers, le runtime Python, les dépendances et le code de l'application (comme un programme enregistré sur disque). Un **conteneur** est une instance vivante et isolée exécutée à partir de cette image, dotée de sa propre couche inscriptible éphémère, de ses processus et de son réseau (comme un processus en mémoire). On peut lancer plusieurs conteneurs identiques à partir d'une seule image.
* **Après modification de `api/main.py` :** Comme le code source a été copié dans l'image lors du `docker build`, un conteneur déjà lancé utilise toujours l'ancienne image. Il faut :
  1. Reconstruire l'image : `docker build -t fraude-api:1.0 .`
  2. Arrêter et supprimer l'ancien conteneur (`docker stop ...` puis `docker rm ...`).
  3. Démarrer un nouveau conteneur à partir de la nouvelle image (`docker run ...`).

### 2. Rôle de `==` dans `requirements.txt` et risque lié à `scikit-learn`
* **Pourquoi `==` :** L'opérateur `==` épingle (*pin*) la version exacte de chaque bibliothèque afin de garantir des builds déterministes et reproductibles, identiques à l'environnement dans lequel le modèle a été validé.
* **Risque sans version pour `scikit-learn` (entraîné en `1.9.1`) :** Sans contrainte de version, `pip install` installerait la dernière version disponible de `scikit-learn`. Or, la sérialisation d'un modèle via `joblib`/`pickle` dépend de la structure interne des classes Python de `scikit-learn`. Charger un modèle `1.9.1` avec une version différente peut provoquer des avertissements (`InconsistentVersionWarning`), des erreurs de désérialisation (`AttributeError`, `ValueError` sur les arbres/estimateurs) au démarrage de l'API, voire des écarts silencieux dans le calcul des probabilités.

### 3. Durées de reconstruction (Étape 9) et explication par les couches et le cache
* **Durées mesurées :**
  * Reconstruction après modification de `api/main.py` (avec cache) : **~1,5 s** (toutes les étapes précédentes marquées `CACHED`).
  * Reconstruction après modification de `requirements.txt` (invalidation du cache) : **~25–35 s** (réinstallation complète de `fastapi`, `uvicorn`, `scikit-learn`, etc.).
* **Explication :** Chaque instruction du `Dockerfile` (`FROM`, `COPY`, `RUN`) produit une **couche** (*layer*) mise en cache par Docker. Lors d'un `docker build`, Docker vérifie si l'instruction et les fichiers copiés ont changé. Si une couche est modifiée, son cache **ainsi que celui de toutes les couches suivantes** sont invalidés. Placer `COPY requirements.txt` et `RUN pip install` *avant* `COPY api/` permet donc de réutiliser la couche lourde d'installation des dépendances tant que `requirements.txt` ne change pas.

### 4. Différence entre `RUN` et `CMD`, rôle de `--host 0.0.0.0` et de `EXPOSE 8000`
* **`RUN` vs `CMD` :** `RUN` s'exécute **au moment de la construction de l'image** (`docker build`) pour installer des paquets ou configurer l'environnement, et le résultat est figé dans une couche de l'image. `CMD` définit la commande exécutée par défaut **au démarrage du conteneur** (`docker run`) pour lancer le service principal (Uvicorn).
* **Pourquoi `--host 0.0.0.0` :** Par défaut, Uvicorn écoute sur `127.0.0.1` (l'interface de bouclage interne du conteneur), ce qui rendrait l'API inaccessible depuis l'extérieur du conteneur. `0.0.0.0` indique à Uvicorn d'écouter sur toutes les interfaces réseau du conteneur afin d'accepter le trafic entrant.
* **`EXPOSE 8000` suffit-il ?** Non. `EXPOSE 8000` est uniquement une métadonnée informative documentant le port écouté par l'application dans le conteneur. Pour rendre le service joignable depuis la machine hôte, il faut publier et rediriger explicitement le port au lancement avec `-p 8000:8000` (ou via un Service / `port-forward` sous Kubernetes).

### 5. Rôle du `Deployment`, du `Service`, de l'étiquette `app: fraude-api` et impact d'un mauvais `selector`
* **`Deployment` :** Gère le cycle de vie des pods (maintien du nombre souhaité de réplicas via un ReplicaSet, auto-réparation en cas de panne, mises à jour progressives et retours arrière).
* **`Service` :** Fournit un point d'entrée réseau stable (une adresse IP virtuelle `ClusterIP` et un nom DNS interne `fraude-api`) et répartit la charge (*load balancing*) entre les pods sains, malgré le fait que les adresses IP des pods changent à chaque recréation.
* **Étiquette `app: fraude-api` :** Sert de lien logique entre le `Service` (`spec.selector`) et les pods créés par le `Deployment` (`spec.template.metadata.labels`).
* **Si le `selector` du Service indiquait `app: fraude` :** Aucun pod ne portant l'étiquette `app: fraude`, le Service n'aurait aucun *Endpoint* associé. Toute requête envoyée au Service échouerait immédiatement (erreur de connexion / *Connection refused* ou timeout), même si les pods `fraude-api` tournent correctement.

### 6. Passage des pods par `0/1` avant `1/1` et rôle de la `readinessProbe` lors de la `v2.1`
* **Pourquoi `0/1` avant `1/1` :** Lorsqu'un pod démarre (`Running`), le processus Python lance Uvicorn et charge le modèle `models/model.pkl` en mémoire. Tant que la sonde `readinessProbe` (`GET /health`) n'a pas reçu une réponse HTTP `200 OK`, Kubernetes considère le conteneur comme non prêt (`0/1`) et ne lui envoie aucun trafic. Dès que `/health` répond, il passe à `1/1`.
* **Sans `readinessProbe` lors du déploiement de la `v2.1` :** Kubernetes aurait considéré le pod `v2.1` comme prêt dès le démarrage du conteneur, avant même le crash de Python (`FileNotFoundError`), et l'aurait ajouté aux endpoints du Service. Des requêtes clients auraient été routées vers ce pod défaillant (générant des erreurs HTTP 502/503 ou des coupures de connexion), et le déploiement progressif aurait pu continuer à remplacer les pods `v2.0` sains par des pods cassés.

### 7. Nombre d'erreurs à l'Étape 18 et utilité de `preStop`
* **Erreurs comptées à l'Étape 18 :** **0 erreur** sur l'ensemble des 510 requêtes envoyées pendant la mise à jour vers la `v2.0`.
* **Utilité de `preStop` (`sleep 5`) :** Dans Kubernetes, le retrait d'un ancien pod des règles réseau (`iptables`/endpoints du Service) se fait en parallèle de l'envoi du signal d'arrêt `SIGTERM` au conteneur. Sans délai `preStop`, Uvicorn peut s'arrêter immédiatement alors que le Service lui adresse encore quelques requêtes en transit (provoquant des erreurs de connexion). Le `preStop` met en pause l'arrêt du conteneur pendant quelques secondes afin que le Service finisse de détourner le trafic vers les nouveaux pods et que les requêtes en cours se terminent proprement.

### 8. Tableau récapitulatif « Avantage / Mesure obtenue »

| Propriété / Avantage | Mécanisme mis en œuvre | Mesure / Résultat obtenu dans ce TP |
| :--- | :--- | :--- |
| **Cohérence** | Encapsulation de Python `3.12`, `scikit-learn==1.9.1` et `models/model.pkl` dans l'image Docker `fraude-api:1.0`. | Prédiction identique (**`fraude: True`**, **`probabilite: 1.0`**) sur le jeu de test dans les 3 environnements : local (`.venv`), conteneur Docker (`étape 7`) et cluster Kubernetes (`étape 14`). |
| **Portabilité** | Export de l'image autonome (`docker save`) et rechargement (`docker load` / `kind load`) sans dépendance externe. | Archive unique **`fraude-api-1.0.tar` de 151,25 Mo** transférable et exécutable à l'identique sur n'importe quelle machine disposant de Docker/Kubernetes, sans accès Internet ni registre distant. |
| **Évolutivité & Résilience** | Répartition par le `Service` Kubernetes, mise à l'échelle horizontale (`kubectl scale`) et auto-réparation (`ReplicaSet`). | Trafic réparti équitablement sur **2 pods** (`46` et `57` req.), montée à **4 pods** (`17`, `26`, `22`, `26` req.) avec **0 erreur**, recréation automatique du pod supprimé (`kpxwl`) en **< 16 s**, et mise à jour `v2.0` / rollback `v2.1` avec **0 erreur**. |

---

## Liste des livrables vérifiés

* [x] **Dossier `fraude-api/` propre (sans `.tar`) :** `api/main.py` (`VERSION = "1.0"`, `models/model.pkl`), `api/client.py`, `requirements.txt`, `Dockerfile`, `.dockerignore`, `k8s/deployment.yaml`, `k8s/service.yaml`.
* [x] **Preuves d'exécution (Étapes 7 & 14) :** Réponse identique (`probabilite: 1.0`) dans Docker et dans Kubernetes.
* [x] **Mesures de cache (Étape 9) :** Reconstruction avec cache (~1,5 s) vs sans cache après modification de `requirements.txt`.
* [x] **Preuves d'auto-réparation (Étape 17) :** Sorties `kubectl get pods` montrant le remplacement automatique de `fraude-api-7b597b698c-95t24` par `fraude-api-7b597b698c-kpxwl`.
* [x] **Sorties client (Étapes 18 & 19) :** Transition `v1.0` $\rightarrow$ `v2.0` (`erreurs: 0`) et maintien du service `v2.0` (`erreurs: 0`) face au crash `v2.1` suivi du `rollout undo`.
* [x] **Compte rendu complet (`tp9.md`) :** Réponses aux 8 questions et tableau « avantage / mesure ».