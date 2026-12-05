"""
Script d'inférence (Étape 5) : Consommation du modèle Champion depuis le registre MLflow.
Charge 'models:/churn-model@champion' et prédit la probabilité de désabonnement (churn)
pour 3 clients représentatifs du jeu de données.
"""
import os
os.environ["MLFLOW_DISABLE_AGENT_HINT"] = "1"
import warnings
warnings.filterwarnings("ignore")
import pandas as pd
import mlflow
import mlflow.sklearn


def predire_churn_champion(data_path="data/clean/clients_clean.csv", tracking_uri="sqlite:///mlflow.db", n_clients=3):
    # 1. Configuration MLflow
    mlflow.set_tracking_uri(tracking_uri)
    champion_uri = "models:/churn-model@champion"

    print("\n" + "="*60)
    print(" [ÉTAPE 5] CONSOMMATION DU MODÈLE CHAMPION MLFLOW")
    print("="*60)
    print(f" Chargement du modèle champion depuis : {champion_uri} ...")
    modele = mlflow.sklearn.load_model(champion_uri)
    print(" Modèle champion chargé avec succès !")

    # 2. Chargement de 3 clients du jeu de données
    df = pd.read_csv(data_path)
    clients_sample = df.head(n_clients).copy()

    # Sauvegarde des ID pour l'affichage
    ids = clients_sample["client_id"] if "client_id" in clients_sample.columns else [f"Client_{i+1}" for i in range(len(clients_sample))]
    
    # Préparation des variables explicatives X
    cols_a_retirer = [col for col in ["client_id", "churn"] if col in clients_sample.columns]
    X_sample = clients_sample.drop(columns=cols_a_retirer)

    # 3. Prédictions
    probas = modele.predict_proba(X_sample)[:, 1]
    predictions = modele.predict(X_sample)

    print("\n Résultat des prédictions pour les 3 clients :")
    print("-" * 60)
    for i in range(len(clients_sample)):
        vrai_churn = clients_sample.iloc[i].get("churn", "N/A")
        print(f" Client ID           : {ids.iloc[i] if hasattr(ids, 'iloc') else ids[i]}")
        print(f" Ancienneté          : {clients_sample.iloc[i]['anciennete_mois']} mois | Charges : {clients_sample.iloc[i]['charges_mensuelles']} €")
        print(f" Contrat / Forfait   : {clients_sample.iloc[i]['contrat']} / {clients_sample.iloc[i]['forfait']}")
        print(f" Probabilité Churn   : {probas[i]:.2%} ({' Risque élevé' if probas[i] >= 0.5 else ' Risque faible'})")
        print(f" Prédiction Finale   : {predictions[i]} (Réel: {vrai_churn})")
        print("-" * 60)

    print(" Inférence terminée avec succès !\n")


if __name__ == "__main__":
    predire_churn_champion()
