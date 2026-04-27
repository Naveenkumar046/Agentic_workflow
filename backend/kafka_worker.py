from kafka import KafkaConsumer
import json
from faissindex import store_rag

# Configuration
KAFKA_TOPIC = "dbserver1.evaluation_results.evaluation_results" # Debezium topic format
KAFKA_BOOTSTRAP_SERVERS = ['localhost:9092']

consumer = KafkaConsumer(
    KAFKA_TOPIC,
    bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
    value_deserializer=lambda m: json.loads(m.decode('utf-8'))
)

print("Listening for SQL changes via Debezium...")

for message in consumer:
    payload = message.value.get('payload', {})
    after_data = payload.get('after') # This is the new row data
    op = payload.get('op') # c = create, u = update
    
    if op in ['c', 'u'] and after_data:
        # Convert SQL Row to Textual Format for FAISS
        content = (
            f"Evaluation Result for {after_data['usecase']}: "
            f"Run {after_data['run']} achieved a score of {after_data['score']} "
            f"with latency {after_data['latency']}s using temperature {after_data['temperature']}."
        )
        
        metadata = {
            "source": "mysql_cdc",
            "usecase": after_data['usecase'],
            "run": after_data['run']
        }
        
        # Update FAISS
        store_rag(content, metadata)