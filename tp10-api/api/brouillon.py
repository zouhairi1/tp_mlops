# BROUILLON VOLONTAIREMENT VULNERABLE : NE JAMAIS DEPLOYER
import logging
import joblib
import pandas as pd
from fastapi import FastAPI, Header, HTTPException

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
journal = logging.getLogger("brouillon")
modele = joblib.load("models/model.pkl")

app = FastAPI(title="Brouillon vulnerable", debug=False)
CLE_API = "admin"

@app.post("/v1/predict")
def predict(donnees: dict, x_api_key: str = Header(None)):
    if x_api_key != CLE_API:
        raise HTTPException(status_code=401, detail="cle invalide")
    journal.info("cle=%s donnees=%s", x_api_key, donnees)
    X = pd.DataFrame([donnees])[["montant", "anciennete", "freq_24h", "nuit"]]
    p = float(modele.predict_proba(X)[0, 1])
    return {"fraude": bool(p > 0.5), "probabilite": round(p, 4)}
