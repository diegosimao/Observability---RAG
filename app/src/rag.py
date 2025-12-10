import time
import random
from src.telemetry import tracer, meter

# Custom Metrics
request_counter = meter.create_counter("rag_requests_total", description="Total RAG requests")
token_counter = meter.create_counter("rag_tokens_consumed", description="Total LLM tokens consumed")

# New Histograms
retrieval_duration_hist = meter.create_histogram(
    "rag_retrieval_duration_seconds", 
    description="Duration of retrieval step",
    unit="s"
)
generation_duration_hist = meter.create_histogram(
    "rag_generation_duration_seconds", 
    description="Duration of LLM generation",
    unit="s"
) 
retrieval_score_hist = meter.create_histogram(
    "rag_retrieval_score", 
    description="Relevance score of retrieved documents"
)
faithfulness_score_hist = meter.create_histogram(
    "rag_faithfulness_score",
    description="Faithfulness score (0 or 1) judged by LLM"
)
relevance_score_hist = meter.create_histogram(
    "rag_relevance_score",
    description="Relevance score (0 or 1) judged by LLM"
)
feedback_counter = meter.create_counter(
    "rag_feedback_total",
    description="Total user feedback (positive/negative)"
)

from openai import OpenAI
import os
import numpy as np
from typing import List

class OpenAIRAG:
    def __init__(self):
        self.client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
        self.knowledge_base = self._load_documents()
        self.embeddings = self._precompute_embeddings()

    def _load_documents(self) -> List[str]:
        # Load from file, split by paragraphs
        file_path = os.path.join(os.path.dirname(__file__), "..", "data", "knowledge_base.txt")
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
            # Simple splitting by double newline to get paragraphs
            docs = [p.strip() for p in content.split("\n\n") if p.strip()]
            return docs
        except FileNotFoundError:
            return ["Observability is key.", "OpenTelemetry is cool."]

    def _get_embedding(self, text: str):
        response = self.client.embeddings.create(
            input=text,
            model="text-embedding-3-small"
        )
        return response.data[0].embedding

    def _precompute_embeddings(self):
        # In a real app, this would be in a Vector DB (Chroma, Pinecone, etc.)
        # Here we just compute in-memory on startup
        embeddings = []
        for doc in self.knowledge_base:
            embeddings.append(self._get_embedding(doc))
        return embeddings

    def _cosine_similarity(self, a, b):
        return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

    def retrieve(self, query: str):
        with tracer.start_as_current_span("rag_retrieval") as span:
            span.set_attribute("rag.query", query)
            start_time = time.time()
            
            # Embed query
            query_embedding = self._get_embedding(query)
            
            # Simple vector search
            scores = []
            for i, doc_embedding in enumerate(self.embeddings):
                score = self._cosine_similarity(query_embedding, doc_embedding)
                scores.append((score, self.knowledge_base[i]))
            
            # Sort by score descending
            scores.sort(key=lambda x: x[0], reverse=True)
            
            # Take top 1
            best_score, best_doc = scores[0]
            
            duration = time.time() - start_time
            
            # Record metrics
            retrieval_duration_hist.record(duration)
            retrieval_score_hist.record(best_score)
            
            span.set_attribute("rag.retrieved.doc_length", len(best_doc))
            span.set_attribute("rag.retrieved.score", best_score)
            span.add_event("Document Retrieved", attributes={"score": best_score, "preview": best_doc[:50]})
            
            return best_doc

    def generate(self, query: str, context: str):
        with tracer.start_as_current_span("rag_generation") as span:
            start_time = time.time()
            
            model = "gpt-3.5-turbo"
            messages = [
                {"role": "system", "content": "You are a helpful assistant. Use the provided context to answer the question."},
                {"role": "user", "content": f"Context: {context}\n\nQuestion: {query}"}
            ]
            
            response = self.client.chat.completions.create(
                model=model,
                messages=messages
            )
            
            answer = response.choices[0].message.content
            
            # Actual usage
            usage = response.usage
            input_tokens = usage.prompt_tokens
            output_tokens = usage.completion_tokens
            
            duration = time.time() - start_time
            
            span.set_attribute("gen_ai.usage.completion_tokens", output_tokens)
            span.set_attribute("gen_ai.usage.prompt_tokens", input_tokens)
            span.set_attribute("gen_ai.model", model)
            
            # Record metrics
            generation_duration_hist.record(duration)
            token_counter.add(input_tokens, {"model": model, "type": "input"})
            token_counter.add(output_tokens, {"model": model, "type": "output"})
            
            
            return answer

    def evaluate_quality(self, query: str, context: str, answer: str):
        """
        LLM Judge: Evaluates Faithfulness and Relevance.
        This runs in a separate span and ideally should be async.
        """
        with tracer.start_as_current_span("rag_evaluation") as span:
            try:
                # Faithfulness Check
                faith_prompt = f"Given the context: '{context}', is the answer: '{answer}' faithful to the context? Reply only YES or NO."
                faith_response = self.client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "user", "content": faith_prompt}],
                    temperature=0
                )
                faithfulness = 1.0 if "YES" in faith_response.choices[0].message.content.upper() else 0.0
                faithfulness_score_hist.record(faithfulness)
                span.set_attribute("rag.eval.faithfulness", faithfulness)

                # Relevance Check
                rel_prompt = f"Given the query: '{query}', is the answer: '{answer}' relevant? Reply only YES or NO."
                rel_response = self.client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "user", "content": rel_prompt}],
                    temperature=0
                )
                relevance = 1.0 if "YES" in rel_response.choices[0].message.content.upper() else 0.0
                relevance_score_hist.record(relevance)
                span.set_attribute("rag.eval.relevance", relevance)
                
            except Exception as e:
                print(f"Evaluation failed: {e}")
                span.record_exception(e)

    def record_feedback(self, vote: str):
        """
        Records user feedback (thumbs up/down)
        """
        if vote in ["positive", "negative"]:
            feedback_counter.add(1, {"type": vote})

    def query(self, user_query: str):
        request_counter.add(1)
        with tracer.start_as_current_span("rag_flow") as span:
            context = self.retrieve(user_query)
            answer = self.generate(user_query, context)
            
            # Run Evaluation (in real prod, do this async)
            self.evaluate_quality(user_query, context, answer)
            
            return {"query": user_query, "answer": answer, "context": context}

rag_engine = OpenAIRAG()
