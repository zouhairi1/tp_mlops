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

```
git add src MODEL_CARD.md reports
git commit -m 'xai: explications et fiche modele'
[tp7 40b6c29] xai: explications et fiche modele
 39 files changed, 2162 insertions(+)
```

Le commit contient les scripts `src/` (dont les 11 scripts du TP 8), `MODEL_CARD.md` et
`reports/` (images, journaux et comptes rendus des TP 6 à 8). Il contient aussi
`src/__pycache__/xai_commun.cpython-311.pyc`, fichier généré par Python qui n'a pas sa place
dans Git (à exclure avec un `.gitignore` contenant `__pycache__/`).

## Partie B — Outils des TP 5 à 7

### Étape 12 — Orange : les mêmes explications sans code

Fichier `data/benali.csv` (une ligne : `montant,anciennete,freq_24h,nuit` / `1800.0,30,4,1`).
Add-on Explain installé par Options > Add-ons. Workflow construit à partir de celui du TP 5 et
enregistré dans `workflows/explication-tp8.ows` : File (transactions.csv) → Data Sampler (75 %)
→ Random Forest → Feature Importance, Explain Model, ICE ; Explain Prediction avec Model
(Random Forest), Background Data (Data Sample) et Data (second File sur `benali.csv`).

Correction : Feature Importance, Explain Model et ICE recevaient la **Data Sample**
(apprentissage) au lieu de la **Remaining Data** (test) demandée par le TP (point 4) ; les trois
liens ont été rebranchés sur Remaining Data → Data dans `explication-tp8.ows`.

Valeurs obtenues avec la bibliothèque Orange 3.40 et l'add-on Explain (mêmes fonctions que les
widgets : `compute_shap_values` d'Explain Prediction, `permutation_feature_importance` de
Feature Importance), avec les réglages du workflow : Data Sampler 75 % stratifié et réplicable,
Random Forest 100 arbres réplicable, classe cible 1. Les valeurs affichées par les widgets
peuvent différer de quelques centièmes (tirage du Data Sampler, échantillonnage SHAP).

RÉSULTAT OBTENU

```
Explain Prediction (Mme Benali) : prediction 1.0 ; valeur de base 0.58
  montant      +0.330
  nuit=0       +0.089
  nuit=1       +0.084     (total nuit +0.173)
  anciennete   -0.065
  freq_24h     -0.019
  somme base + contributions = 1.0
Feature Importance (baisse d'AUC, 5 permutations, sur Remaining Data) :
montant       0.302
anciennete    0.108
freq_24h      0.085
nuit          0.065
```

Comparaison avec le TP (prédiction 0.91, base 0.11 ; montant +0.38, nuit=0 +0.18 et nuit=1
+0.17 ; Feature Importance montant 0.275 > nuit 0.094 > freq_24h 0.083 > anciennete 0.058) :
- même diagnostic sans code : **montant** d'abord, puis **nuit** (+0.17 au total) ;
- Orange traite `nuit` comme une variable catégorielle : elle devient deux colonnes (nuit=0,
  nuit=1) et sa contribution est partagée entre elles (+0.089 et +0.084) ; il faut les additionner
  pour comparer avec SHAP en Python (nuit +0.16) ;
- ce n'est pas le même modèle qu'en partie A (100 arbres, autre découpage) : base 0.58 au lieu
  de 0.5527, mais montant +0.330 contre +0.328 et ancienneté −0.065 contre −0.063 : quasiment
  les mêmes valeurs ;
- Feature Importance : même classement que la permutation de l'étape 1 (montant > anciennete >
  freq_24h > nuit).

Explain Model (classe 1) et ICE (montant, classe 1) se lisent comme le beeswarm de l'étape 4 et
la PDP/ICE de l'étape 2 : montants élevés → contributions positives ; courbe moyenne d'ICE
croissante avec le montant.

### Étape 13 — H2O : expliquer le modèle de la plateforme AutoML

Plateforme H2O démarrée comme au TP 6, avec les options réseau indispensables sur ce poste
(sans `-ip 127.0.0.1`, H2O forme un cluster fantôme de 2 nœuds et le script reste bloqué au
chargement des données) :

```powershell
java -Xmx2g -jar $JAR -ip 127.0.0.1 -port 54321 -name tp6
```

Premier lancement de `src/h2o_xai.py` (script du TP, inchangé) :

```
H2O_cluster_name:           tp6
H2O_cluster_total_nodes:    1
AutoML: XGBoost is not available; skipping it.
Traceback (most recent call last):
  File "src\h2o_xai.py", line 15, in <module>
    print('modele explique :', xgb.model_id)
AttributeError: 'NoneType' object has no attribute 'model_id'
```

Cause : comme au TP 6, XGBoost n'est pas disponible dans H2O-3 sous Windows ; la recherche
AutoML ne contient aucun modèle XGBoost et `get_best_model(algorithm='xgboost')` renvoie `None`.
Correction minimale : expliquer le meilleur **GBM** de la même recherche
(`algorithm='gbm'`). Le GBM est, comme XGBoost, un modèle à base d'arbres : H2O fournit ses
contributions SHAP (`predict_contributions`) de la même façon, en log-cote avec un BiasTerm.

Seule modification du script : `get_best_model(algorithm='xgboost')` →
`get_best_model(algorithm='gbm')`.

RÉSULTAT OBTENU

```
AutoML: XGBoost is not available; skipping it.
modele explique : GBM_1_AutoML_2_20261105_185510
  variable  scaled_importance
   montant              1.000
anciennete              0.378
  freq_24h              0.295
      nuit              0.195
Mme Benali (log-cote) : {'montant': 3.932, 'anciennete': -1.241, 'freq_24h': 0.344, 'nuit': 2.601, 'BiasTerm': 0.58}
P(fraude) = 0.998
graphique ecrit
```

Vérification (log-cote) : 0.58 + 3.932 − 1.241 + 0.344 + 2.601 = **6.216**, et
1 / (1 + e^−6.216) = **0.998** = P(fraude). Les contributions H2O sont des valeurs SHAP exactes,
exprimées en log-cote : il faut passer par la fonction logistique pour retrouver la probabilité.

Comparaison avec le TP (XGBoost_2 ; montant 3.023, nuit 3.384, anciennete 0.456, freq_24h −0.723,
BiasTerm −2.463 ; P = 0.975) :
- même diagnostic : **montant et nuit** sont les deux causes principales du blocage ;
- notre BiasTerm est positif (0.58, soit une probabilité de base de 0.64) : il reflète notre
  taux de fraude élevé ;
- l'ancienneté de 30 mois fait **baisser** la log-cote (−1.241), comme avec SHAP (étape 3) et
  l'EBM (étape 9) sur nos données ;
- même classement des importances que la forêt (étapes 1 et 4) : montant > anciennete >
  freq_24h > nuit (`scaled_importance` est relative à la première variable, ramenée à 1).

`reports/h2o_shap.png` (beeswarm des contributions H2O sur le jeu de test) : même lecture qu'à
l'étape 4, mais sur une échelle en log-cote (−6 à +6) : montants élevés (rouge) → contributions
fortement positives ; ancienneté élevée → positive ; nuit → deux paquets nets (jour ≈ −0.8,
nuit ≈ +2.5 à +3.5).

### Étape 14 — Prefect : un garde-fou d'explicabilité automatique

Serveur Prefect du TP 7 démarré (`prefect server start`) ; script `src/flow_xai.py` (flow
`controle-explicabilite`, tâches `expliquer` et `controler`) :
- garde-fou 1 : toute variable absente de la liste des variables connues au moment de la décision
  (`montant`, `anciennete`, `freq_24h`, `nuit`) fait refuser le modèle ;
- garde-fou 2 : si la première variable représente plus de 60 % de l'importance totale, le
  modèle est refusé.

```powershell
python src/flow_xai.py                                                  # le modele du TP 3
python src/flow_xai.py models/model_fuite.pkl data/transactions_fuite.csv
```

RÉSULTAT OBTENU

Premier lancement (bon modèle) :

```
Flow run 'papaya-manul' - Beginning flow run 'papaya-manul' for flow 'controle-explicabilite'
Task run 'expliquer-7f5' - Finished in state Completed()
Task run 'controler-a41' - importances : montant 0.261, anciennete 0.101, freq_24h 0.094, nuit 0.053
Task run 'controler-a41' - explications plausibles : montant en tete (51%)
Task run 'controler-a41' - Finished in state Completed()
Flow run 'papaya-manul' - Finished in state Completed()
```

Deuxième lancement (modèle « tricheur » de l'étape 7) :

```
Task run 'expliquer-cf6' - Finished in state Completed()
Task run 'controler-e20' - importances : statut_enquete 0.238, montant 0.112, anciennete 0.031, freq_24h 0.018, nuit 0.007
Task run 'controler-e20' - Finished in state Failed("Task run encountered an exception ValueError: variables non autorisees : ['statut_enquete']")
Flow run 'healthy-stallion' - Finished in state Failed("Flow run encountered an exception: ValueError: variables non autorisees : ['statut_enquete']")
```

Dans l'interface Prefect (Runs), `papaya-manul` est vert et `healthy-stallion` est rouge.

Comparaison avec le TP (montant en tête à 44 % ; refus du modèle avec fuite par le garde-fou 1) :
même comportement. Chez nous, le montant pèse 51 % (0.261 / 0.509), sous le seuil de 60 %.

Remarque sur le garde-fou 2 : pour le modèle avec fuite, `statut_enquete` représente
0.238 / 0.406 ≈ **59 %** de l'importance, juste **sous** le seuil de 60 %. Sur nos données, seul
le garde-fou 1 (le nom de la colonne) arrête ce modèle ; le garde-fou 2 ne l'aurait pas détecté
(dans le TP : 0.754 / 1.186 ≈ 64 %, au-dessus du seuil).

Le TP propose ensuite d'ajouter cette tâche au flux `reentrainement` du TP 7, entre
l'évaluation (`lire_metriques`) et la notification : `controler(expliquer('models/model.pkl',
'data/transactions.csv'))` après `valider(mets)`, pour qu'un modèle dont les explications ne
sont pas plausibles ne soit jamais notifié ni promu.

### Étape 15 — Synthèse : le même dossier, cinq outils

Dossier de Mme Benali : 1 800 MAD, 30 mois d'ancienneté, 4 transactions en 24 h, de nuit.

| Outil | Prédiction | Deux causes principales | Forme de l'explication | Exacte ou approchée | Niveau de code |
|---|---|---|---|---|---|
| Forêt + SHAP (Python, étape 3) | P = 1.000 | montant +0.33, nuit +0.16 | probabilité | exacte (TreeExplainer ; somme = prédiction) | Python |
| Forêt + LIME (Python, étape 5) | P = 1.000 | montant +0.46 à +0.52, nuit +0.23 à +0.33 | règle (`montant > 1007.36`, `nuit > 0`) | approchée (modèle local, varie selon la graine) | Python |
| EBM (InterpretML, étape 9) | P = 1.000 (0.99994) | montant +6.62, nuit +4.63 | log-cote | exacte (le modèle est la somme des courbes) | Python |
| Orange, Explain (étape 12) | P = 1.0 | montant +0.33, nuit +0.17 (0.089 + 0.084) | probabilité | approchée (SHAP échantillonné) | sans code |
| H2O GBM (étape 13) | P = 0.998 | montant +3.93, nuit +2.60 | log-cote | exacte (contributions TreeSHAP) | Python + plateforme Java |

Valeurs du TP pour comparaison : forêt + SHAP 0.890 (nuit +0.37, montant +0.36) ; forêt + LIME
0.890 (montant +0.45, nuit +0.21) ; EBM 0.984 (montant +5.69, nuit +4.37) ; Orange 0.91
(montant +0.38, nuit +0.36) ; H2O XGBoost 0.975 (nuit +3.38, montant +3.02).

Conclusion : les cinq outils désignent **les deux mêmes causes, le montant et l'heure
de nuit**, toujours dans le même ordre chez nous (montant d'abord). Les valeurs ne se comparent
pas d'un outil à l'autre : SHAP donne des écarts de probabilité, l'EBM et H2O des log-cotes,
LIME les poids d'un modèle linéaire local. Ce qui est comparable, c'est le classement et le
signe des contributions. Sur ces points, l'explication est robuste ; l'effet de l'ancienneté
(négatif pour Mme Benali dans tous les outils) l'est aussi, freq_24h ne l'est pas (LIME).

## Questions du compte rendu

**1. Rédigez la phrase destinée à Mme Benali, puis le contrefactuel que vous lui proposeriez.
Pourquoi pas « ayez 92 mois d'ancienneté » ?**

Phrase : « Votre paiement de 1 800 MAD a été suspendu pour vérification surtout parce que son
montant est élevé et qu'il a été effectué de nuit. »

Contrefactuel proposé : « Un paiement de 210 MAD ou moins n'aurait pas été suspendu. » (Sur nos
données, payer le même montant de jour ne suffit pas : P passe seulement de 1.0 à 0.985 ; on ne
le propose donc pas comme solution.)

Pourquoi pas « ayez 92 mois d'ancienneté » : un contrefactuel doit être **actionnable** ; la
cliente ne peut pas vieillir son compte, la phrase serait inutile et vexante (« revenez dans cinq
ans »). Elle ressemble aussi à une discrimination envers les nouveaux clients. Et sur nos
données, ce contrefactuel n'existe même pas : le risque augmente avec l'ancienneté, aucune valeur
entre 30 et 120 mois ne fait passer sous 0.5.

**2. MDI, permutation et SHAP global donnent-ils le même classement ? Expliquez la différence
sur `nuit` entre MDI (0,093) et permutation (0,193).**

Chez nous, les trois donnent **le même classement** : montant > anciennete > freq_24h > nuit
(MDI 0.537 / 0.230 / 0.151 / 0.082 ; permutation 0.250 / 0.103 / 0.095 / 0.052 ; SHAP
0.257 / 0.147 / 0.115 / 0.082). Dans le TP, nuit est sous-estimée par le MDI (0.093, dernière)
mais pèse 0.193 en permutation.

Raison : le MDI additionne la baisse d'impureté à chaque coupure dans les arbres, sur les
données d'entraînement. Une variable continue comme le montant offre des centaines de seuils
possibles et est choisie très souvent, même pour de petits gains ; `nuit` est binaire, elle
n'offre qu'une coupure par branche : le MDI la sous-estime structurellement. La permutation
mesure ce que le modèle perd réellement (en F1, sur le jeu de test) quand on brouille la variable :
nuit, même utilisée rarement, change beaucoup de décisions, d'où une importance double. Le MDI
est biaisé en faveur des variables à nombreuses valeurs ; la permutation et SHAP non.

**3. LIME : quelles contributions sont stables, lesquelles changent de signe ? Quelle règle
adopter avant de communiquer une explication à un client ?**

Stables (même signe pour les 5 graines et les deux tailles de voisinage) : montant
(+0.46 à +0.52), nuit (+0.23 à +0.33) et, chez nous, anciennete (−0.05 à −0.11). Instable :
**freq_24h**, qui change de signe selon la graine avec 500 comme avec 2 000 voisins (−0.049 à
+0.025).

Règle : avant de communiquer, répéter l'explication (plusieurs graines, plusieurs tailles de
voisinage, et si possible une deuxième méthode comme SHAP) et **ne communiquer que les
contributions dont le signe est stable et qui concordent entre méthodes** ; ne jamais citer une
variable dont l'effet change de signe. Pour Mme Benali : le montant et l'heure de nuit.

**4. À l'étape 7, quelle information a révélé la fuite, et pourquoi un F1 de 0,93 aurait-il
dû alerter ?**

C'est l'**importance par permutation** qui a révélé la fuite : `statut_enquete` arrive en tête
(0.238 chez nous, 0.754 dans le TP), loin devant le montant, alors que c'est une information
connue seulement après l'enquête, donc absente au moment du paiement.

Le F1 aurait dû alerter car le gain est brutal (0.8636 → 0.9323 dans le TP ; 0.9223 → 0.9857
chez nous) sans aucune nouvelle information métier légitime : une seule colonne ne fait pas
gagner autant en détection de fraude, sauf si elle contient la réponse. Un score « trop beau »
est un symptôme de fuite à vérifier avant de s'en réjouir.

**5. La logistique avec log(montant) atteint 0,8593 contre 0,8636 pour la forêt. Quel modèle
mettriez-vous en production pour bloquer des paiements, et pourquoi ?**

Chez nous, l'écart est même inversé : logistique + log(montant) **0.9253**, forêt 0.9223.
Je mettrais en production la **logistique avec log(montant)** (ou l'EBM, 0.9213) :
- performance équivalente (écart < 0.005 dans un sens ou dans l'autre) ;
- explication exacte et simple : chaque coefficient se lit en multiplicateur de cote ; on peut
  justifier un blocage à la cliente et au régulateur (loi 09-08) ;
- comportement prévisible et monotone, facile à auditer et à contrôler (un humain peut vérifier
  qu'aucune variable n'agit dans un sens absurde) ;
- modèle léger et rapide à servir.

La forêt n'apporte rien qui justifie de perdre cette lisibilité. Dans tous les cas, le modèle
signale pour vérification humaine ; il ne bloque pas définitivement.

**6. Le modèle ne voit pas le groupe. Pourquoi les clients honnêtes du groupe B ont-ils deux
fois plus de fausses alertes ? Quelle métrique d'équité choisiriez-vous, et pourquoi ?**

Parce que le groupe est **corrélé à une variable que le modèle voit** : l'ancienneté. Le groupe B
est surtout composé de clients récents ; dans le TP, le modèle juge les comptes récents plus
risqués, donc les clients honnêtes de B sont plus souvent alertés : l'ancienneté sert de
**variable proxy** du groupe. Retirer la variable sensible ne suffit pas à rendre un modèle
équitable.

Chez nous, l'effet est inversé (A : 11,1 % de fausses alertes, B : 9,6 %) parce que notre modèle
juge au contraire les comptes anciens plus risqués : le même mécanisme proxy, dans l'autre sens.

Métrique : l'**égalité des taux de faux positifs** (écart de fausses alertes, `false_positive_rate`)
— c'est le préjudice subi par un client honnête (paiement suspendu, appel de la banque).
Le taux d'alerte (parité démographique) n'est pas adapté ici, car les taux réels de fraude
diffèrent entre groupes (58,8 % / 50,6 % chez nous) : exiger le même taux d'alerte obligerait
à mal détecter dans l'un des groupes. On suit aussi le rappel par groupe (égalité des chances),
pour vérifier que les fraudes sont aussi bien détectées partout (92,8 % / 92,4 %).

**7. Orange partage la contribution de `nuit` entre deux colonnes et H2O donne des log-cotes :
comment comparer honnêtement des explications venant d'outils différents ?**

- Comparer ce qui est comparable : le **classement** des variables et le **signe** des
  contributions, pas les valeurs brutes.
- Ramener les explications à la **même échelle** : regrouper les colonnes issues d'une même
  variable (nuit=0 + nuit=1 → nuit) ; convertir les log-cotes en probabilité (fonction
  logistique sur la somme) ou comparer des parts relatives (contribution / somme des valeurs
  absolues).
- Vérifier que l'on explique le **même modèle** et la **même classe** : Orange explique sa
  propre forêt de 100 arbres sur un autre découpage, H2O un GBM (XGBoost dans le TP), l'EBM son
  propre modèle ; des écarts de valeur sont attendus.
- Vérifier pour chaque outil la propriété d'efficacité (base + contributions = prédiction) et
  noter si l'explication est exacte ou approchée.
- Conclure sur les points d'accord : ici tous les outils désignent le montant et la nuit.

**8. Le garde-fou 1 de l'étape 14 repère `statut_enquete` par son nom. Si la colonne fautive
s'appelait `montant_verifie`, quel garde-fou la détecterait encore ? Calculez la part de la
variable en tête.**

Le garde-fou 1 est une **liste blanche** : `montant_verifie` n'est pas dans `AUTORISEES`, il
serait donc encore refusé tel que le script est écrit. Le vrai risque est qu'un nom rassurant
pousse quelqu'un à l'**ajouter à la liste** sans vérifier quand l'information est connue ; le
garde-fou 1 ne la détecterait alors plus. Il ne reste que le garde-fou 2 (une variable écrase
les autres).

Part de la variable en tête (importances de l'étape 7) :
- TP : 0.754 / (0.754 + 0.285 + 0.056 + 0.046 + 0.045) = 0.754 / 1.186 ≈ **64 %** > 60 % :
  le garde-fou 2 la détecte.
- Nous : 0.238 / (0.238 + 0.112 + 0.031 + 0.018 + 0.007) = 0.238 / 0.406 ≈ **59 %** < 60 % :
  le garde-fou 2 **ne la détecterait pas**, de justesse.

Conclusion : un seuil fixe est fragile ; il faut combiner plusieurs contrôles (liste blanche
tenue par le métier avec la date de disponibilité de chaque variable, part de la première
variable, saut de F1 anormal par rapport à la version précédente, comparaison avec les
importances du modèle en production).

**9. Quels éléments de ce TP permettraient de reconstituer la décision de Mme Benali dans six
mois ?**

- La **version exacte du modèle** (`models/model.pkl`, suivi par DVC, paramètres 300 / 12 dans
  `params.yaml`) et des **données** (`transactions.csv`, version DVC, découpage
  `random_state=42`).
- Le **code** versionné dans Git (commit `40b6c29` : `src/xai_*.py`, `contrefactuel.py`,
  `lisibles.py`...) et les **versions des bibliothèques** (shap 0.51.0, scikit-learn 1.9.1,
  `pip freeze`).
- Le **run MLflow** `xai-foret-v1` (expérience `tp8-explicabilite`) : `shap_benali.png`, les
  graphiques globaux, `MODEL_CARD.md`, la métrique d'équité et le tag de revue.
- Le **dossier lui-même** (1 800 MAD, 30 mois, 4 transactions, nuit) avec la prédiction (1.0),
  l'explication SHAP et le contrefactuel communiqués, horodatés.
- Les **exécutions Prefect** du garde-fou (`papaya-manul`, accepté) qui prouvent que le modèle a
  été contrôlé avant usage.
- La **fiche modèle** (usage prévu, usages exclus, limites connues).

Avec TreeExplainer (exact et déterministe), le même modèle et le même dossier redonnent
exactement la même explication ; pour LIME, il faudrait aussi conserver la graine et la taille du
voisinage.
