"""Tests unitaires et d'intégration de l'API FastAPI (src/app.py)."""
from fastapi.testclient import TestClient

from src.app import app

client = TestClient(app)


def test_health():
    """Vérifie que GET /health répond 200 et indique que le modèle est chargé."""
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["modele_charge"] is True
    assert "version_modele" in body


def test_predict_probabilite_valide():
    """Vérifie qu'une prédiction valide renvoie une probabilité dans [0, 1] et la version."""
    payload = {
        "anciennete_mois": 36,
        "contrat": "Annuel",
        "forfait": "Postpaye",
        "region": "Centre",
        "charges_mensuelles": 180.0,
        "data_go_mois": 15.0,
        "nb_appels_service_client": 1,
    }
    response = client.post("/predict", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert 0.0 <= body["probabilite"] <= 1.0
    assert body["classe"] in (0, 1)
    assert isinstance(body["version_modele"], str) and len(body["version_modele"]) > 0


def test_predict_client_a_risque():
    """Un client récent, contrat Mensuel, avec 5 appels au service client doit être classé à risque."""
    payload = {
        "anciennete_mois": 2,
        "contrat": "Mensuel",
        "forfait": "Prepaye",
        "region": "Nord",
        "charges_mensuelles": 250.0,
        "data_go_mois": 10.0,
        "nb_appels_service_client": 5,
    }
    response = client.post("/predict", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["classe"] == 1
    assert body["probabilite"] >= 0.5


def test_predict_contrat_inconnu_422():
    """Un contrat inconnu (ex: Hebdo) doit être rejeté par Pydantic avec un code HTTP 422."""
    payload = {
        "anciennete_mois": 12,
        "contrat": "Hebdo",
        "forfait": "Prepaye",
        "region": "Nord",
        "charges_mensuelles": 200.0,
        "data_go_mois": 10.0,
        "nb_appels_service_client": 1,
    }
    response = client.post("/predict", json=payload)
    assert response.status_code == 422


def test_predict_batch():
    """Vérifie le endpoint bonus POST /predict_batch sur plusieurs clients."""
    payload = [
        {
            "anciennete_mois": 2,
            "contrat": "Mensuel",
            "forfait": "Prepaye",
            "region": "Nord",
            "charges_mensuelles": 250.0,
            "data_go_mois": 10.0,
            "nb_appels_service_client": 5,
        },
        {
            "anciennete_mois": 48,
            "contrat": "Biennal",
            "forfait": "Postpaye",
            "region": "Centre",
            "charges_mensuelles": 150.0,
            "data_go_mois": 20.0,
            "nb_appels_service_client": 0,
        },
    ]
    response = client.post("/predict_batch", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 2
    assert body[0]["classe"] == 1
    assert body[1]["classe"] == 0
