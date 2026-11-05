# Fiche modele - detection-fraude (foret du TP 3)
## Usage prevu
Signaler une transaction pour verification humaine. Le client recoit une raison et un contrefactuel.
## Usages exclus
Blocage definitif sans revue humaine (loi 09-08, art. 11). Octroi de credit.
## Donnees
transactions.csv, 5 000 lignes, 55,4 % de fraudes, version DVC du TP 4.
## Performances (test, 1 250 transactions)
F1 0.9223 - precision 0.9177 - rappel 0.9269.
## Explicabilite
SHAP (TreeExplainer) par decision ; graphiques globaux journalises dans MLflow.
Variables les plus influentes : montant, puis anciennete, freq_24h, nuit.
## Equite (groupe A/B fictif du TP)
Fausses alertes : A 11,1 % ; B 9,6 %. Variable proxy identifiee : anciennete.
## Alternatives interpretables mesurees
Logistique + log(montant) : F1 0.9253. EBM : F1 0.9213.
## Limites connues
- Le risque predit augmente avec l'anciennete du compte (sens inverse de l'intuition metier) :
  a verifier avec le metier avant usage ; une contrainte de monotonie decroissante fait chuter le F1 a 0.8530.
- L'anciennete agit comme variable proxy du groupe : ecart de fausses alertes de 1,6 point entre A et B.
- La contribution de freq_24h n'est pas stable (LIME change de signe selon la graine) : ne pas la communiquer au client.
- Le modele est tres confiant (P = 1.0 pour Mme Benali) : seul un montant <= 210 MAD fait passer sous 0,5 ;
  payer de jour ne suffit pas, l'anciennete n'est pas un
- Les donnees ne contiennent que 4 variables : pas d'historique client, pas de lieu ni de commercant.
- Une colonne connue apres coup (statut_enquete) ferait lure (controle de l'etape 14).
## Revue
Auteurs : ... - revue prevue dans 6 mois.
