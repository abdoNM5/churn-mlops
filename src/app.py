"""API REST FastAPI pour servir le modèle champion de prédiction du churn."""
from contextlib import asynccontextmanager
import os
from typing import Literal

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.getenv("MODEL_PATH", os.path.join(BASE_DIR, "model", "model.joblib"))
MODEL_VERSION = os.getenv("MODEL_VERSION", "champion-1.0")

_model = None


def load_champion_model():
    """Charge le pipeline Scikit-learn exporté depuis model/model.joblib."""
    global _model
    if _model is None:
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(f"Modèle introuvable : {MODEL_PATH}")
        _model = joblib.load(MODEL_PATH)
    return _model


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Charge le modèle en mémoire au démarrage de l'application."""
    load_champion_model()
    yield


app = FastAPI(
    title="API Prédiction Churn Télécom",
    description="Service MLOps exposant le modèle champion de prédiction de résiliation client.",
    version="1.0.0",
    lifespan=lifespan,
)


class ClientFeatures(BaseModel):
    """Schéma d'entrée validé par Pydantic (catégories autorisées et bornes numériques)."""

    anciennete_mois: int = Field(..., ge=0, le=240, description="Ancienneté du client en mois")
    contrat: Literal["Mensuel", "Annuel", "Biennal"] = Field(..., description="Type de contrat")
    forfait: Literal["Prepaye", "Postpaye", "Pro"] = Field(..., description="Type de forfait")
    region: Literal["Nord", "Centre", "Sud", "Oriental"] = Field(..., description="Région du client")
    charges_mensuelles: float = Field(..., ge=0.0, le=5000.0, description="Charges mensuelles en dirhams")
    data_go_mois: float = Field(..., ge=0.0, le=1000.0, description="Consommation data mensuelle en Go")
    nb_appels_service_client: int = Field(..., ge=0, le=100, description="Nombre d'appels au service client")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "anciennete_mois": 3,
                    "contrat": "Mensuel",
                    "forfait": "Prepaye",
                    "region": "Nord",
                    "charges_mensuelles": 280.0,
                    "data_go_mois": 12.5,
                    "nb_appels_service_client": 5,
                }
            ]
        }
    }


class PredictionResponse(BaseModel):
    """Schéma de réponse de prédiction."""

    probabilite: float = Field(..., ge=0.0, le=1.0, description="Probabilité prédite de churn")
    classe: int = Field(..., ge=0, le=1, description="Classe prédite (0 = fidèle, 1 = à risque)")
    version_modele: str = Field(..., description="Version du modèle utilisé")


@app.get("/health")
def health():
    """Vérifie l'état de santé de l'API et la disponibilité du modèle."""
    try:
        model = load_champion_model()
        return {
            "status": "ok",
            "modele_charge": model is not None,
            "version_modele": MODEL_VERSION,
        }
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.post("/predict", response_model=PredictionResponse)
def predict(client: ClientFeatures):
    """Prédit la probabilité et la classe de churn pour un client."""
    try:
        model = load_champion_model()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    df_input = pd.DataFrame([client.model_dump()])
    proba = float(model.predict_proba(df_input)[0, 1])
    classe = int(model.predict(df_input)[0])

    return PredictionResponse(
        probabilite=round(proba, 4),
        classe=classe,
        version_modele=MODEL_VERSION,
    )


@app.post("/predict_batch", response_model=list[PredictionResponse])
def predict_batch(clients: list[ClientFeatures]):
    """Prédit la probabilité et la classe de churn pour un lot de clients."""
    if not clients:
        raise HTTPException(status_code=422, detail="La liste de clients ne peut pas être vide.")

    try:
        model = load_champion_model()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    df_input = pd.DataFrame([c.model_dump() for c in clients])
    probas = model.predict_proba(df_input)[:, 1]
    classes = model.predict(df_input)

    return [
        PredictionResponse(
            probabilite=round(float(p), 4),
            classe=int(c),
            version_modele=MODEL_VERSION,
        )
        for p, c in zip(probas, classes)
    ]
