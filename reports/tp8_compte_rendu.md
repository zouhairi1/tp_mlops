# TP 8 — Appliquer des techniques XAI — Compte rendu

Environnement : Windows 11, Python 3.11.9, branche Git `tp7`.

Modèle expliqué : `models/model.pkl`, forêt aléatoire 300 arbres, profondeur 12
(F1 = 0.9223 sur notre jeu de test, contre 0.8636 dans le TP). Notre `transactions.csv` diffère
de celui du TP (comme aux TP 6 et 7) : les valeurs numériques diffèrent, on compare donc surtout
les tendances (ordre des variables, signes, formes des courbes).

## Installation

```powershell
pip install shap lime interpret fairlearn matplotlib
python -c "import shap, lime, interpret, fairlearn; print(shap.__version__)"
```

RÉSULTAT OBTENU

```
0.51.0
```

Versions installées dans `tp-mlops\.venv` : shap 0.51.0, interpret 0.7.8, fairlearn 0.15.0,
numpy 2.4.6, scikit-learn 1.9.1. Le TP indique shap 0.54.1 ; pip a retenu la version 0.51.0,
compatible avec notre environnement.

Orange (partie B) est installé comme application dans
`C:\Users\DELL\AppData\Local\Programs\Orange` et non dans `$HOME\orange-env` : l'add-on
Explain s'installe par le menu d'Orange (Options > Add-ons > Explain), comme le TP le prévoit.

## Partie A — Bibliothèques Python

### Étape 1 — Le dossier de Mme Benali et l'importance globale

Module commun `src/xai_commun.py` (modèle, données, découpage 75/25 `random_state=42`, dossier
de Mme Benali : 1 800 MAD, 30 mois d'ancienneté, 4 transactions en 24 h, de nuit) et script
`src/xai_importance.py`.

RÉSULTAT OBTENU

```
P(fraude) Mme Benali : 1.0
            MDI (foret)  permutation  ecart-type
montant           0.537        0.250       0.013
anciennete        0.230        0.103       0.007
freq_24h          0.151        0.095       0.004
nuit              0.082        0.052       0.007
```

Comparaison avec le TP (P = 0.8899 ; permutation : montant 0.591, freq_24h 0.265,
anciennete 0.263, nuit 0.193) :
- notre forêt est certaine que le paiement de Mme Benali est une fraude (P = 1.0) ;
- `montant` reste nettement la variable la plus importante, avec les deux méthodes ;
- `nuit` est la dernière avec les deux méthodes ; `anciennete` et `freq_24h` sont proches
  (comme dans le TP, où elles étaient presque à égalité) ;
- le MDI donne plus de poids à `montant` (0.537) que la permutation n'en donne en
  proportion : le MDI favorise les variables continues à nombreux seuils possibles, alors
  que `nuit` (0/1) n'offre qu'un seul seuil. La permutation mesure la perte réelle de F1 sur le
  jeu de test quand on brouille la variable.

### Étape 2 — PDP et ICE : la forme de l'effet

Script `src/xai_pdp.py` (colonnes converties en réels, car le PDP refuse les entiers).

RÉSULTAT OBTENU

```
montant     PDP de 0.086 a 0.969
anciennete  PDP de 0.281 a 0.801
```

`reports/pdp_ice.png` : une courbe moyenne en pointillés (PDP) et 60 courbes individuelles (ICE)
par variable.

Lecture :
- **montant** : même forme que dans le TP (le risque augmente avec le montant), mais beaucoup
  plus marquée : la PDP passe de 0.086 à 0.969 (0.004 à 0.447 dans le TP). La montée est forte
  entre 100 et 1 000 MAD, puis la courbe plafonne vers 0.95 au-delà de 1 500 MAD. Les courbes
  ICE montrent un saut brutal de 0 à 1 pour la plupart des transactions, à un seuil différent
  selon les autres variables : l'effet moyen cache des comportements très différents.
- **anciennete** : **sens inverse du TP**. Dans le TP, le risque baisse avec l'ancienneté
  (0.239 → 0.033) ; sur nos données, il **augmente** (0.281 → 0.801, avec des sauts vers
  45-50 mois et 90 mois). C'est une propriété de notre `transactions.csv`, pas une erreur du
  script ; elle aura des conséquences aux étapes 6 (contrefactuel sur l'ancienneté) et 9
  (contrainte de monotonie décroissante sur l'ancienneté).
- Les courbes ICE très dispersées pour `anciennete` (certaines plates à 0, d'autres à 1)
  indiquent de fortes interactions avec les autres variables : la PDP moyenne seule ne suffit pas.

### Étape 3 — SHAP local : pourquoi ce paiement a été bloqué

Script `src/xai_local.py` (TreeExplainer, classe 1 = fraude) et `reports/shap_benali.png`
(waterfall).

RÉSULTAT OBTENU

```
moyenne du modele : 0.5527
montant     +0.3280
nuit        +0.1600
anciennete  -0.0632
freq_24h    +0.0225
somme             : 1.0
prediction        : 1.0
```

Propriété d'efficacité vérifiée : 0.5527 + 0.3280 + 0.1600 − 0.0632 + 0.0225 = 1.0 = prédiction.

Comparaison avec le TP (moyenne 0.1153 ; nuit +0.3677, montant +0.3555, anciennete +0.0798,
freq_24h −0.0284) :
- la moyenne du modèle est 0.5527 au lieu de 0.1153 : notre jeu contient environ 55 % de
  fraudes (11,4 % dans le TP), la valeur de base reflète ce taux ;
- les deux causes principales sont les mêmes que dans le cours : **le montant et l'heure de
  nuit**, mais l'ordre est inversé (montant d'abord chez nous) ;
- l'ancienneté de 30 mois **diminue** le risque chez nous (−0.06), alors qu'elle l'augmentait
  dans le TP : cohérent avec la PDP de l'étape 2 (sur nos données, le risque monte avec
  l'ancienneté, donc 30 mois est une ancienneté plutôt « rassurante ») ;
- freq_24h a un effet négligeable dans les deux cas.

Phrase pour la cliente (une ligne, sans jargon) :

> « Votre paiement de 1 800 MAD a été suspendu pour vérification surtout parce que son montant
> est élevé et qu'il a été effectué de nuit. »

(On évite « par rapport à vos habitudes » : le modèle ne connaît pas l'historique de la cliente,
seulement ces quatre variables ; l'explication ne doit pas affirmer plus que ce que le modèle
utilise.)

Comparaison avec le cours (diapositive 26) : même message, deux raisons simples (nuit et
montant) ; on ne cite que les causes principales, ni probabilité ni chiffres SHAP.

### Étape 4 — SHAP global et dépendance

Script `src/xai_global.py` : 400 explications SHAP sur le jeu de test (classe fraude),
`reports/shap_global.png` (beeswarm) et `reports/shap_montant.png` (dépendance du montant,
couleur = nuit).

RÉSULTAT OBTENU

```
montant       0.2568
anciennete    0.1471
freq_24h      0.1145
nuit          0.0815
graphiques ecrits
```

Comparaison avec le TP (montant 0.1155, anciennete 0.0578, nuit 0.0572, freq_24h 0.0555) :
`montant` est en tête dans les deux cas, `anciennete` deuxième dans les deux cas. Nos valeurs
sont plus grandes (environ ×2), car notre modèle a des probabilités plus étalées (base 0.55,
prédictions de 0 à 1).

Lecture du beeswarm (`shap_global.png`) :
- **montant** : montants faibles (bleu) → contributions négatives jusqu'à −0.6 ; montants élevés
  (rouge) → positives jusqu'à +0.6. Effet le plus large.
- **anciennete** : valeurs élevées (rouge) à droite → une ancienneté élevée **augmente** le
  risque sur nos données (inverse du cours, cohérent avec l'étape 2).
- **freq_24h** : beaucoup de transactions en 24 h (rouge) → risque plus élevé.
- **nuit** : deux paquets nets, jour (bleu) ≈ −0.05, nuit (rouge) de +0.1 à +0.45.

Lecture de la dépendance (`shap_montant.png`) : la contribution du montant croît régulièrement
avec le log du montant ; elle **passe de négative à positive vers 400-500 MAD** (vers 1 000 MAD
dans le cours) et atteint environ +0.4 à +0.6 au-delà de 2 000 MAD. Les points rouges (nuit)
sont mélangés aux bleus : pas d'interaction forte visible entre montant et nuit.

### Étape 5 — LIME et la stabilité de l'explication

Script `src/xai_lime.py` : même dossier, 5 graines, voisinages de 500 et 2 000 points.
(L'avertissement « X does not have valid feature names » vient de LIME, qui passe un tableau
numpy à la forêt ; il est sans effet sur le résultat.)

RÉSULTAT OBTENU

```
regles : ['montant > 1007.36', 'nuit > 0.00', '29.00 < anciennete <= 60.00', '3.00 < freq_24h <= 4.00']
--- 500 voisins      montant    nuit   anciennete  freq_24h
graine 0         +0.500   +0.331   -0.052     -0.016
graine 1         +0.511   +0.256   -0.049     +0.002
graine 2         +0.508   +0.310   -0.050     -0.023
graine 3         +0.524   +0.326   -0.111     +0.025
graine 4         +0.460   +0.232   -0.051     -0.002
--- 2000 voisins      montant    nuit   anciennete  freq_24h
graine 0         +0.523   +0.311   -0.096     +0.000
graine 1         +0.523   +0.274   -0.076     -0.049
graine 2         +0.514   +0.297   -0.084     +0.016
graine 3         +0.510   +0.292   -0.068     -0.003
graine 4         +0.506   +0.297   -0.081     -0.029
```

Tableau de stabilité :

| Variable | 500 voisins | 2 000 voisins | Signe stable ? |
|---|---|---|---|
| montant | +0.460 à +0.524 | +0.506 à +0.523 | oui, toujours positif |
| nuit | +0.232 à +0.331 | +0.274 à +0.311 | oui, toujours positif |
| anciennete | −0.111 à −0.049 | −0.096 à −0.068 | oui, toujours négatif |
| freq_24h | −0.023 à +0.025 | −0.049 à +0.016 | **non, change de signe** |

Ce qu'il faut voir :
- les règles sont les mêmes que dans le TP (`montant > 1007.36`, `nuit > 0.00`, ...) ;
- **montant et nuit restent stables** (même signe, même ordre de grandeur) pour toutes les
  graines et les deux tailles de voisinage ;
- **freq_24h change de signe selon la graine**, avec 500 comme avec 2 000 voisins : sa
  contribution est du bruit ;
- contrairement au TP, l'ancienneté est stable chez nous (toujours négative) ;
- passer de 500 à 2 000 voisins resserre les plages (ex. montant : écart 0.064 → 0.017), sans
  rendre freq_24h fiable.

On ne communique à la cliente que ce qui est stable : le montant et l'heure de nuit.
LIME (montant +0.51, nuit +0.30) et SHAP (montant +0.33, nuit +0.16) désignent les mêmes deux
causes, dans le même ordre.

### Étape 6 — Contrefactuels : qu'aurait-il fallu ?

Script `src/contrefactuel.py` : on change une seule variable du dossier jusqu'à passer sous
P = 0.5.

RÉSULTAT OBTENU

```
situation reelle       : P = 1.0
meme paiement de jour  : P = 0.985
montant <= 210 MAD     : P = 0.472
```

Aucune ligne « anciennete >= ... » : entre 30 et 120 mois, aucune ancienneté ne fait passer la
probabilité sous 0.5. C'est cohérent avec l'étape 2 : sur nos données, le risque **augmente** avec
l'ancienneté, donc l'augmenter ne peut pas faire baisser le risque.

Comparaison avec le TP (réelle 0.89 ; de jour 0.098 ; montant ≤ 530 MAD : 0.415 ;
ancienneté ≥ 92 mois : 0.397) :

| Contrefactuel | TP | Nous | Actionnable par la cliente ? |
|---|---|---|---|
| Même paiement de jour | 0.098 → accepté | 0.985 → **toujours bloqué** | oui (payer de jour), mais insuffisant chez nous |
| Baisser le montant | ≤ 530 MAD | **≤ 210 MAD** | oui : fractionner ou réduire le paiement |
| Augmenter l'ancienneté | ≥ 92 mois | **aucune valeur** | non : la cliente ne peut pas vieillir son compte |

Notre modèle est sûr à 100 % que ce paiement est frauduleux : il faut un changement beaucoup plus
fort que dans le TP (montant divisé par plus de 8). Le seul contrefactuel actionnable et suffisant
est le montant ; « payer de jour » est actionnable mais ne suffit pas seul ; l'ancienneté n'est ni
actionnable ni efficace ici.

### Étape 7 — Démasquer une fuite de données

Script `src/fuite.py` : ajout d'une colonne `statut_enquete` (résultat de l'enquête de la banque,
égal à la vraie étiquette dans 97 % des cas, connu seulement **après** la décision), nouvel
entraînement, importance par permutation. Le modèle « tricheur » et ses données sont écrits dans
`models/model_fuite.pkl` et `data/transactions_fuite.csv` (réutilisés à l'étape 14).

RÉSULTAT OBTENU

```
F1 avec la colonne : 0.9857
statut_enquete    0.238
montant           0.112
anciennete        0.031
freq_24h          0.018
nuit              0.007
modele et donnees avec fuite ecrits
```

Comparaison avec le TP (F1 0.9323 ; statut_enquete 0.754, montant 0.285) : même diagnostic.
- Le F1 passe de 0.9223 (modèle normal) à **0.9857** : un gain aussi brutal, sans nouvelle
  donnée métier, doit éveiller le soupçon.
- L'importance par permutation **dénonce la colonne** : `statut_enquete` est en tête (0.238),
  plus de deux fois `montant` (0.112) ; les autres variables s'effondrent (nuit 0.007).
- `statut_enquete` n'existe pas au moment du paiement : ce modèle est inutilisable en production,
  il « lit la réponse ». L'explication globale a révélé la fuite là où la seule métrique de
  performance la faisait passer pour un progrès.

Part de `statut_enquete` dans l'importance totale :
0.238 / (0.238 + 0.112 + 0.031 + 0.018 + 0.007) = 0.238 / 0.406 ≈ **59 %** (utile pour le
garde-fou 2 de l'étape 14 et la question 8).

### Étape 8 — Modèles lisibles : logistique et arbre

Script `src/lisibles.py`.

RÉSULTAT OBTENU

```
logistique, montant brut F1 = 0.9056
logistique, log(montant) F1 = 0.9253
coefficients standardises : {'anciennete': 2.72, 'freq_24h': 2.72, 'nuit': 2.23, 'log_montant': 4.92}
cote x 1.082 par mois d'anciennete ; x 4.68 par transaction en 24 h
arbre profondeur 2   :   4 feuilles, F1 = 0.8156
arbre profondeur 3   :   8 feuilles, F1 = 0.8363
arbre profondeur 4   :  16 feuilles, F1 = 0.8652
arbre profondeur 6   :  58 feuilles, F1 = 0.9005
arbre profondeur None: 423 feuilles, F1 = 0.8908
|--- montant <= 408.0
|   |--- nuit <= 0.5
|   |   |--- anciennete <= 67.5  -> class: 0
|   |   |--- anciennete >  67.5  -> class: 0
|   |--- nuit >  0.5
|   |   |--- anciennete <= 50.5  -> class: 0
|   |   |--- anciennete >  50.5  -> class: 1
|--- montant >  408.0
|   |--- anciennete <= 32.5
|   |   |--- montant <= 846.7    -> class: 0
|   |   |--- montant >  846.7    -> class: 1
|   |--- anciennete >  32.5
|   |   |--- montant <= 620.2    -> class: 1
|   |   |--- montant >  620.2    -> class: 1
Mme Benali : feuille 11 | P = 0.761
foret     : F1 = 0.9223
```

Ce que coûte la lisibilité :

| Modèle | TP | Nous |
|---|---|---|
| Logistique, montant brut | 0.7407 | 0.9056 |
| Logistique, log(montant) | 0.8593 | **0.9253** |
| Arbre profondeur 3 (8 feuilles) | 0.5737 | 0.8363 |
| Arbre profondeur 6 | 0.7510 | 0.9005 |
| Arbre sans limite | 0.7556 (206 feuilles) | 0.8908 (423 feuilles) |
| Forêt (300 arbres) | 0.8636 | 0.9223 |

- Une seule variable bien construite, **log(montant)**, fait gagner 0.02 de F1 à la logistique
  (0.0186 ; +0.12 dans le TP) : le montant agit par ordre de grandeur.
- Sur nos données, la **logistique avec log(montant) dépasse même la forêt** (0.9253 contre
  0.9223) : ici, la lisibilité ne coûte rien.
- L'arbre lisible (profondeur 3) perd 0.09 de F1 ; l'arbre sans limite (423 feuilles) est moins
  bon que celui de profondeur 6 (sur-apprentissage) et n'est plus lisible.
- Coefficients : log_montant est le plus fort (4.92) comme dans le TP. **L'ancienneté a un
  coefficient positif** (+2.72 ; −2.58 dans le TP) : chaque mois d'ancienneté multiplie la cote
  de fraude par 1.082 (par 0.928 dans le TP). Même conclusion qu'aux étapes 2 à 6 : sur nos
  données, le risque monte avec l'ancienneté. Chaque transaction de plus en 24 h multiplie la
  cote par 4.68 (4.76 dans le TP).

L'arbre de profondeur 3 en trois règles « SI ... ALORS fraude » :

1. SI montant ≤ 408 MAD ET paiement de nuit ET ancienneté > 50,5 mois ALORS fraude.
2. SI montant > 408 MAD ET ancienneté ≤ 32,5 mois ET montant > 846,7 MAD ALORS fraude.
3. SI montant > 408 MAD ET ancienneté > 32,5 mois ALORS fraude (quel que soit le montant :
   les deux feuilles sous ce nœud prédisent toutes deux la classe 1).

Dans tous les autres cas : légitime.

Chemin de Mme Benali (1 800 MAD, nuit, 30 mois, 4 transactions) :
montant 1 800 > 408 → ancienneté 30 ≤ 32,5 → montant 1 800 > 846,7 → **feuille 11, classe
fraude, P = 0.761** (règle 2). La nuit n'intervient pas dans son chemin : avec un montant
supérieur à 408 MAD, l'arbre ne teste plus l'heure. (Dans le TP : feuille 13, P = 0.983.)

### Étape 9 — EBM, contraintes de monotonie, modèle de substitution

Script `src/ebm_monotonie.py` et `reports/monotonie.png`.

RÉSULTAT OBTENU

```
EBM            F1 = 0.9213
Mme Benali     : {'montant': 6.62, 'anciennete': -2.25, 'freq_24h': -0.2, 'nuit': 4.63} + constante 1.0 -> P = 1.0
boosting sans contrainte  F1 = 0.9139
boosting avec contrainte  F1 = 0.8530
substitut prof. 3 : accord 83.9%, accord sur les fraudes de la foret 83.3%
substitut prof. 5 : accord 89.6%, accord sur les fraudes de la foret 88.7%
```

**1. EBM.** F1 = 0.9213, presque celui de la forêt (0.9223) avec un modèle dont chaque variable
est une courbe lisible (TP : 0.8538 contre 0.8636). Vérification à la main de l'explication
(log-cote) :

1.0 + 6.62 − 2.25 − 0.20 + 4.63 = **9.80**, et 1 / (1 + e^−9.80) = **0.99994 ≈ 1.0**.

L'explication de l'EBM est exacte : la somme des scores redonne la prédiction. Même diagnostic
que SHAP : montant (+6.62) et nuit (+4.63) poussent vers la fraude, l'ancienneté de 30 mois la
fait baisser (−2.25).

**2. Contraintes de monotonie** (montant +, ancienneté −, freq +, nuit +, valeurs du TP).
Dans le TP, la contrainte coûte peu (0.8390 → 0.8527, elle améliore même le F1) et ne fait que
lisser la courbe. **Chez nous, elle fait chuter le F1 de 0.9139 à 0.8530** et la courbe « avec
contrainte » de `monotonie.png` est **plate** (≈ 0.55 quel que soit l'âge du compte) :
- sans contrainte, le risque moyen monte de 0.29 (6 mois) à 0.81 (110 mois) ;
- la contrainte impose que le risque ne puisse **que baisser** avec l'ancienneté, ce qui
  contredit nos données ; le seul compromis possible pour le modèle est d'ignorer
  complètement l'ancienneté.

Leçon : une contrainte de monotonie est une connaissance métier imposée au modèle ; elle doit
être vérifiée sur les données. Si le métier affirme « plus le compte est ancien, moins le
risque est élevé » et que les données disent l'inverse, il faut d'abord comprendre pourquoi
(données, définition de la variable) avant de contraindre.

**3. Modèle de substitution.** Un arbre court entraîné à imiter les prédictions de la forêt :
83.9 % d'accord (profondeur 3), 89.6 % (profondeur 5).
Dans le TP, 92 % d'accord global cachaient seulement 57 % d'accord sur les fraudes : avec
11,4 % de fraudes, un substitut qui dit presque toujours « légitime » est d'accord avec la forêt
sur la grande majorité des transactions (les légitimes), tout en ratant les fraudes, qui sont la
seule chose qui compte. L'accord global est dominé par la classe majoritaire.
Chez nous, les deux accords sont proches (83.9 % / 83.3 %), car les classes sont équilibrées
(≈ 55 % de fraudes) : l'accord global ne masque rien. Il faut toujours mesurer l'accord sur la
classe d'intérêt, pas seulement l'accord global.

### Étape 10 — Mesurer l'équité avec Fairlearn

Script `src/equite.py` : un groupe A/B **fictif** est attribué aux transactions de test (B plus
fréquent chez les clients récents, ancienneté < 24 mois). Le modèle ne voit jamais le groupe.

RÉSULTAT OBTENU

```
        taux_alerte  fausses_alertes  rappel
groupe
A            0.5913           0.1114  0.9281
B            0.5146           0.0955  0.9244
taux reel de fraude : {'A': 0.5876, 'B': 0.5056}
ecart entre groupes : {'taux_alerte': 0.0767, 'fausses_alertes': 0.016, 'rappel': 0.0037}
```

Tableau d'équité par groupe :

| Groupe | Taux d'alerte | Fausses alertes (honnêtes alertés) | Rappel | Taux réel de fraude |
|---|---|---|---|---|
| A | 59,1 % | **11,1 %** | 92,8 % | 58,8 % |
| B | 51,5 % | **9,6 %** | 92,4 % | 50,6 % |
| Écart | 7,7 pts | 1,6 pt | 0,4 pt | — |

Comparaison avec le TP (fausses alertes A 1,08 %, B 2,13 % : le groupe B en subit deux fois
plus) : **sur nos données, l'écart est inversé et beaucoup plus faible** : les clients honnêtes
du groupe **A** subissent 1,17 fois plus de fausses alertes que ceux du groupe B (11,1 % contre
9,6 %).

Explication : le modèle ne voit pas le groupe, mais il voit l'ancienneté, qui est liée au groupe
(B = surtout des clients récents). L'ancienneté joue le rôle de **variable proxy**. Dans le TP,
le risque baisse avec l'ancienneté, donc les clients récents (B) sont plus soupçonnés ; sur nos
données, le risque **monte** avec l'ancienneté, donc ce sont les clients anciens (plutôt A) qui
sont plus soupçonnés. Le rappel est quasiment identique (92,8 % / 92,4 %) : les fraudes sont
aussi bien détectées dans les deux groupes ; l'inégalité porte sur les honnêtes clients.

Le taux d'alerte suit le taux réel de fraude (59 % / 51 %) : la différence de taux d'alerte
n'est donc pas, à elle seule, une injustice ; la métrique pertinente ici est l'écart de fausses
alertes (égalité des taux de faux positifs), puisque c'est le préjudice subi par un client
honnête.

### Étape 11 — Journaliser les explications et rédiger la fiche modèle

`MODEL_CARD.md` : même structure que le TP, mais avec **nos** valeurs (le TP la préremplit avec
les siennes : F1 0.8636, 11,4 % de fraudes, fausses alertes A 1,08 % / B 2,13 %, qui seraient
fausses pour notre modèle). Valeurs reportées : 5 000 lignes, 55,4 % de fraudes ; F1 0.9223,
précision 0.9177, rappel 0.9269 ; fausses alertes A 11,1 % / B 9,6 % ; logistique +
log(montant) 0.9253 ; EBM 0.9213.

Rubrique « Limites connues » complétée :
- le risque prédit augmente avec l'ancienneté (sens inverse de l'intuition métier) ; une
  contrainte de monotonie décroissante fait chuter le F1 à 0.8530 ;
- l'ancienneté est une variable proxy du groupe (écart de fausses alertes de 1,6 point) ;
- la contribution de freq_24h n'est pas stable (LIME) : ne pas la communiquer au client ;
- modèle très confiant (P = 1.0 pour Mme Benali) : seul un montant ≤ 210 MAD fait passer sous
  0,5 ; payer de jour ne suffit pas ;
- 4 variables seulement : pas d'historique client, ni de lieu ni de commerçant ;
- une colonne connue après coup (`statut_enquete`) ferait monter le F1 à 0.9857 : à exclure.

Journalisation (`src/journaliser.py`, serveur MLflow démarré depuis `tp-mlops`) ; écart de
fausses alertes journalisé avec notre valeur (0.016 au lieu de 0.0105).

RÉSULTAT OBTENU

```
Experiment with name 'tp8-explicabilite' does not exist. Creating a new experiment.
View run xai-foret-v1 at: http://127.0.0.1:5000/#/experiments/5/runs/e2c43e6cd10e49869200a79b8432b9bc
explications et fiche modele journalisees
```

Contenu du run `xai-foret-v1` (vérifié dans MLflow) :
- artefacts : `MODEL_CARD.md` et `explications/` (5 images : monotonie, pdp_ice, shap_benali,
  shap_global, shap_montant) ;
- métriques : `f1` = 0.9223, `ecart_fausses_alertes` = 0.016 (l'équité devient une métrique
  suivie comme la performance) ;
- tag : `revue` = « a valider par le metier ».

## Partie B — Outils des TP 5 à 7

### Étape 12 — Orange : les mêmes explications sans code

_À compléter._

### Étape 13 — H2O : expliquer le modèle de la plateforme AutoML

_À compléter._

### Étape 14 — Prefect : un garde-fou d'explicabilité automatique

_À compléter._

### Étape 15 — Synthèse : le même dossier, cinq outils

_À compléter._

## Questions du compte rendu

_À compléter en fin de TP._
