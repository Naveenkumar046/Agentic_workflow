from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field
import logging
from router import classify_intent
from agentic import agent_manager

# Setup logging
logger = logging.getLogger(__name__)

app = FastAPI(title="Agentic API", version="1.0.0")

class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, example="What was the last incident?")

class QueryResponse(BaseModel):
    intent: str
    response: str

@app.post("/query", response_model=QueryResponse)
async def handle_query(request: QueryRequest):
    user_query = request.query
    
    try:
        # 1. Classify Intent
        # Note: If classify_intent is a heavy LLM call, make it async too
        intent = classify_intent(user_query)
        logger.info(f"Query: {user_query} | Classified Intent: {intent}")

        # 2. Route to appropriate agent
        if intent == "general":
            response = await agent_manager.get_general_response(user_query)
        elif intent in ["rag", "sql", "incident", "knowledge graph"]:
            response = await agent_manager.run_agent(intent, user_query)
        else:
            logger.warning(f"Fallback triggered for intent: {intent}")
            response = await agent_manager.get_general_response(user_query)

        return QueryResponse(intent=intent, response=response)

    except Exception as e:
        logger.error(f"Global error handler: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal Server Error")

@app.get("/health")
def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)