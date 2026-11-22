"""Tests unitaires de validation et de qualité des données."""
import os
import pandas as pd
import pytest
from pandera.errors import SchemaErrors

from src.pipeline import nettoyer
from src.schema import schema_propre


@pytest.fixture
def raw_data():
    """Charge les données brutes de clients.csv."""
    path = os.path.join(os.path.dirname(__file__), "..", "data", "raw", "clients.csv")
    assert os.path.exists(path), f"Fichier brut introuvable : {path}"
    return pd.read_csv(path)


def test_donnees_brutes_violentes_contrat(raw_data):
    """Test 1 : Les données brutes doivent échouer à la validation (SchemaErrors)."""
    with pytest.raises(SchemaErrors) as exc_info:
        schema_propre.validate(raw_data, lazy=True)

    # Vérification que plusieurs anomalies sont bien détectées
    failure_cases = exc_info.value.failure_cases
    assert len(failure_cases) > 0, "Le schéma aurait dû détecter des violations sur les données brutes."
    
    # Vérification des types de violations attendues
    check_names = failure_cases["check"].tolist()
    assert any("not_nullable" in str(c) for c in check_names), "Devrait échouer sur les valeurs nulles (NaN)"
    assert any("greater_than_or_equal_to" in str(c) for c in check_names), "Devrait échouer sur les valeurs négatives"
    assert any("duplicates" in str(c) or "unique" in str(c) for c in check_names), "Devrait échouer sur les doublons de client_id"


def test_donnees_nettoyees_respectent_contrat(raw_data):
    """Test 2 : Après nettoyage, les données doivent valider le contrat sans lever d'erreur."""
    df_clean = nettoyer(raw_data)
    
    # Doit s'exécuter sans lever d'exception
    df_validated = schema_propre.validate(df_clean, lazy=True)
    assert len(df_validated) == 7000, f"Attendu 7 000 lignes uniques, obtenu {len(df_validated)}"
    assert df_validated.isnull().sum().sum() == 0, "Il ne doit subsister aucune valeur manquante."
    assert (df_validated["data_go_mois"] >= 0).all(), "Toutes les consommations data doivent être positives."


def test_taux_de_churn_dans_les_bornes(raw_data):
    """Test 3 : Le taux de churn du dataset nettoyé doit rester entre 10 % et 60 %."""
    df_clean = nettoyer(raw_data)
    taux_churn = df_clean["churn"].mean()
    assert 0.10 <= taux_churn <= 0.60, f"Taux de churn hors bornes : {taux_churn:.2%}"
