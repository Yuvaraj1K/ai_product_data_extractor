from typing import Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from app.database import SpecDatabase
from app.extractor_agent import extract_product_spec
from app.ingestion import chunk_text
from app.models import QueryRequest
from app.rag_retriever import SimpleRAGRetriever

app = FastAPI(title="AI Product Data Extractor & RAG Agent")
db = SpecDatabase()
retriever = SimpleRAGRetriever()


class ExtractPayload(BaseModel):
    raw_text: str


@app.post("/extract")
def extract_and_store(payload: ExtractPayload):
    result = extract_product_spec(payload.raw_text)
    db.upsert_result(result)
    retriever.add_document(result.spec.part_id, chunk_text(payload.raw_text))
    return result.model_dump()


@app.get("/specs")
def get_specs(needs_review: Optional[bool] = None):
    return {"items": db.list_specs(needs_review=needs_review)}


@app.post("/specs/{part_id}/approve")
def approve_spec(part_id: str):
    if not db.approve_spec(part_id):
        raise HTTPException(status_code=404, detail="Part ID not found")
    return {"part_id": part_id, "status": "approved", "needs_review": False}


@app.post("/query")
def query_specs(req: QueryRequest):
    matches = retriever.search(req.question, top_k=req.top_k)
    return {"question": req.question, "matches": matches}


@app.get("/")
def root():
    return {
        "name": "AI Product Data Extractor & RAG Agent",
        "docs": "/docs",
        "specs": "/specs",
    }
