# TP 10 - Bilan

Poste : Windows 11, Python 3.11.9, FastAPI 0.141.1, uvicorn 0.53.0, scikit-learn 1.9.1.
Modele : `models/model.pkl` (foret 300 arbres, profondeur 12) ; il donne P = 1.0 pour Mme Benali
(0,8899 dans le TP : nos donnees different, voir TP 8).

## Mesures (etapes 6 et 7)

| Mesure                          | req/s | mediane  | p95       |
|---------------------------------|-------|----------|-----------|
| Modele charge une seule fois    | 24    | 40.7 ms  | 54.3 ms   |
| Modele recharge a chaque appel  | 7     | 145.4 ms | 167.4 ms  |
| 1 processus, 20 clients         | 33    | 606.8 ms | 816.3 ms  |
| 2 processus, 20 clients         | 24    | 744.4 ms | 1617.4 ms |

- Recharger le modele a chaque requete multiplie la latence par 3,6.
- Sous Windows, `--workers 2` n'ameliore pas le debit : uvicorn lance bien 2 processus, mais le
  systeme ne repartit pas les connexions entre eux (sous Linux, le TP mesure x3).
- Piege rencontre : avec `localhost`, chaque requete prenait 2 s (Windows essaie d'abord IPv6 `::1`,
  uvicorn n'ecoute qu'en IPv4). Mesures faites avec `127.0.0.1` (8 ms contre 2 040 ms).

## Securite (etapes 9 a 16)

| Pratique            | Attaque              | Brouillon                              | Version securisee                    |
|---------------------|----------------------|----------------------------------------|--------------------------------------|
| 1 HTTPS             | espion               | cle `admin` et dossier lus en clair    | octets chiffres, cle vue 0 fois      |
| 2 Cle d'API         | dictionnaire         | cle trouvee en 11 essais (`admin`)     | 14 essais, 14 refus (401)            |
| 3 Secrets           | docker history       | `ENV API_KEY=k3y-ex3mple-2026` visible | aucune ligne, `printenv` vide        |
| 4 Validation        | entrees piegees      | 3 predictions absurdes + 3 erreurs 500 | 6 refus 422                          |
| 5 Limite de debit   | 100 requetes         | 100 acceptees (200)                    | 60 acceptees, 40 refusees (429)      |
| 6 Erreurs discretes | montant = abc        | 500 + trace de 5 160 caracteres        | 422 de 151 caracteres                |
| 7 Sans privileges   | touch dans models/   | root : faux modele depose              | app : Permission denied              |
| 8 Journal           | lecture des logs     | cle et dossier client ecrits           | id, version, proba, duree ; 0 cle    |

Apres correction de la faille 6 du brouillon (`debug=False`), l'erreur ne renvoie plus que
« Internal Server Error » (21 caracteres) ; le detail reste dans le journal du serveur.
