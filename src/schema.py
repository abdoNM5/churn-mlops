"""Contrat de données Pandera pour les données clients télécom propres."""
import pandera.pandas as pa
from pandera.errors import SchemaErrors

# Schéma Pandera pour les données nettoyées et conformes
schema_propre = pa.DataFrameSchema(
    columns={
        "client_id": pa.Column(
            str,
            unique=True,
            nullable=False,
            description="Identifiant unique du client",
        ),
        "anciennete_mois": pa.Column(
            pa.Int,
            pa.Check.ge(0),
            nullable=False,
            description="Ancienneté en mois (valeur positive ou nulle)",
        ),
        "contrat": pa.Column(
            str,
            pa.Check.isin(["Mensuel", "Annuel", "Biennal"]),
            nullable=False,
            description="Type de contrat valide",
        ),
        "forfait": pa.Column(
            str,
            pa.Check.isin(["Prepaye", "Postpaye", "Pro"]),
            nullable=False,
            description="Formule tarifaire valide",
        ),
        "region": pa.Column(
            str,
            pa.Check.isin(["Nord", "Centre", "Sud", "Oriental"]),
            nullable=False,
            description="Région géographique valide",
        ),
        "charges_mensuelles": pa.Column(
            float,
            pa.Check.ge(0.0),
            nullable=False,
            description="Montant des charges mensuelles (valeur positive)",
        ),
        "data_go_mois": pa.Column(
            float,
            pa.Check.ge(0.0),
            nullable=False,
            description="Consommation internet mensuelle en Go (valeur positive)",
        ),
        "nb_appels_service_client": pa.Column(
            pa.Int,
            pa.Check.ge(0),
            nullable=False,
            description="Nombre d'appels au service client",
        ),
        "churn": pa.Column(
            pa.Int,
            pa.Check.isin([0, 1]),
            nullable=False,
            description="Indicateur binaire de résiliation (0 ou 1)",
        ),
    },
    strict=True,  # Aucune colonne supplémentaire non autorisée
    coerce=False,
)


def valider_donnees(df, lazy: bool = True):
    """Valide un DataFrame contre le schéma Pandera.
    
    Retourne le DataFrame si valide, sinon lève SchemaErrors avec le détail des violations.
    """
    return schema_propre.validate(df, lazy=lazy)

