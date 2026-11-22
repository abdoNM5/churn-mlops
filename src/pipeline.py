"""Logique de nettoyage et pipeline de préparation des données."""
import numpy as np
import pandas as pd


def nettoyer(df: pd.DataFrame) -> pd.DataFrame:
    """Fonction pure de nettoyage des données clients.
    
    Règles appliquées :
    1. Déduplication : suppression des doublons sur client_id.
    2. Nettoyage des valeurs négatives : remplacement par NaN.
    3. Imputation : remplacement des valeurs manquantes par la médiane de la colonne.
    """
    # 1. Copie pour respecter la pureté de la fonction (pas d'effet de bord)
    cleaned = df.copy()

    # 2. Suppression des doublons (conserve la première occurrence)
    cleaned = cleaned.drop_duplicates(subset=["client_id"]).reset_index(drop=True)

    # 3. Remplacement des valeurs négatives par NaN sur les colonnes numériques
    numeric_cols = ["charges_mensuelles", "data_go_mois"]
    for col in numeric_cols:
        if col in cleaned.columns:
            cleaned.loc[cleaned[col] < 0, col] = np.nan

    # 4. Imputation par la médiane
    for col in numeric_cols:
        if col in cleaned.columns:
            median_val = cleaned[col].median()
            cleaned[col] = cleaned[col].fillna(median_val)

    return cleaned


if __name__ == "__main__":
    import argparse
    import os

    parser = argparse.ArgumentParser(description="Nettoyage du dataset clients")
    parser.add_argument("--input", default="data/raw/clients.csv", help="Chemin du fichier brut")
    parser.add_argument("--output", default="data/clean/clients_clean.csv", help="Chemin de sortie")
    args = parser.parse_args()

    df_raw = pd.read_csv(args.input)
    df_clean = nettoyer(df_raw)

    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    df_clean.to_csv(args.output, index=False)
    print(f"Nettoyage termine : {len(df_raw)} -> {len(df_clean)} lignes ecrites dans {args.output}")
