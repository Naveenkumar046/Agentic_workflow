# mcpserver.py
import asyncio
from langchain.tools import Tool
from mcp.client.sse import sse_client
from mcp.client.session import ClientSession

def run_mcp_opensearch_tool(query: str) -> str:
    """Synchronous wrapper that connects to the MCP server and runs the tool."""
    
    async def _mcp_call():
        mcp_url = "http://localhost:5001/sse"
        try:
            # Connect to the MCP Server
            async with sse_client(mcp_url) as streams:
                async with ClientSession(streams[0], streams[1]) as session:
                    await session.initialize()
                    
                    # Call the tool by the name defined in the FastMCP server
                    # FastMCP uses the exact function name from the server file
                    result = await session.call_tool(
                        "opensearch_tool", 
                        arguments={"query": query}
                    )
                    
                    # Return the text response
                    return result.content[0].text
        except Exception as e:
            return f"Failed to connect to MCP Server: {str(e)}"

    # Run the async MCP call inside a synchronous LangChain environment
    return asyncio.run(_mcp_call())

def run_mcp_sheet_tool(query: str) -> str:
    """Synchronous wrapper for a hypothetical spreadsheet tool."""
    
    async def _mcp_call():
        mcp_url = "http://localhost:5001/sse"
        try:
            async with sse_client(mcp_url) as streams:
                async with ClientSession(streams[0], streams[1]) as session:
                    await session.initialize()
                    result = await session.call_tool(
                        "sharepoint_list_files", 
                        arguments={"query": query}
                    )
                    return result.content[0].text
        except Exception as e:
            return f"Failed to connect to MCP Server: {str(e)}"

    return asyncio.run(_mcp_call())

def run_mcp_jira_tool(query: str) -> str:
    """Synchronous wrapper for a hypothetical Jira tool."""
    
    async def _mcp_call():
        mcp_url = "http://localhost:5001/sse"
        try:
            async with sse_client(mcp_url) as streams:
                async with ClientSession(streams[0], streams[1]) as session:
                    await session.initialize()
                    result = await session.call_tool(
                        "jira_search_issues", 
                        arguments={"query": query}
                    )
                    return result.content[0].text
        except Exception as e:
            return f"Failed to connect to MCP Server: {str(e)}"

    return asyncio.run(_mcp_call())


# Export this exactly like your other tools (rag_tool, sql_tool, etc.)

def opensearch_tool():
    return Tool(
        name="Incident_Search_Tool",
        description="Useful for searching IT incident data, tickets, and status. Input should be a search query string.",
        func=run_mcp_opensearch_tool
    )

def sharepoint_tool():
    return Tool(
        name="SharePoint_List_Files",   
        description="Useful for listing files in a SharePoint directory. Input should be the directory path or search query.",
        func=run_mcp_sheet_tool
    )

def jira_tool():
    return Tool(
        name="Jira_Search_Issues",
        description="Useful for searching Jira issues. Input should be a search query string.",
        func=run_mcp_jira_tool
    )

