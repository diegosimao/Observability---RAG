# RAG Observability "Golden Signals" 🔭
> **Production-grade observability pipeline for Retrieval-Augmented Generation (RAG) systems with OpenTelemetry, Prometheus, and Grafana.**

![Status](https://img.shields.io/badge/Status-Active-success)
![Python](https://img.shields.io/badge/Python-3.9+-blue)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--3.5-green)
![OpenTelemetry](https://img.shields.io/badge/OpenTelemetry-Instrumented-purple)

## 📸 Dashboard Preview

![RAG Golden Signals](dashboard.png)
*(Save your Grafana screenshot as `dashboard.png` in this folder)*

## 📋 Overview

This project demonstrates a **Machine Learning Engineering** architecture for monitoring LLM applications in production. Unlike simple wrappers, this system provides deep visibility into the RAG lifecycle using the **OpenTelemetry** standard.

It goes beyond basic metrics by implementing **Business & Quality KPIs**:
*   💰 **Cost Tracking**: Real-time financial monitoring of token usage.
*   ⚖️ **LLM-as-a-Judge**: Automated quality assurance (Faithfulness & Relevance) for every response.
*   👍 **User Feedback**: Human-in-the-loop metrics integrated with distributed traces.

## 🏗 Architecture

The system uses a microservices-based approach with a decoupled observability pipeline.

```mermaid
graph TD
    User([User]) -->|HTTP Request| API[FastAPI RAG Service]
    User -.->|Feedback| API
    
    subgraph "RAG Engine"
        API -->|Trace/Metrics| OTelSDK[OpenTelemetry SDK]
        API -->|Embed/Search| KnowledgeBase[(Vector Search)]
        API -->|Generate| OpenAI(OpenAI GPT-3.5)
        API -.->|Evaluate| Judge(OpenAI Judge)
    end
    
    subgraph "Observability Pipeline"
        OTelSDK -->|OTLP gRPC| Collector[OTel Collector]
        Collector -->|Metrics| Prometheus[Prometheus]
        Collector -->|Traces| Tempo[Grafana Tempo]
    end
    
    subgraph "Visualization"
        Grafana[Grafana] -->|Query| Prometheus
        Grafana -->|Query| Tempo
    end
```

## 🛠 Tech Stack

*   **Application**: Python, FastAPI, OpenAI API (Real RAG)
*   **Instrumentation**: OpenTelemetry (Manual Spans + Auto-Instrumentation)
*   **Collector**: OpenTelemetry Collector Contrib
*   **Metrics DB**: Prometheus
*   **Trace Store**: Grafana Tempo
*   **Visualization**: Grafana

## 🚀 Getting Started

### Prerequisites
*   Docker & Docker Compose
*   OpenAI API Key

### Installation

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/yourusername/rag-observability.git
    cd rag-observability
    ```

2.  **Configure API Key:**
    Open `docker-compose.yaml` and paste your OpenAI API Key:
    ```yaml
    environment:
      - OPENAI_API_KEY=sk-your-key-here
    ```

3.  **Start the Stack:**
    ```bash
    docker-compose up -d --build
    ```

4.  **Access the Dashboard:**
    *   **Grafana**: [http://localhost:3000/d/rag-golden-signals](http://localhost:3000/d/rag-golden-signals)
        *   User: `admin` / Password: `admin`
    *   **API Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)

## 📊 Key Metrics Implemented

### 1. Performance (Golden Signals)
*   **Latency P95**: Breakdown of Retrieval vs Generation duration.
*   **Traffic**: Requests per second (RPS).
*   **Saturation**: Token consumption rates (Input/Output).

### 2. Business (Cost)
*   **Estimated Cost**: financial cost calculation based on live token usage and model pricing.

### 3. Quality (AI Judge)
*   **Faithfulness**: Does the answer rely only on the retrieved context? (1.0 or 0.0)
*   **Relevance**: Did the answer address the user's question? (1.0 or 0.0)

### 4. Human Feedback
*   **User Satisfaction**: Ratio of Positive vs Negative feedback linked to specific execution traces.

## 📂 Project Structure

```text
.
├── app/                  # RAG Application Source Code
│   ├── src/              # Logic (rag.py, main.py, telemetry.py)
│   ├── data/             # Knowledge Base (knowledge_base.txt)
│   └── Dockerfile        # Container definition
├── config/               # Observability Infrastructure Config
│   ├── grafana/          # Dashboard & Datasource provisioning
│   ├── otel/             # Collector pipelines
│   └── prometheus/       # Scrape configs
├── docker-compose.yaml   # Infrastructure orchestration
└── test_request.py       # Load generator & verification script
```

---
*Built to demonstrate high-reliability AI Engineering practices.*
