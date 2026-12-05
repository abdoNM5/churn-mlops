"""DAG Airflow : Pipeline de préparation, nettoyage et validation de données avec Pandera."""
import os
import shutil
import sys
from datetime import datetime, timedelta
import pandas as pd

# Résolution des chemins pour Docker et environnement local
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

try:
    from airflow.decorators import dag, task
except ImportError:
    dag = None
    task = None


DEFAULT_ARGS = {
    "owner": "dataops",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=1),
}


if dag is not None:
    @dag(
        dag_id="dataops_preparation",
        default_args=DEFAULT_ARGS,
        description="Pipeline quotidien DataOps : Extraire -> Nettoyer -> Valider (Pandera) -> Publier",
        schedule="@daily",
        start_date=datetime(2026, 1, 1),
        catchup=False,
        tags=["dataops", "churn", "pandera", "quality"],
    )
    def dataops_preparation_pipeline():
        """Définition du pipeline TaskFlow API d'Airflow."""

        @task
        def extraire() -> str:
            """Tâche 1 : Vérifie la présence des données brutes et retourne son chemin."""
            raw_path = os.path.join(BASE_DIR, "data", "raw", "clients.csv")
            if not os.path.exists(raw_path):
                raise FileNotFoundError(f"Fichier brut introuvable à l'emplacement : {raw_path}")
            print(f"[EXTRAIRE] Données brutes disponibles : {raw_path}")
            return raw_path

        @task
        def nettoyer_donnees(raw_path: str) -> str:
            """Tâche 2 : Applique la fonction pure de nettoyage et sauvegarde en staging."""
            from src.pipeline import nettoyer

            staging_dir = os.path.join(BASE_DIR, "data", "staging")
            os.makedirs(staging_dir, exist_ok=True)
            staging_path = os.path.join(staging_dir, "clients_staging.csv")

            print(f"[NETTOYER] Lecture de {raw_path}...")
            df_raw = pd.read_csv(raw_path)
            df_clean = nettoyer(df_raw)

            df_clean.to_csv(staging_path, index=False)
            print(f"[NETTOYER] Données nettoyées ({len(df_clean)} lignes) écrites dans {staging_path}")
            return staging_path

        @task
        def valider_donnees(staging_path: str) -> str:
            """Tâche 3 : Valide les données nettoyées avec le contrat Pandera."""
            from src.schema import schema_propre

            print(f"[VALIDER] Validation du contrat Pandera sur {staging_path}...")
            df = pd.read_csv(staging_path)

            schema_propre.validate(df, lazy=True)
            print(f"[VALIDER] SUCCÈS : Le lot de {len(df)} lignes respecte 100 % du contrat de données !")
            return staging_path

        @task
        def publier(staging_path: str) -> str:
            """Tâche 4 : Publie les données validées vers la destination finale de production."""
            clean_dir = os.path.join(BASE_DIR, "data", "clean")
            os.makedirs(clean_dir, exist_ok=True)
            publish_path = os.path.join(clean_dir, "clients_clean.csv")

            shutil.copyfile(staging_path, publish_path)
            print(f"[PUBLIER] Données publiées avec succès vers la production : {publish_path}")
            return publish_path

        # Orchestration du flux
        raw_file = extraire()
        cleaned_file = nettoyer_donnees(raw_file)
        validated_file = valider_donnees(cleaned_file)
        publier(validated_file)


    pipeline_instance = dataops_preparation_pipeline()
