# TP 11 - Projet fraude : modele + API REST + applications web et mobile

## API (dossier api/, port 8000)
    cd api
    uvicorn api.main:app --host 0.0.0.0 --port 8000 --env-file .env
ou dans un conteneur :
    docker build -t fraude-api:tp11 api
    docker run -d --name fraude-tp11 -p 8000:8000 --env-file api/.env fraude-api:tp11
Le fichier api/.env (non commite) contient API_KEY et ORIGINES_WEB : les pages web
autorisees a appeler l'API, separees par des virgules (8081 Expo, 8082 Flutter web) :
    API_KEY=cle-app-mobile-tp11
    ORIGINES_WEB=http://localhost:8081,http://localhost:8082
Apres toute modification de .env : redemarrer l'API. Verification : python api/verifier_cors.py

## Applications web (depuis ce dossier)
Flask (modele dans le site) : flask --app web_flask/app run --port 5000
Django (appelle l'API)      : cd web_django ; python manage.py migrate
                              python manage.py runserver 8085
Historique Django           : http://localhost:8085/admin/ (python manage.py createsuperuser)
(le TP utilise 8080 ; ce port est pris par Airflow sur notre poste, d'ou 8085)

## Application mobile
Parcours choisi : React Native (app_mobile/)
Adresse et cle de l'API : app_mobile/src/config.js
Lancer : cd app_mobile ; npm install ; npm run web   (port 8081, ou npx expo start + Expo Go)
Tester sans ecran : node essai.mjs (API lancee, et python muet.py pour le cas 5)

## Contrat
POST /v1/predict, en-tete X-API-Key
envoi   : {montant, anciennete, freq_24h, nuit}
reponse : {fraude, probabilite, version_modele, id_requete}
Test    : Mme Benali (1800, 30, 4, 1) -> probabilite 1.0 avec notre modele (0.8899 dans le TP)

## Ports
8000 API   5000 Flask   8085 Django   8081 Expo web   8082 Flutter web   8998 serveur muet
