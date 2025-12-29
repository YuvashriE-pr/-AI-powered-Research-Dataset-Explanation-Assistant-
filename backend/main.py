from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="RAG Dataset Assistant")

# CORS setup for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For dev only
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    query: str
    history: Optional[List[dict]] = []

@app.get("/")
def read_root():
    return {"status": "ok", "message": "Backend is running"}

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="API Key not configured")

    content = await file.read()
    text_content = content.decode("utf-8") # Assumption: Text files
    
    # Store in RAG engine
    from rag_engine import store_document
    num_chunks = store_document(file.filename, text_content, api_key)
    
    return {"filename": file.filename, "status": "processed", "chunks": num_chunks}

@app.post("/chat")
async def chat(request: ChatRequest):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="API Key not configured")
    
    from rag_engine import query_rag
    response = query_rag(request.query, api_key)
    
    return {"response": response}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
