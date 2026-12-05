"""
DAG Airflow : Pipeline d'entraînement distribué et promotion du modèle (MLOps)
Orchestre la vérification des données, le Dynamic Task Mapping pour 4 configurations de modèles,
la sélection du modèle champion et son exportation.
"""
import os
import sys
from datetime import datetime, timedelta

# Résolution des chemins
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)

for candidate in ["/opt/airflow", parent_dir, os.getcwd()]:
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

if os.path.exists("/opt/airflow/data"):
    BASE_DIR = "/opt/airflow"
elif os.path.exists(os.path.join(parent_dir, "data")):
    BASE_DIR = parent_dir
else:
    BASE_DIR = os.getcwd()

DB_PATH = os.path.join(BASE_DIR, "mlflow.db").replace("\\", "/")
TRACKING_URI = f"sqlite:///{DB_PATH}"

# Grille des 4 configurations requises par le TP 5
CONFIGS = [
    {"model": "logreg", "C": 0.1, "n_estimators": 100, "max_depth": None},
    {"model": "logreg", "C": 1.0, "n_estimators": 100, "max_depth": None},
    {"model": "rf", "C": 1.0, "n_estimators": 200, "max_depth": 6},
    {"model": "rf", "C": 1.0, "n_estimators": 300, "max_depth": None},
]

try:
    from airflow.decorators import dag, task
except ImportError:
    dag = None
    task = None


DEFAULT_ARGS = {
    "owner": "dataops",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=1),
}


if dag is not None:
    @dag(
        dag_id="mlops_entrainement",
        default_args=DEFAULT_ARGS,
        description="Pipeline MLOps d'entraînement parallèle (Dynamic Task Mapping) et Registre MLflow",
        schedule=None,  # Déclenché manuellement selon les consignes
        start_date=datetime(2026, 1, 1),
        catchup=False,
        tags=["mlops", "churn", "mlflow", "training", "ensah"],
    )
    def mlops_entrainement_pipeline():
        """Définition du pipeline TaskFlow API."""

        @task
        def verifier_donnees() -> str:
            """Vérifie que les données nettoyées sont prêtes pour l'entraînement."""
            clean_path = os.path.join(BASE_DIR, "data", "clean", "clients_clean.csv")
            if not os.path.exists(clean_path):
                raise FileNotFoundError(f"Jeu de données nettoyé introuvable : {clean_path}")
            print(f"[VERIFIER] Données validées disponibles à l'emplacement : {clean_path}")
            return clean_path

        @task
        def entrainer_modele(config: dict) -> dict:
            """Entraîne un modèle selon sa configuration et l'enregistre dans MLflow."""
            from src.train import entrainer

            clean_path = os.path.join(BASE_DIR, "data", "clean", "clients_clean.csv")
            print(f"[ENTRAINER] Démarrage de l'entraînement pour la config : {config}")
            metrics = entrainer(
                data_path=clean_path,
                model_type=config["model"],
                C=config.get("C", 1.0),
                n_estimators=config.get("n_estimators", 100),
                max_depth=config.get("max_depth", None),
                tracking_uri=TRACKING_URI,
                experiment_name="churn-telecom"
            )
            return {"config": config, "metrics": metrics}

        @task
        def porte_qualite(resultats: list) -> bool:
            """Porte de qualité : vérifie qu'au moins un modèle atteint une AUC >= 0.75."""
            meilleure_auc = max(res["metrics"]["auc"] for res in resultats)
            print(f"[PORTE QUALITÉ] Meilleure AUC observée parmi les modèles : {meilleure_auc:.4f}")
            if meilleure_auc < 0.75:
                raise ValueError(f"ÉCHEC DE LA PORTE DE QUALITÉ : AUC maximale ({meilleure_auc:.4f}) < 0.75")
            print("[PORTE QUALITÉ] VALIDÉE avec succès (AUC >= 0.75).")
            return True

        @task
        def promouvoir(validation: bool) -> str:
            """Sélectionne le meilleur modèle et lui attribue l'alias 'champion'."""
            from src.promote import promouvoir_meilleur
            version, auc = promouvoir_meilleur(
                experiment_name="churn-telecom",
                model_name="churn-model",
                tracking_uri=TRACKING_URI
            )
            print(f"[PROMOUVOIR] Version {version} promue au rang de Champion (AUC={auc:.4f})")
            return version

        @task
        def exporter(version: str) -> str:
            """Exporte le modèle champion sous format joblib pour le service d'inférence."""
            from src.promote import exporter_champion
            output_model = os.path.join(BASE_DIR, "model", "model.joblib")
            exporter_champion(
                model_name="churn-model",
                output_path=output_model,
                tracking_uri=TRACKING_URI
            )
            print(f"[EXPORTER] Modèle champion exporté vers : {output_model}")
            return output_model

        # Orchestration avec Dynamic Task Mapping (.expand)
        donnees = verifier_donnees()
        # entrainer_modele est exécuté en parallèle pour chaque configuration de CONFIGS
        entrainements = entrainer_modele.expand(config=CONFIGS)
        donnees >> entrainements
        qualite = porte_qualite(entrainements)
        champion_version = promouvoir(qualite)
        exporter(champion_version)

    dag_instance = mlops_entrainement_pipeline()


# Permet d'exécuter la logique complète directement en CLI (utile pour tests et démonstrations)
def executer_en_local():
    print("=== Démarrage de l'orchestration locale des 4 entraînements (Étape 3) ===")
    from src.train import entrainer
    from src.promote import promouvoir_meilleur, exporter_champion

    clean_path = os.path.join(BASE_DIR, "data", "clean", "clients_clean.csv")
    if not os.path.exists(clean_path):
        raise FileNotFoundError(f"Données introuvables : {clean_path}")

    resultats = []
    for i, cfg in enumerate(CONFIGS, 1):
        print(f"\n--- Exécution de l'entraînement {i}/4 : {cfg} ---")
        metrics = entrainer(
            data_path=clean_path,
            model_type=cfg["model"],
            C=cfg.get("C", 1.0),
            n_estimators=cfg.get("n_estimators", 100),
            max_depth=cfg.get("max_depth", None),
            tracking_uri=TRACKING_URI,
            experiment_name="churn-telecom"
        )
        resultats.append({"config": cfg, "metrics": metrics})

    meilleure_auc = max(res["metrics"]["auc"] for res in resultats)
    print(f"\n[Porte Qualité] Meilleure AUC : {meilleure_auc:.4f}")
    if meilleure_auc < 0.75:
        raise ValueError("AUC < 0.75")

    print("\n[Promotion & Export]")
    promouvoir_meilleur(tracking_uri=TRACKING_URI)
    exporter_champion(output_path=os.path.join(BASE_DIR, "model", "model.joblib"), tracking_uri=TRACKING_URI)
    print("\n=== Orchestration terminée avec succès ! ===")


if __name__ == "__main__":
    executer_en_local()
