
To connect MySQL to Kafka so that it automatically creates topics and streams data, you use Debezium. Debezium acts as the "bridge."
Here is exactly how the connection is configured and how the topic names are generated.

1. Configure MySQL (The Source)
MySQL must be told to record every change (Insert, Update, Delete) into its "Binary Log" (binlog).
In your MySQL config file (my.cnf or mysqld.cnf):
code
Ini
[mysqld]
server-id         = 111
log-bin           = mysql-bin
binlog_format     = row
binlog_row_image  = full
expire_logs_days  = 10

Create a user for Debezium to read the logs:

SQL
CREATE USER 'debezium'@'%' IDENTIFIED BY 'dbz';
GRANT SELECT, RELOAD, SHOW DATABASES, REPLICATION SLAVE, REPLICATION CLIENT ON *.* TO 'debezium'@'%';
FLUSH PRIVILEGES;

2. Configure the Debezium Connector (The Bridge)
Debezium runs as a service (Kafka Connect). You tell it to watch your MySQL DB by sending a JSON configuration to its API (usually at http://localhost:8083/connectors).
Example Configuration (The "Connection"):
code
JSON
{
  "name": "mysql-connector",
  "config": {
    "connector.class": "io.debezium.connector.mysql.MySqlConnector",
    "database.hostname": "localhost",
    "database.port": "3306",
    "database.user": "debezium",
    "database.password": "dbz",
    "database.server.id": "111",
    "topic.prefix": "dbserver1", 
    "database.include.list": "evaluation_results",
    "table.include.list": "evaluation_results.evaluation_results",
    "schema.history.internal.kafka.bootstrap.servers": "kafka:9092",
    "schema.history.internal.kafka.topic": "schema-changes.evaluation"
  }
}

3. How Kafka Topic Names are Created

You don't need to create the topic manually. Debezium creates it automatically using this pattern:

topic.prefix . database_name . table_name

Based on the JSON above:

Topic Prefix: dbserver1
Database: evaluation_results
Table: evaluation_results

Resulting Topic Name: dbserver1.evaluation_results.evaluation_results

4. How the Python Code Consumes It

In your cdc_worker.py, you simply point to that generated topic name:

Python
from kafka import KafkaConsumer
import json

consumer = KafkaConsumer(
    'dbserver1.evaluation_results.evaluation_results', # This matches the pattern above
    bootstrap_servers=['localhost:9092'],
    auto_offset_reset='earliest',
    value_deserializer=lambda x: json.loads(x.decode('utf-8'))
)