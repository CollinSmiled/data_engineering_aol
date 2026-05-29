from airflow import DAG
from airflow.providers.standard.operators.bash import BashOperator
from datetime import datetime, timedelta

default_args = {
    "owner":            "airflow",
    "retries":          1,
    "retry_delay":      timedelta(minutes=5),
    "email_on_failure": False,
}

with DAG(
    dag_id="superstore_etl",
    default_args=default_args,
    description="Superstore ETL — extract, transform, load to Supabase",
    schedule="0 6 * * *",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["etl", "superstore"],
) as dag:

    run_pipeline = BashOperator(
        task_id="run_pipeline",
        bash_command=(
            "cd '/mnt/d/Sem 4/Data Engineering/aol/superstore_etl' && "
            "python3 etl/main.py"
        ),
    )