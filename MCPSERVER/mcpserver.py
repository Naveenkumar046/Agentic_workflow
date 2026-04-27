import os
from typing import List, Dict, Any

from jira import JIRA
from office365.runtime.auth.client_credential import ClientCredential
from office365.sharepoint.client_context import ClientContext

from mcp.server.fastmcp import FastMCP
from sentence_transformers import SentenceTransformer
from opensearchpy import OpenSearch

# ========================= CONFIGURATION =========================

model = SentenceTransformer('all-MiniLM-L6-v2')
mcp = FastMCP("jira_tool")

# ------------------- OpenSearch -------------------
OPENSEARCH_HOST = os.getenv("OPENSEARCH_HOST", "localhost")
OPENSEARCH_PORT = int(os.getenv("OPENSEARCH_PORT", 9200))
OPENSEARCH_USER = os.getenv("OPENSEARCH_USER", "admin")
OPENSEARCH_PASSWORD = os.getenv("OPENSEARCH_PASSWORD", "")

client = OpenSearch(
    hosts=[{'host': OPENSEARCH_HOST, 'port': OPENSEARCH_PORT, 'scheme': 'http'}],
    http_auth=(OPENSEARCH_USER, OPENSEARCH_PASSWORD),
    verify_certs=False,
    ssl_show_warn=False,
    sniff_on_start=False,
    sniff_on_connection_fail=False
)

INDEX_NAME = "incident_data_v7"

# ------------------- Jira -------------------
JIRA_SERVER = os.getenv("JIRA_SERVER")
JIRA_EMAIL = os.getenv("JIRA_EMAIL")
JIRA_API_TOKEN = os.getenv("JIRA_API_TOKEN")

jira_client = None
if JIRA_SERVER and JIRA_EMAIL and JIRA_API_TOKEN:
    try:
        jira_client = JIRA(server=JIRA_SERVER, basic_auth=(JIRA_EMAIL, JIRA_API_TOKEN))
        print("✓ Jira client initialized")
    except Exception as e:
        print(f"⚠️ Jira init failed: {e}")

# ------------------- SharePoint -------------------
SP_SITE_URL = os.getenv("SP_SITE_URL")
SP_CLIENT_ID = os.getenv("SP_CLIENT_ID")
SP_CLIENT_SECRET = os.getenv("SP_CLIENT_SECRET")

sp_ctx = None
if SP_SITE_URL and SP_CLIENT_ID and SP_CLIENT_SECRET:
    try:
        credentials = ClientCredential(SP_CLIENT_ID, SP_CLIENT_SECRET)
        sp_ctx = ClientContext(SP_SITE_URL).with_credentials(credentials)
        print("✓ SharePoint client initialized")
    except Exception as e:
        print(f"⚠️ SharePoint init failed: {e}")


# ========================= TOOLS =========================

@mcp.tool()
async def opensearch_tool(
    user_query: str,
    top_k: int = 5,
    min_score: float = 0.15
) -> List[Dict[str, Any]]:
    """Perform semantic (vector) search on incident data using OpenSearch."""
    try:
        query_vector = model.encode(user_query).tolist()

        query_body = {
            "size": top_k,
            "query": {
                "knn": {
                    "combined_vector": {
                        "vector": query_vector,
                        "k": top_k
                    }
                }
            },
            "_source": [
                "record_id", "title", "description",
                "status", "priority", "created_at"
            ]
        }

        response = client.search(index=INDEX_NAME, body=query_body)
        hits = response.get('hits', {}).get('hits', [])

        results = []
        for hit in hits:
            score = hit.get('_score', 0.0)
            if score < min_score:
                continue

            doc = hit.get('_source', {})
            results.append({
                "id": doc.get("record_id"),
                "score": round(score, 4),
                "title": doc.get("title"),
                "description": doc.get("description"),
                "status": doc.get("status"),
                "priority": doc.get("priority")
            })

        return results if results else [{"message": "No relevant incidents found."}]

    except Exception as e:
        return [{"error": f"OpenSearch search failed: {str(e)}"}]


@mcp.tool()
async def get_weather(city: str = "Sydney") -> Dict[str, Any]:
    """Get current weather information for a city."""
    try:
        api_key = os.getenv("OPENWEATHER_API_KEY")
        if not api_key:
            return {"error": "OPENWEATHER_API_KEY not configured"}

        url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric"
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        return {
            "city": city,
            "temperature": data["main"]["temp"],
            "feels_like": data["main"]["feels_like"],
            "description": data["weather"][0]["description"],
            "humidity": data["main"]["humidity"]
        }
    except Exception as e:
        return {"error": f"Weather API error: {str(e)}"}


@mcp.tool()
async def jira_search_issues(
    jql: str = "project = INC AND status != Done ORDER BY created DESC",
    max_results: int = 10
) -> List[Dict[str, Any]]:
    """Search Jira issues using JQL query."""
    if not jira_client:
        return [{"error": "Jira is not configured. Check environment variables."}]

    try:
        issues = jira_client.search_issues(
            jql_str=jql,
            maxResults=max_results,
            fields="summary,status,priority,assignee,created"
        )

        return [{
            "key": issue.key,
            "summary": issue.fields.summary,
            "status": getattr(issue.fields.status, 'name', None),
            "priority": getattr(issue.fields.priority, 'name', None),
            "assignee": getattr(issue.fields.assignee, 'displayName', None) if issue.fields.assignee else None,
            "created": issue.fields.created
        } for issue in issues]

    except Exception as e:
        return [{"error": f"Jira search failed: {str(e)}"}]


@mcp.tool()
async def sharepoint_list_files(
    library_name: str = "Shared Documents",
    folder_path: str = "",
    top: int = 20
) -> List[Dict[str, Any]]:
    """List files from a SharePoint document library."""
    if not sp_ctx:
        return [{"error": "SharePoint is not configured. Check environment variables."}]

    try:
        doc_lib = sp_ctx.web.lists.get_by_title(library_name)
        sp_ctx.load(doc_lib)
        sp_ctx.execute_query()

        items = doc_lib.items.top(top)
        if folder_path:
            items = items.filter(f"FileDirRef eq '{folder_path}'")

        sp_ctx.load(items, ["FileLeafRef", "FileRef", "FileSystemObjectType", "Modified"])
        sp_ctx.execute_query()

        results = []
        for item in items:
            results.append({
                "name": item.properties.get("FileLeafRef"),
                "path": item.properties.get("FileRef"),
                "type": "Folder" if item.properties.get("FileSystemObjectType") == 1 else "File",
                "modified": item.properties.get("Modified")
            })
        return results

    except Exception as e:
        return [{"error": f"SharePoint error: {str(e)}"}]


# ========================= START SERVER =========================

if __name__ == "__main__":
    print("🚀 Starting MCP Server (Jira + SharePoint + OpenSearch)")
    print(f"   OpenSearch Index : {INDEX_NAME}")
    print(f"   Jira Enabled     : {bool(jira_client)}")
    print(f"   SharePoint Enabled: {bool(sp_ctx)}")
    print("   Listening on http://0.0.0.0:5001")

    mcp.run(transport="streamable-http", host="0.0.0.0", port=5001)




# import os
# import requests
# from jira import JIRA
# from mcp.server.fastmcp import FastMCP
# from sentence_transformers import SentenceTransformer
# from opensearchpy import OpenSearch, helpers

# model = SentenceTransformer('all-MiniLM-L6-v2')
# mcp = FastMCP("jira_tool")

# client = OpenSearch(
#             hosts=[{'host':'' , 'port': 9200, 'scheme': 'http'}],
#             http_auth=('admin', ""), 
#             verify_certs=False,
#             ssl_show_warn=False,
#             sniff_on_start=False,
#             sniff_on_connection_fail=False
#         )

# index = "incident_data_v7"

# @mcp.tool()
# async def semantic_opensearch_tool(user_query: str, top_k: int = 5, min_score: float = 0.1):
#     """Search incident data for a term using Opensearch."""
#     try:
#         query_vector = model.encode(user_query).tolist()
        
#         # 2. Construct the k-NN Query
#         query_body = {
#             "size": top_k,
#             "query": {
#                 "knn": {
#                     "combined_vector": {
#                         "vector": query_vector,
#                         "k": top_k
#                     }
#                 }
#             },
#             # We fetch specific fields to keep the output clean
#             "_source": [
#                 "record_id", 
#                 "title", 
#                 "description", 
#                 "status", 
#                 "priority", 
#                 "created_at"
#             ]
#         }
        
#         # 3. Execute Search
#         response = client.search(index=index, body=query_body)
#         hits = response['hits']['hits']
        
#         results = []
        
#         if not hits:
#             print("No results found.")
#             return results

#         # 4. Process and Display Results
#         for hit in hits:
#             score = hit['_score']
#             doc = hit['_source']
            
#             # Optional: Filter out low relevance results
#             # (Note: Scores in OpenSearch/Lucene usually range 0 to 1 for L2 space)
#             if score < min_score:
#                 continue
                
#             print(f"[{score:.4f}] {doc['record_id']} ({doc['status']}): {doc['title']}")
#             results.append({
#                 "id": doc['record_id'],
#                 "score": score,
#                 "title": doc['title'],
#                 "description": doc['description'],
#                 "status": doc['status']
#             })
            
#         return results
#     except Exception as e:
#         print(f"Error during search: {e}")
#         return {"error": str(e)}
        
# @mcp.tool()
# async def get_weather(city: str = "New York"):
#     """Get weather details."""
#     try:
#         api_key = os.getenv("OPENWEATHER_API_KEY")
        
#         url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}"
#         response = requests.get(url)
#         data = response.json()
#         return {
#             "city": city,
#             "temperature": data["main"]["temp"],
#             "description": data["weather"][0]["description"]
#         }
       
#     except Exception as e:
#         return {"error": str(e)}



# @mcp.tool()
# def incident_tool(query: str) -> str:
#     """Search incident data using OpenSearch."""
#     import asyncio
#     loop = asyncio.new_event_loop()
#     asyncio.set_event_loop(loop)
#     results = loop.run_until_complete(semantic_opensearch_tool(query))
#     return str(results)
    


# if __name__ == "__main__":
#     # Transport: streamable-http for local hosting
#     mcp.run(transport="streamable-http", host="0.0.0.0", port=5001)