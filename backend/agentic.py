import os
import logging
from typing import List
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain.agents import AgentExecutor, create_react_agent
from langchain import hub
from langchain.tools import Tool

# Import your custom tools
from faiss import rag_tool
from neo4j import graph_tool
from excutesql import sql_tool
from mcpclient import opensearch_tool, sharepoint_tool, jira_tool

load_dotenv()

# Logging configuration
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger(__name__)

class AgentManager:
    def __init__(self):
        self.llm = ChatOpenAI(
            model="gpt-4o-mini", 
            temperature=0, 
            streaming=True
        )
        # Pull a standard prompt from LangChain Hub
        self.prompt = hub.pull("hwchase17/react")
        
        # Initialize specialized executors
        self.rag_executor = self._create_executor([rag_tool, graph_tool])
        self.kg_executor = self._create_executor([graph_tool])
        self.sql_executor = self._create_executor([sql_tool])
        self.incident_executor = self._create_executor([opensearch_tool])
        self.sharepoint_executor = self._create_executor([sharepoint_tool])
        self.jira_executor = self._create_executor([jira_tool])

    def _create_executor(self, tools: List[Tool]) -> AgentExecutor:
        agent = create_react_agent(self.llm, tools, self.prompt)
        return AgentExecutor(
            agent=agent, 
            tools=tools, 
            verbose=False, # Set to False in prod to save logs, or True for debugging
            handle_parsing_errors=True,
            max_iterations=5
        )

    async def get_general_response(self, query: str) -> str:
        # Using ainvoke for async support
        response = await self.llm.ainvoke(query)
        return response.content

    async def run_agent(self, agent_type: str, query: str) -> str:
        executors = {
            "rag": self.rag_executor,
            "sql": self.sql_executor,
            "incident": self.incident_executor,
            "sharepoint": self.sharepoint_executor,
            "jira": self.jira_executor,
            "knowledge graph": self.kg_executor
        }
        
        executor = executors.get(agent_type)
        if not executor:
            raise ValueError(f"Invalid agent type: {agent_type}")

        try:
            # invoke is the standard modern method
            result = await executor.ainvoke({"input": query})
            return result["output"]
        except Exception as e:
            logger.error(f"Error in {agent_type} agent: {str(e)}")
            return "I encountered an error processing your request."

# Singleton instance
agent_manager = AgentManager()