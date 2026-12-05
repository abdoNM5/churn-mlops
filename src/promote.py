import os
os.environ["MLFLOW_DISABLE_AGENT_HINT"] = "1"
import warnings
warnings.filterwarnings("ignore")
import joblib
import mlflow
import mlflow.sklearn
from mlflow.tracking import MlflowClient


def promouvoir_meilleur(experiment_name="churn-telecom", model_name="churn-model", tracking_uri="sqlite:///mlflow.db"):
    """
    Identifie le meilleur run selon la métrique AUC dans MLflow,
    retrouve la version du modèle enregistrée correspondante,
    et lui attribue l'alias 'champion'.
    """
    mlflow.set_tracking_uri(tracking_uri)
    client = MlflowClient(tracking_uri=tracking_uri)

    # 1. Récupérer l'expérience
    experiment = client.get_experiment_by_name(experiment_name)
    if experiment is None:
        raise ValueError(f"Expérience '{experiment_name}' introuvable.")

    # 2. Chercher les runs triés par AUC décroissante
    runs = client.search_runs(
        experiment_ids=[experiment.experiment_id],
        order_by=["metrics.auc DESC"],
        max_results=100
    )

    if not runs:
        raise ValueError(f"Aucun run trouvé pour l'expérience '{experiment_name}'.")

    meilleur_run = runs[0]
    meilleur_run_id = meilleur_run.info.run_id
    meilleure_auc = meilleur_run.data.metrics.get("auc", 0.0)

    # 3. Retrouver la version du modèle correspondant au meilleur run
    model_versions = client.search_model_versions(f"name='{model_name}'")
    version_cible = None
    for mv in model_versions:
        if mv.run_id == meilleur_run_id:
            version_cible = mv.version
            break

    # Si non trouvé par run_id exact, prendre la dernière version enregistrée
    if version_cible is None and model_versions:
        version_cible = sorted(model_versions, key=lambda v: int(v.version))[-1].version

    if version_cible is None:
        raise ValueError(f"Aucune version du modèle '{model_name}' trouvée dans le registre.")

    # 4. Attribuer l'alias 'champion'
    client.set_registered_model_alias(
        name=model_name,
        alias="champion",
        version=version_cible
    )

    print("\n" + "="*50)
    print(f" Promotion du Meilleur Modèle :")
    print(f"   - Run ID        : {meilleur_run_id}")
    print(f"   - Meilleure AUC : {meilleure_auc:.4f}")
    print(f"   - Modèle        : {model_name}")
    print(f"   - Version       : {version_cible}")
    print(f"   - Alias attribué: champion")
    print("="*50 + "\n")

    return version_cible, meilleure_auc


def exporter_champion(model_name="churn-model", output_path="model/model.joblib", tracking_uri="sqlite:///mlflow.db"):
    """
    Charge le modèle portant l'alias 'champion' depuis le registre MLflow
    et l'exporte au format joblib dans le dossier local 'model/'.
    """
    mlflow.set_tracking_uri(tracking_uri)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    champion_uri = f"models:/{model_name}@champion"
    print(f"Chargement du modèle champion depuis : {champion_uri} ...")
    model = mlflow.sklearn.load_model(champion_uri)

    joblib.dump(model, output_path)
    print(f" Modèle champion exporté avec succès vers : {output_path}\n")


if __name__ == "__main__":
    promouvoir_meilleur()
    exporter_champion()
