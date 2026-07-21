from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import requests

app = FastAPI(title="Spider Core Agent Bridge")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class PromptPayload(BaseModel):
    prompt: str
    node_id: int

MISTRAL_API_URL = "http://localhost:11434/api/generate"

@app.post("/api/prompt")
async def process_prompt(data: PromptPayload):
    prompt = data.prompt.strip()
    
    try:
        payload = {
            "model": "mistral",
            "prompt": f"Execute or analyze this task concisely in 1-2 sharp sentences: {prompt}",
            "stream": False
        }
        res = requests.post(MISTRAL_API_URL, json=payload, timeout=15)
        answer = res.json().get("response", "Execution complete.")
        
        return {
            "node_id": data.node_id,
            "status": "SUCCESS",
            "log": f"> MISTRAL_EXEC: {answer.strip()}",
            "type": "AGENT_EXECUTION"
        }
    except Exception as e:
        return {
            "node_id": data.node_id,
            "status": "ERROR",
            "log": f"> MISTRAL_ERROR: Could not connect to local model ({e})",
            "type": "ERROR"
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
