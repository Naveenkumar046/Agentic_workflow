from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from neo4j import ingest_data

default_args = {
    'owner': 'airflow',
    'depends_on_past': False,
    'start_date': datetime(2023, 1, 1),
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

dag = DAG(
    'neo4j_graph_ingestion',
    default_args=default_args,
    description='DAG to ingest data from SharePoint and create Neo4j graph',
    schedule_interval=timedelta(days=1),
    catchup=False,
)

ingest_task = PythonOperator(
    task_id='ingest_sharepoint_data',
    python_callable=ingest_data,
    dag=dag,
)

ingest_task