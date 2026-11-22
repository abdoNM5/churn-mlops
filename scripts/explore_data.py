"""Script d'exploration des données brutes (Étape 1 du TP4)."""
import pandas as pd

df = pd.read_csv("data/raw/clients.csv")

print("=" * 60)
print("EXPLORATION DES DONNÉES BRUTES (clients.csv - data-v2)")
print("=" * 60)
print(f"Nombre total de lignes              : {len(df)}")
print(f"Nombre de client_id en double       : {df.client_id.duplicated().sum()}")
print(f"Nombre de data_go_mois négatifs     : {(df.data_go_mois < 0).sum()}")
print(f"Taux de churn global                : {df.churn.mean():.4f} ({df.churn.mean()*100:.2f} %)")
print("\nValeurs manquantes (NaN) par colonne :")
for col, missing in df.isnull().sum().items():
    if missing > 0:
        print(f"  - {col:<26}: {missing} manquants")
    else:
        print(f"  - {col:<26}: 0")

print("\nCatégories uniques observées :")
print(f"  - Contrats : {sorted(df.contrat.unique().tolist())}")
print(f"  - Forfaits : {sorted(df.forfait.unique().tolist())}")
print(f"  - Régions  : {sorted(df.region.unique().tolist())}")
print("=" * 60)
