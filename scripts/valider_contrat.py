"""Validation du contrat de données Pandera sur les données brutes."""
import os
import sys
sys.path.insert(0, os.getcwd())

import pandas as pd
from pandera.errors import SchemaErrors
from src.schema import schema_propre

df = pd.read_csv("data/raw/clients.csv")

print("=" * 65)
print("ÉTAPE 2 : VALIDATION DU CONTRAT PANDERA (données brutes)")
print("=" * 65)

try:
    schema_propre.validate(df, lazy=True)
    print("Succès : Toutes les données sont conformes.")
except SchemaErrors as err:
    print(f"RÉSULTAT : CONTRAT NON RESPECTÉ ({len(err.failure_cases)} cas de violations)\n")
    print("Règles violées par les données brutes :")
    summary = err.failure_cases.groupby(["column", "check"]).size().reset_index(name="nb_cas")
    for _, row in summary.iterrows():
        col = row["column"]
        chk = row["check"]
        nb = row["nb_cas"]
        if "not_nullable" in str(chk):
            desc = "Présence de valeurs manquantes (NaN)"
        elif "greater_than" in str(chk):
            desc = "Présence de valeurs négatives (< 0)"
        elif "unique" in str(chk):
            desc = "Présence d'identifiants dupliqués (doublons)"
        else:
            desc = str(chk)
        print(f"  • Colonne '{col}' : {desc} -> {nb} cas")

    print("\nConclusion : Le contrat bloque la publication tant que le nettoyage n'est pas fait.")
print("=" * 65)
