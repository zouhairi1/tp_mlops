# TP 11 - Bilan

Parcours mobile : React Native (Expo)          Appareil : navigateur du poste (port 8081)

## Contrat (etape 3)

| Champ envoye | Type   | Bornes          |
|--------------|--------|-----------------|
| montant      | float  | > 0, <= 1000000 |
| anciennete   | int    | 0 a 600 (mois)  |
| freq_24h     | int    | 0 a 500         |
| nuit         | int    | 0 ou 1          |

| Champ renvoye  | Type  |
|----------------|-------|
| fraude         | bool  |
| probabilite    | float |
| version_modele | str   |
| id_requete     | str   |

Codes : 200 prediction, 401 cle absente ou fausse, 422 donnees refusees, 429 plus de 60 appels par minute.
Adresse du poste (wifi) : http://10.22.60.76:8000 (change selon le reseau)

## Flask et Django (etapes 4 a 9)

| Test         | Flask v1                         | Flask v2                     | Django                                                   |
|--------------|----------------------------------|------------------------------|----------------------------------------------------------|
| Mme Benali   | Fraude probable, 1.0             | Fraude probable, 1.0         | Fraude probable, 1,0, ref. 9175329c                      |
| montant = -5 | "Transaction normale", 0.065 (!) | Valeur hors bornes : montant | refuse par le formulaire, API non appelee                |
| API arretee  | (sans objet)                     | (sans objet)                 | Service de prediction indisponible, reessayez plus tard. |

## Plan de tests (etape 17)

| # | Test                | Message attendu                         | Obtenu                                      | Capture (captures/)                              |
|---|---------------------|-----------------------------------------|---------------------------------------------|--------------------------------------------------|
| 1 | Mme Benali          | verdict, probabilite, version, reference | Fraude probable, 1, 1.0.0, 04bb57cc        | mobile_test1_benali.png                          |
| 2 | montant = -5        | Donnees saisies invalides.              | identique                                   | mobile_test2_moins5.png                          |
| 3 | mauvaise cle        | Application non autorisee.              | identique                                   | mobile_test3_mauvaise_cle.png                    |
| 4 | conteneur arrete    | Pas de connexion / Service indisponible | identique (mobile et Django)                | mobile_test4_conteneur_arrete.png, test4_django.png |
| 5 | API muette          | Le service ne repond pas, reessayez.    | identique, apres 8,4 s, bouton desactive    | mobile_test5_api_muette.png                      |
| 6 | sans CORS (web)     | Pas de connexion au service.            | identique, "blocked by CORS policy" en console | mobile_test6_sans_cors.png                    |
| 7 | Django, montant -5  | refuse, aucune ligne dans le journal    | identique (0 ligne avant, 0 apres)          | test7_django_moins5.png                          |
| 8 | mode avion (tel.)   | Pas de connexion au service.            | NON JOUE : demande un telephone (Expo Go)   | -                                                |

## Trace (etape 16)

Reference application : 04bb57cc     Reference Django : 5457e159
Lignes du journal du conteneur :
    prediction id=04bb57cc version=1.0.0 proba=1.0000 duree_ms=180.0
    prediction id=5457e159 version=1.0.0 proba=1.0000 duree_ms=75.7
