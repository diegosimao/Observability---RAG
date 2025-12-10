from fastapi import FastAPI
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from src.rag import rag_engine
from pydantic import BaseModel
from opentelemetry import trace

app = FastAPI(title="RAG Observability Demo", version="1.0.0")

# Auto-instrument FastAPI
FastAPIInstrumentor.instrument_app(app)

class QueryRequest(BaseModel):
    query: str

class FeedbackRequest(BaseModel):
    trace_id: str
    vote: str # "positive" or "negative"

@app.get("/")
def read_root():
    return {"status": "ok", "service": "rag-observability"}

@app.post("/ask")
def ask(request: QueryRequest):
    # Get current trace id to return to client
    span = trace.get_current_span()
    trace_id = format(span.get_span_context().trace_id, "032x")
    
    result = rag_engine.query(request.query)
    result["trace_id"] = trace_id
    return result

@app.post("/feedback")
def feedback(request: FeedbackRequest):
    rag_engine.record_feedback(request.vote)
    return {"status": "received", "vote": request.vote}
