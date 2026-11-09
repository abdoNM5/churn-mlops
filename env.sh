#!/bin/bash
# Configuration de l'environnement Airflow pour churn-mlops
export AIRFLOW_HOME=$PWD/airflow
export AIRFLOW__CORE__DAGS_FOLDER=$PWD/dags
export AIRFLOW__CORE__LOAD_EXAMPLES=False

echo "Variables Airflow configurées :"
echo " - AIRFLOW_HOME = $AIRFLOW_HOME"
echo " - AIRFLOW__CORE__DAGS_FOLDER = $AIRFLOW__CORE__DAGS_FOLDER"
echo " - AIRFLOW__CORE__LOAD_EXAMPLES = $AIRFLOW__CORE__LOAD_EXAMPLES"
