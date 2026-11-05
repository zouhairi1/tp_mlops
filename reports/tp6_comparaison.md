| Critere              | Manuel (TP 3/4)    | H2O AutoML                 | FLAML           |
|----------------------|--------------------|----------------------------|-----------------|
| F1 sur le jeu test   | 0.9198             | 0.9237                     | 0.9164          |
| Modele retenu        | foret 600 (prof.20)| Stacked Ensemble           | LightGBM        |
|                      |                    | (BestOfFamily)             |                 |
| Latence mediane      | non mesuree        | 272 a 466 ms               | 7.5 a 11.7 ms   |
| Latence p95          | non mesuree        | 478 a 499 ms               | 26 a 31 ms      |
| Taille du modele     | 33.6 Mo            | 3.8 Mo                     | 44 Ko           |
| Dependances en prod  | Python             | Python + Java              | Python          |
|                      |                    | + serveur H2O              |                 |
| Sortie               | classe             | classe + p0 + p1           | classe          |
| Survie a un          | oui                | non : modele perdu, il     | oui             |
| redemarrage d'H2O    |                    | faut relancer le service   |                 |
| Explicabilite        | bonne : une foret, | faible : meta-modele au-   | bonne : un seul |
|                      | importances des    | dessus de plusieurs GBM,   | modele LightGBM,|
|                      | variables          | GLM, DRF, XRT              | importances     |

Commentaire :
- Les trois F1 sont proches (0.916 a 0.924) : l'ecart de qualite est faible.
- H2O gagne de peu en F1, mais il est environ 60 fois plus lent que FLAML
  (465.9 / 7.5 ms), plus lourd, depend d'un serveur Java a etat (etape 7)
  et son Stacked Ensemble est difficile a expliquer.
- FLAML donne presque le meme F1 avec un modele de 44 Ko, quelques ms de
  latence et aucune dependance externe : c'est le meilleur candidat pour
  autoriser un paiement en temps reel.
- XGBoost n'est pas disponible sous Windows dans H2O-3 : le classement H2O
  ne contient que des GBM, GLM, DRF, XRT et 2 ensembles.
- Le modele manuel est la foret du pipeline DVC (TP 4 : n_estimators 600,
  max_depth 20, models/model.pkl) ; il n'a pas ete servi dans ce TP, sa
  latence n'a donc pas ete mesuree.
