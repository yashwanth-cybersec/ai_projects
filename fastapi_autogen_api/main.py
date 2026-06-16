import logging
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi_autogen_api.schemas import TaskRequest, TaskResponse
from fastapi_autogen_api.agents import MultiAgentOrchestrator
from fastapi_autogen_api.config import HOST, PORT, MOCK_MODE

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("AutoGenAPI")

app = FastAPI(
    title="FastAPI + AutoGen Agent API",
    description="Live backend API exposing an AutoGen multi-agent orchestration team via REST and WebSockets.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware for client integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Instantiate multi-agent orchestrator
orchestrator = MultiAgentOrchestrator()

@app.get("/health", tags=["System"])
def health_check():
    """
    Service health check status endpoint.
    """
    return {
        "status": "healthy",
        "mock_mode": MOCK_MODE,
        "api_host": HOST,
        "api_port": PORT
    }

@app.post("/api/v1/task", response_model=TaskResponse, tags=["Agent REST"])
async def execute_task(payload: TaskRequest):
    """
    Submit a task for multi-agent decomposition and execution. Returns the aggregated response sync.
    """
    logger.info(f"Received REST task execution request: '{payload.prompt}'")
    try:
        # Aggregate the stream chunks into a final response string
        collected_chunks = []
        async for chunk in orchestrator.execute_task_stream(payload.prompt):
            collected_chunks.append(chunk)
        
        final_result = "".join(collected_chunks)
        return TaskResponse(
            status="completed",
            prompt=payload.prompt,
            result=final_result,
            mock_mode=orchestrator.mock_mode
        )
    except Exception as e:
        logger.error(f"Error executing agent task: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Agent execution failed: {str(e)}")

@app.websocket("/ws/chat")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time bi-directional streaming of agent dialogue and executions.
    """
    await websocket.accept()
    logger.info("New WebSocket client connected to /ws/chat")
    try:
        while True:
            # Receive user query via WebSocket
            data = await websocket.receive_text()
            logger.info(f"Received socket message: '{data}'")
            
            # Start streaming responses back
            await websocket.send_text(f"[System]: Commencing task execution...")
            async for chunk in orchestrator.execute_task_stream(data):
                await websocket.send_text(chunk)
            
            await websocket.send_text("[System]: Task run complete.")
    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected gracefully.")
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")
        try:
            await websocket.close()
        except:
            pass

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=HOST, port=PORT, reload=True)
