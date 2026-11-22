"""Simulateur d'exécution du DAG Airflow dataops_preparation."""
import os
import shutil
import sys
sys.path.insert(0, os.getcwd())

import pandas as pd
from src.pipeline import nettoyer
from src.schema import schema_propre


def run_pipeline(raw_path="data/raw/clients.csv", staging_path="data/staging/clients_staging.csv", clean_path="data/clean/clients_clean.csv"):
    print("[AIRFLOW DAG: dataops_preparation] Démarrage de l'exécution du DAG...")
    print("Paramètres : schedule='@daily', catchup=False, retries=2\n")

    # 1. Tâche EXTRAIRE
    print("[TASK: extraire] ----------------------------------------------------")
    if not os.path.exists(raw_path):
        raise FileNotFoundError(f"Échec tâche extraire : fichier introuvable {raw_path}")
    print(f"INFO: Données brutes localisées avec succès : {raw_path}")
    print("[TASK: extraire] SUCCESS -> sortie : " + raw_path + "\n")

    # 2. Tâche NETTOYER_DONNEES
    print("[TASK: nettoyer_donnees] -------------------------------------------")
    df_raw = pd.read_csv(raw_path)
    print(f"INFO: Lecture de {len(df_raw)} lignes brutes.")
    df_cleaned = nettoyer(df_raw)
    os.makedirs(os.path.dirname(staging_path), exist_ok=True)
    df_cleaned.to_csv(staging_path, index=False)
    print(f"INFO: Nettoyage terminé. Données écrites dans {staging_path} ({len(df_cleaned)} lignes).")
    print("[TASK: nettoyer_donnees] SUCCESS -> sortie : " + staging_path + "\n")

    # 3. Tâche VALIDER_DONNEES
    print("[TASK: valider_donnees] --------------------------------------------")
    print(f"INFO: Validation du contrat Pandera sur {staging_path}...")
    df_to_validate = pd.read_csv(staging_path)
    try:
        schema_propre.validate(df_to_validate, lazy=True)
        print("INFO: CONTRAT DE DONNÉES VALIDÉ À 100 % (Toutes les règles sont respectées).")
        print("[TASK: valider_donnees] SUCCESS -> sortie : " + staging_path + "\n")
    except Exception as e:
        print(f"CRITICAL ERROR [TASK: valider_donnees] : VIOLATION DU CONTRAT DE DONNÉES !\n{e}")
        print("[TASK: valider_donnees] FAILED -> Publication annulée.")
        raise

    # 4. Tâche PUBLIER
    print("[TASK: publier] ----------------------------------------------------")
    os.makedirs(os.path.dirname(clean_path), exist_ok=True)
    shutil.copyfile(staging_path, clean_path)
    print(f"INFO: Données propres publiées avec succès vers la production : {clean_path}")
    print("[TASK: publier] SUCCESS\n")
    print("[AIRFLOW DAG: dataops_preparation] Pipeline terminé avec SUCCÈS !")


if __name__ == "__main__":
    run_pipeline()
