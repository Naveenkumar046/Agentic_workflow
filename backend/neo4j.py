from neo4j import GraphDatabase
from langchain.tools import tool
from langchain.chat_models import ChatOpenAI
import os
# Assuming MCP SharePoint connector
from mcp.connectors.sharepoint import SharePointConnector

openai_api_key = os.getenv("OPENAI_API_KEY")

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=openai_api_key)

# Neo4j connection
driver = GraphDatabase.driver("bolt://localhost:7687", auth=(os.getenv("NEO4J_USERNAME"), os.getenv("NEO4J_PASSWORD")))

# SharePoint connector
sharepoint = SharePointConnector(site_url="https://your-sharepoint-site.sharepoint.com", client_id="your-client-id", client_secret="your-client-secret")

def run_cypher(query):
    with driver.session() as session:
        result = session.run(query)
        return [record for record in result]

# Function to extract entities and relations using LLM
def extract_entities_relations(text):
    prompt = f"Extract entities and relations from the following text:\n{text}\n\nOutput in format: Entities: [list], Relations: [list of triples (entity1, relation, entity2)]"
    response = llm.predict(prompt)
    # Parse response (simplified)
    return response

# Fetch real-time data from SharePoint
def fetch_sharepoint_data():
    # Example: fetch documents from a list
    data = sharepoint.get_list_items("Documents")
    text_data = " ".join([item['Title'] + " " + item.get('Description', '') for item in data])
    return text_data

# Ingest data
def ingest_data():
    text = fetch_sharepoint_data()
    entities_relations = extract_entities_relations(text)
    # Generate Cypher query
    cypher = f"CREATE {entities_relations}"  # Simplified
    run_cypher(cypher)

# Call ingest_data to create graph from real-time data
ingest_data()

@tool
def graph_tool(query: str) -> str:
    """Query the knowledge graph for relations and entities."""
    cypher_query = f"MATCH (n)-[r]->(m) WHERE n.name CONTAINS '{query}' RETURN n, r, m LIMIT 10"
    results = run_cypher(cypher_query)
    return str(results)