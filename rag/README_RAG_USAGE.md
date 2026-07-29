# RAG Pipeline Usage Guide

## Overview

The RAG (Retrieval-Augmented Generation) pipeline combines semantic search with LLM-powered analysis to provide intelligent root cause analysis for system anomalies.

## Architecture

```
┌─────────────────┐
│ Anomaly Query   │
│ (text input)    │
└────────┬────────┘
         │
         ▼
┌─────────────────────────┐
│ 1. Generate Embedding   │
│    (Sentence-Transform) │
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│ 2. Retrieve Similar     │
│    (ChromaDB k-NN)      │
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│ 3. Build RAG Prompt     │
│    (Query + Context)    │
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│ 4. Generate RCA         │
│    (Perplexity API)     │
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│ Root Cause Analysis     │
│ (structured JSON)       │
└─────────────────────────┘
```

## Files

### Core Pipeline
- **`rag_pipeline.py`**: Main RAG pipeline implementation
  - `RAGPipeline`: Complete pipeline class
  - `initialize()`: Load ChromaDB, embeddings, API
  - `query()`: End-to-end RCA generation
  - `retrieve_similar_anomalies()`: Vector search
  - `build_rag_prompt()`: Context-aware prompt engineering
  - `generate_rca()`: Perplexity API integration

### Data Preparation
- **`create_seed_knowledge_base.py`**: 10 production-realistic anomaly patterns
- **`generate_embeddings.py`**: Generate 384D embeddings
- **`store_in_chromadb.py`**: Store embeddings in vector DB
- **`load_anomalies.py`**: Load Phase 3 model predictions (optional)

### Knowledge Base
- **`anomaly_contexts.json`**: Seed anomaly patterns (10 incidents)
- **`embeddings/`**: Pre-computed embeddings and metadata
- **`vector_store/`**: ChromaDB persistent storage

## Quick Start

### Prerequisites

```bash
# 1. Install dependencies (if not already done)
pip install -r requirements-phase4-minimal.txt

# 2. Set Perplexity API key
# Create .env file with:
PERPLEXITY_API_KEY=pplx-your-key-here

# 3. Verify ChromaDB is populated
# Should have rag/vector_store/ directory with chroma.sqlite3
```

### Running the Pipeline

#### From PowerShell (Recommended on Windows)
```powershell
cd c:\Users\Maahi\Documents\BITS_Pilani\Sem4_Dissertion\generative-ai-performance-engineering\generative-ai-performance-engineering-full

# Run complete pipeline with 2 example queries
python rag/rag_pipeline.py

# Results saved to: rag/results/query1_resource_exhaustion.json
#                    rag/results/query2_memory_leak.json
```

#### From Python Code
```python
from rag.rag_pipeline import RAGPipeline

# Initialize pipeline
pipeline = RAGPipeline(
    vector_store_path="rag/vector_store",
    collection_name="anomaly_knowledge_base"
)
pipeline.initialize()

# Query with custom anomaly
query = "High CPU (88%) and memory (81%) with 3.2% error rate"
result = pipeline.query(query_text=query, n_similar=3)

# Access RCA
print(result['rca'])

# Save result
pipeline.save_result(result, "rag/results/my_query.json")
```

## Example Queries

### Query 1: Resource Exhaustion
```python
query = """
High CPU usage (mean: 88%, max: 94%) and high memory usage (mean: 81%, max: 89%).
Service is experiencing elevated error rates (3.2%) and slow response times.
Request rate has spiked from 50 req/s to 120 req/s.
"""

result = pipeline.query(query)
```

**Expected Output:**
- Retrieves: `seed_001_traffic_spike`, `seed_002_memory_leak`, `seed_005_ddos_attack`
- RCA: Traffic spike analysis, scaling recommendations
- Prevention: Horizontal pod autoscaling (HPA)

### Query 2: Memory Leak
```python
query = """
Memory usage has been steadily increasing over 6 hours from 45% to 87%.
CPU usage is moderate but increasing (60-75%).
Response times degrading slowly.
No traffic spike detected.
"""

result = pipeline.query(query)
```

**Expected Output:**
- Retrieves: `seed_002_memory_leak`, `seed_004_connection_pool`, `seed_007_cache_stampede`
- RCA: Memory leak detection, heap analysis
- Resolution: Restart service, fix leak in code
- Prevention: Memory profiling, leak detection tools

### Query 3: Database Connection Pool
```python
query = """
Application experiencing intermittent connection timeouts.
Database connection pool exhausted (100/100 connections).
CPU and memory normal but response times degraded.
"""

result = pipeline.query(query)
```

**Expected Output:**
- Retrieves: `seed_004_connection_pool`, `seed_008_slow_queries`, `seed_001_traffic_spike`
- RCA: Connection pool exhaustion analysis
- Resolution: Increase pool size, fix connection leaks
- Prevention: Connection pool monitoring

## Configuration

### Pipeline Parameters

```python
pipeline = RAGPipeline(
    vector_store_path="rag/vector_store",           # ChromaDB path
    collection_name="anomaly_knowledge_base",       # Collection name
    embedding_model_name="all-MiniLM-L6-v2",       # Sentence-Transformers model
    perplexity_api_key=None                         # API key (or from .env)
)
```

### Query Parameters

```python
result = pipeline.query(
    query_text="High CPU and memory usage...",      # Anomaly description
    n_similar=3,                                    # Number of similar anomalies to retrieve
    min_similarity=0.5,                             # Minimum similarity threshold (0-1)
    verbose=True                                    # Print detailed output
)
```

### LLM Parameters

```python
rca = pipeline.generate_rca(
    prompt="...",                                   # RAG prompt with context
    model="llama-3.1-sonar-small-128k-online",     # Perplexity model
    max_tokens=1000,                                # Max response tokens
    temperature=0.3                                 # Sampling temperature (0-1)
)
```

## Output Format

```json
{
  "query": "High CPU usage (88%) and memory (81%)...",
  "retrieved_anomalies": {
    "count": 3,
    "ids": ["seed_001_traffic_spike", "seed_002_memory_leak", ...],
    "similarities": [0.8543, 0.7829, 0.6912]
  },
  "rca": "**Root Cause Analysis:**\n\nBased on the anomaly pattern...",
  "metadata": {
    "model": "llama-3.1-sonar-small-128k-online",
    "generation_time": 2.34,
    "usage": {
      "prompt_tokens": 456,
      "completion_tokens": 234,
      "total_tokens": 690
    },
    "timestamp": "2026-07-02T14:35:22.123456"
  }
}
```

## Knowledge Base Management

### Current Knowledge Base (Seed Data)

The pipeline starts with 10 curated production-realistic anomaly patterns:

| ID | Severity | Service | Root Cause |
|----|----------|---------|------------|
| seed_001 | high | auth-service | Traffic spike during promotion |
| seed_002 | critical | api-gateway | Memory leak in connection handler |
| seed_003 | critical | payment-service | Database connection timeout |
| seed_004 | high | notification-service | Connection pool exhaustion |
| seed_005 | critical | api-gateway | DDoS attack from botnet |
| seed_006 | critical | auth-service | Redis cache failure |
| seed_007 | high | content-delivery-service | Cache stampede after invalidation |
| seed_008 | high | order-processing-service | Slow database queries |
| seed_009 | medium | image-processing-service | Resource-intensive image processing |
| seed_010 | medium | analytics-service | Large batch processing job |

### Adding Real Anomalies (Phase 5)

The knowledge base will grow with real detected anomalies:

```python
# Load Phase 3 model predictions
from rag.load_anomalies import AnomalyLoader

loader = AnomalyLoader()
X_test, y_test = loader.load_test_data()
real_contexts = loader.get_anomaly_contexts(X_test, y_test, model_name="isolation_forest")

# Merge with seed data
all_contexts = seed_contexts + real_contexts

# Regenerate embeddings
generator.generate_embeddings(all_contexts)

# Re-store in ChromaDB
storage.store_embeddings(embeddings, all_contexts)
```

## Performance

### Latency Breakdown

| Step | Time | Notes |
|------|------|-------|
| 1. Query Embedding | ~50ms | all-MiniLM-L6-v2 inference |
| 2. ChromaDB Retrieval | ~10ms | k-NN search (k=3) |
| 3. Prompt Building | ~5ms | String formatting |
| 4. Perplexity API | ~2-4s | LLM generation (varies) |
| **Total** | **~2.5s** | End-to-end query |

### Cost Analysis

**Perplexity API Pricing:**
- Model: `llama-3.1-sonar-small-128k-online`
- Cost: $0.40 per 1M tokens
- Typical query: ~690 tokens (prompt: 456, completion: 234)
- **Cost per query: $0.000276 (~$0.0003)**

**Monthly estimates:**
- 100 queries/day = 3,000 queries/month = **$0.83/month**
- 1,000 queries/day = 30,000 queries/month = **$8.28/month**

## Troubleshooting

### Error: "Perplexity API key not found"
**Solution:** Set `PERPLEXITY_API_KEY` in `.env` file or environment

### Error: "Collection 'anomaly_knowledge_base' not found"
**Solution:** Run knowledge base setup first:
```bash
python rag/create_seed_knowledge_base.py
python rag/generate_embeddings.py
python rag/store_in_chromadb.py
```

### Error: "No similar anomalies found"
**Cause:** `min_similarity` threshold too high or query too dissimilar

**Solution:** Lower threshold:
```python
result = pipeline.query(query, min_similarity=0.3)  # Lower from 0.5 to 0.3
```

### Low-quality RCA responses
**Solutions:**
1. Increase retrieved context: `n_similar=5` (from 3)
2. Add more relevant anomalies to knowledge base
3. Adjust temperature: `temperature=0.2` (more focused) or `0.5` (more creative)
4. Use more powerful model: `llama-3.1-sonar-large-128k-online`

## Production Deployment

### Scalability Considerations

1. **ChromaDB Storage:**
   - Current: 10 anomalies
   - Scaling: 10,000+ anomalies (~100MB embeddings)
   - Performance: Sub-50ms retrieval up to 100k anomalies

2. **Embedding Generation:**
   - Batch processing: 100 anomalies/second
   - GPU acceleration: 1000+ anomalies/second

3. **API Rate Limits:**
   - Perplexity: No published rate limits (request-based pricing)
   - Recommended: Implement caching for repeated queries

### Caching Strategy

```python
import hashlib
import json
from pathlib import Path

def query_with_cache(pipeline, query_text, cache_dir="rag/cache"):
    # Generate cache key
    query_hash = hashlib.md5(query_text.encode()).hexdigest()
    cache_file = Path(cache_dir) / f"{query_hash}.json"

    # Check cache
    if cache_file.exists():
        with open(cache_file, 'r') as f:
            return json.load(f)

    # Generate fresh RCA
    result = pipeline.query(query_text)

    # Save to cache
    cache_file.parent.mkdir(exist_ok=True)
    with open(cache_file, 'w') as f:
        json.dump(result, f)

    return result
```

### Monitoring

Key metrics to track:
- Query latency (p50, p95, p99)
- Retrieval quality (similarity scores distribution)
- API costs (tokens per query, daily spend)
- Cache hit rate
- Knowledge base size growth

## Next Steps

### Phase 5 Integration

1. **Real-time Anomaly Detection:**
   - Integrate with Phase 3 Isolation Forest model
   - Automatic RCA generation for detected anomalies
   - Alert enrichment with LLM-generated insights

2. **Knowledge Base Evolution:**
   - Append real detected anomalies to ChromaDB
   - Continuous learning from production incidents
   - Periodic retraining of embeddings

3. **Dashboard Integration:**
   - Add RCA panel to Grafana dashboard
   - Real-time anomaly alerts with root cause
   - Historical incident search interface

## References

- ChromaDB Documentation: https://docs.trychroma.com/
- Sentence-Transformers: https://www.sbert.net/
- Perplexity API: https://docs.perplexity.ai/
- RAG Patterns: https://python.langchain.com/docs/use_cases/question_answering/

## Support

For issues or questions:
1. Check logs in `rag/results/` directory
2. Verify all Phase 4 setup steps completed
3. Consult `docs/Deployment_Migration_Guide.md`
4. Review `docs/Phase_4_Setup_Guide.md`
