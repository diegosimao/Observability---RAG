import urllib.request
import json
import time
import sys
import random

def send_feedback(trace_id):
    url = "http://localhost:8000/feedback"
    vote = random.choice(["positive", "positive", "negative"]) # Bias towards positive
    payload = {
        "trace_id": trace_id,
        "vote": vote
    }
    data = json.dumps(payload).encode('utf-8')
    try:
        req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req) as response:
            print(f"👍 Feedback enviado: {vote}")
    except Exception as e:
        print(f"❌ Erro ao enviar feedback: {e}")

def test_rag_api():
    url = "http://localhost:8000/ask"
    print(f"🚀 Iniciando teste do RAG API...")
    print(f"📡 Conectando em {url}...")

    payload = {
        "query": "O que é OpenTelemetry?"
    }
    data = json.dumps(payload).encode('utf-8')

    try:
        start_time = time.time()
        req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json'})
        
        with urllib.request.urlopen(req) as response:
            body = response.read().decode('utf-8')
            result = json.loads(body)
            
        elapsed = time.time() - start_time
        
        print(f"✅ Sucesso! Resposta recebida em {elapsed:.2f}s")
        print("-" * 50)
        print(f"🤖 Pergunta: {result.get('query')}")
        print(f"📝 Resposta: {result.get('answer')}")
        print(f"📚 Contexto: {result.get('context')}")
        print(f"🆔 Trace ID: {result.get('trace_id')}")
        print("-" * 50)
        
        # Send random feedback
        if result.get("trace_id"):
            send_feedback(result.get("trace_id"))
            
        print("📊 Agora verifique o Grafana em http://localhost:3000")

    except urllib.error.URLError as e:
        print(f"❌ Erro ao conectar na API: {e}")
        print("Certifique-se que o Docker está rodando: 'docker compose up -d'")
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")

if __name__ == "__main__":
    test_rag_api()
