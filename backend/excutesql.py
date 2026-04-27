import mysql.connector
from langchain.chat_models import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain.tools import tool
import os

openai_api_key = os.getenv("OPENAI_API_KEY")

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=openai_api_key)

sql_prompt = PromptTemplate(
    input_variables=["query", "schema"],
    template="""
Convert the user query to a SQL query based on the schema.

Schema: {schema}

Query: {query}

SQL:
"""
)

schema = "Table: evaluation_results (usecase TEXT, run TEXT, score FLOAT, temperature FLOAT, tokens INTEGER, latency FLOAT)"

sql_chain = LLMChain(llm=llm, prompt=sql_prompt)

def retrieve_sql_results(sql_query):
    conn = mysql.connector.connect(
        host='localhost',
        user='root',
        password='',
        database='evaluation_results'
    )
    cursor = conn.cursor()
    cursor.execute(sql_query)
    results = cursor.fetchall()
    conn.close()
    return results

@tool
def sql_tool(query: str) -> str:
    """Convert user query to SQL and execute."""
    sql_query = sql_chain.run(query=query, schema=schema)
    results = retrieve_sql_results(sql_query.strip())
    return str(results)
