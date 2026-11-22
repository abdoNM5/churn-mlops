"""Validation des données brutes avec lazy=True et affichage des règles violées."""
import sys
import os
sys.path.insert(0, os.getcwd())

import pandas as pd
from pandera.errors import SchemaErrors
from src.schema import schema_propre

df = pd.read_csv("data/raw/clients.csv")
print("=" * 65)
print("VALIDATION DU CONTRAT DE DONNÉES PANDERA (données brutes)")
print("=" * 65)

try:
    schema_propre.validate(df, lazy=True)
    print("Succès : Les données sont conformes.")
except SchemaErrors as err:
    print(f"ÉCHEC DU CONTRAT : {len(err.failure_cases)} cas de violation détectés !\n")
    print("Résumé des règles violées par colonne :")
    summary = err.failure_cases.groupby(["schema_context", "column", "check"]).size().reset_index(name="nb_violations")
    for _, row in summary.iterrows():
        ctx = row["schema_context"]
        col = row["column"]
        chk = row["check"]
        nb = row["nb_violations"]
        print(f"  ❌ Colonne [{col}] - Règle : {chk} -> {nb} violations")
    
    print("\nExemple des premières violations détaillées :")
    print(err.failure_cases[["column", "check", "failure_case", "index"]].head(10).to_string(index=False))

print("=" * 65)
