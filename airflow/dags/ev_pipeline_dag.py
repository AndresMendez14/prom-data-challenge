"""Airflow DAG for the EV Population data pipeline."""

from datetime import datetime

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator

default_args = {
    "owner": "data-eng",
    "start_date": datetime(2024, 1, 1),
    "retries": 1,
}

with DAG(
    dag_id="ev_population_pipeline",
    default_args=default_args,
    description="ETL pipeline: Extract CSV -> Load Bronze -> DBT Transform -> Gold",
    schedule="@once",
    catchup=False,
    tags=["ev", "pipeline"],
) as dag:

    extract = PythonOperator(
        task_id="extract_csv",
        python_callable=lambda: __import__("src.extract", fromlist=["extract"]).extract(),
    )

    load = PythonOperator(
        task_id="load_bronze",
        python_callable=lambda: __import__("src.load", fromlist=["load"]).load(),
    )

    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command="cd /opt/airflow/dbt_ev && dbt run",
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command="cd /opt/airflow/dbt_ev && dbt test",
    )

    extract >> load >> dbt_run >> dbt_test
