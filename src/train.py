import argparse
import os
os.environ["MLFLOW_DISABLE_AGENT_HINT"] = "1"
import warnings
warnings.filterwarnings("ignore")
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, f1_score, accuracy_score
import mlflow
import mlflow.sklearn
from mlflow.models.signature import infer_signature


def entrainer(data_path="data/clean/clients_clean.csv",
              model_type="logreg",
              C=1.0,
              n_estimators=100,
              max_depth=None,
              tracking_uri="sqlite:///mlflow.db",
              experiment_name="churn-telecom"):
    """
    Entraîne un modèle de prédiction du churn avec Scikit-learn
    et enregistre les paramètres, métriques et artefacts dans MLflow.
    """
    # 1. Configuration MLflow
    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(experiment_name)

    # 2. Chargement des données
    if not os.path.exists(data_path):
        raise FileNotFoundError(f"Fichier de données introuvable : {data_path}")
    
    df = pd.read_csv(data_path)
    if "client_id" in df.columns:
        df = df.drop(columns=["client_id"])

    X = df.drop(columns=["churn"])
    y = df["churn"]

    # Identification des colonnes numériques et catégorielles
    num_cols = ["anciennete_mois", "charges_mensuelles", "data_go_mois", "nb_appels_service_client"]
    cat_cols = ["contrat", "forfait", "region"]

    # 3. Séparation train/test (80/20 stratifié)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # 4. Pipeline de préprocessing
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), num_cols),
            ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols)
        ]
    )

    # 5. Définition du modèle et des paramètres
    params = {
        "model_type": model_type,
        "test_size": 0.2,
        "random_state": 42
    }

    if model_type == "logreg":
        classifier = LogisticRegression(C=C, max_iter=1000, random_state=42)
        params["C"] = C
        run_name = f"logreg_C={C}"
    elif model_type == "rf":
        classifier = RandomForestClassifier(
            n_estimators=n_estimators,
            max_depth=max_depth,
            random_state=42
        )
        params["n_estimators"] = n_estimators
        params["max_depth"] = str(max_depth)
        run_name = f"rf_n={n_estimators}_depth={max_depth}"
    else:
        raise ValueError(f"Modèle inconnu : {model_type}. Choisir 'logreg' ou 'rf'.")

    pipeline = Pipeline(steps=[
        ("preprocessor", preprocessor),
        ("classifier", classifier)
    ])

    # 6. Exécution du Run MLflow
    with mlflow.start_run(run_name=run_name) as run:
        # Log des paramètres
        mlflow.log_params(params)

        # Entraînement
        pipeline.fit(X_train, y_train)

        # Évaluation sur le jeu de test
        y_pred = pipeline.predict(X_test)
        y_prob = pipeline.predict_proba(X_test)[:, 1]

        auc = roc_auc_score(y_test, y_prob)
        f1 = f1_score(y_test, y_pred)
        acc = accuracy_score(y_test, y_pred)

        metrics = {
            "auc": auc,
            "f1": f1,
            "accuracy": acc
        }
        mlflow.log_metrics(metrics)

        # Log du modèle avec signature et enregistrement dans le Model Registry
        signature = infer_signature(X_train, pipeline.predict(X_train))
        mlflow.sklearn.log_model(
            sk_model=pipeline,
            artifact_path="model",
            signature=signature,
            registered_model_name="churn-model",
            serialization_format=mlflow.sklearn.SERIALIZATION_FORMAT_CLOUDPICKLE
        )

        print("\n" + "="*50)
        print(f" Run MLflow terminé : {run_name}")
        print(f" Run ID : {run.info.run_id}")
        print(f" Modèle enregistré : churn-model")
        print(f" Paramètres : {params}")
        print(f" Métriques de test :")
        print(f"   - AUC      : {auc:.4f}")
        print(f"   - F1-Score : {f1:.4f}")
        print(f"   - Accuracy : {acc:.4f}")
        print("="*50 + "\n")

    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Entraînement et tracking MLflow pour Churn Télécom")
    parser.add_argument("--data", type=str, default="data/clean/clients_clean.csv", help="Chemin des données nettoyées")
    parser.add_argument("--model", type=str, choices=["logreg", "rf"], default="logreg", help="Type de modèle (logreg ou rf)")
    parser.add_argument("--C", type=float, default=1.0, help="Paramètre de régularisation pour LogisticRegression")
    parser.add_argument("--n_estimators", type=int, default=100, help="Nombre d'arbres pour RandomForest")
    parser.add_argument("--max_depth", type=str, default="None", help="Profondeur max pour RandomForest ('None' ou entier)")
    args = parser.parse_args()

    max_depth_val = None if args.max_depth == "None" or args.max_depth is None else int(args.max_depth)

    entrainer(
        data_path=args.data,
        model_type=args.model,
        C=args.C,
        n_estimators=args.n_estimators,
        max_depth=max_depth_val
    )
