"""
RAG Pipeline for Anomaly Root Cause Analysis
=============================================

This script implements a complete Retrieval-Augmented Generation (RAG) pipeline
that combines semantic search in ChromaDB with Perplexity AI LLM for intelligent
root cause analysis of system anomalies.

Pipeline Flow:
1. Query anomaly detection → 2. Retrieve similar incidents (ChromaDB)
3. Build context-aware prompt → 4. Generate RCA (Perplexity API)

Author: Research Student (BITS Pilani)
Date: July 2, 2026
Phase: 4 - RAG + LLM Integration
"""

import os
import json
import time
import requests
import numpy as np
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime

# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv()

# IMPORTANT: Do NOT import chromadb at module level
# This causes DLL loading issues on Windows
# Import it inside the initialize() method instead

# Sentence-Transformers for embedding generation
from sentence_transformers import SentenceTransformer

# Perplexity API for LLM generation
from openai import OpenAI


class RAGPipeline:
    """Complete RAG pipeline for anomaly root cause analysis"""

    def __init__(
        self,
        vector_store_path: str = "rag/vector_store",
        collection_name: str = "anomaly_knowledge_base",
        embedding_model_name: str = "all-MiniLM-L6-v2",
        perplexity_api_key: Optional[str] = None
    ):
        """
        Initialize RAG pipeline

        Args:
            vector_store_path: Path to ChromaDB persistent storage
            collection_name: Name of ChromaDB collection
            embedding_model_name: Sentence-Transformers model name
            perplexity_api_key: Perplexity API key (or from .env)
        """
        self.vector_store_path = vector_store_path
        self.collection_name = collection_name
        self.embedding_model_name = embedding_model_name

        # Load API key from environment if not provided
        self.perplexity_api_key = perplexity_api_key or os.getenv('PERPLEXITY_API_KEY')
        self.gemini_api_key = os.getenv('GEMINI_API_KEY')
        self.gemini_model = os.getenv('GEMINI_MODEL', 'gemini-3.6-flash')
        self.llm_provider = os.getenv('LLM_PROVIDER', 'auto').lower()
        if not self.perplexity_api_key and not self.gemini_api_key:
            raise ValueError(
                "No LLM API key found. Set PERPLEXITY_API_KEY and/or GEMINI_API_KEY."
            )

        # Initialize components
        self.chroma_client = None
        self.collection = None
        self.embedding_model = None
        self.perplexity_client = None

        print("RAG Pipeline initialized")

    def initialize(self):
        """Initialize all pipeline components"""
        # Import chromadb here to avoid DLL loading issues on Windows
        import chromadb
        from chromadb.config import Settings

        print("\nInitializing RAG Pipeline components...")

        # 1. Initialize ChromaDB client
        print(f"  1. Loading ChromaDB from: {self.vector_store_path}")
        self.chroma_client = chromadb.PersistentClient(
            path=self.vector_store_path,
            settings=Settings(anonymized_telemetry=False)
        )

        # 2. Load collection
        try:
            self.collection = self.chroma_client.get_collection(self.collection_name)
            count = self.collection.count()
            print(f"     ✓ Loaded collection: {self.collection_name} ({count} anomalies)")
        except Exception as e:
            raise ValueError(f"Collection '{self.collection_name}' not found: {e}")

        # 3. Load embedding model
        print(f"  2. Loading embedding model: {self.embedding_model_name}")
        self.embedding_model = SentenceTransformer(self.embedding_model_name)
        print(f"     ✓ Model loaded (embedding dim: 384)")

        # 4. Initialize the configured LLM providers.  In auto mode, Perplexity
        # is attempted first and Gemini is used if Perplexity is unavailable.
        print("  3. Initializing LLM provider(s)")
        if self.perplexity_api_key:
            if not self.perplexity_api_key.startswith("pplx-"):
                raise ValueError("Invalid Perplexity API key format (should start with 'pplx-')")
            self.perplexity_client = OpenAI(
                api_key=self.perplexity_api_key,
                base_url="https://api.perplexity.ai"
            )
            print("     ✓ Perplexity client configured")
        if self.gemini_api_key:
            print(f"     ✓ Gemini fallback configured ({self.gemini_model})")

        print("\n✅ RAG Pipeline ready!\n")

    def create_query_embedding(self, query_text: str) -> np.ndarray:
        """
        Generate embedding for query text

        Args:
            query_text: Query description (anomaly symptoms)

        Returns:
            Embedding vector (384,)
        """
        embedding = self.embedding_model.encode(query_text, convert_to_numpy=True)
        return embedding

    def retrieve_similar_anomalies(
        self,
        query_text: str,
        n_results: int = 3,
        min_similarity: float = 0.5
    ) -> Dict:
        """
        Retrieve similar anomalies from knowledge base

        Args:
            query_text: Query description
            n_results: Number of similar anomalies to retrieve
            min_similarity: Minimum similarity threshold (0-1)

        Returns:
            Dictionary with retrieved anomalies and metadata
        """
        print(f"Retrieving top {n_results} similar anomalies...")

        # Query ChromaDB (uses internal embedding)
        results = self.collection.query(
            query_texts=[query_text],
            n_results=n_results,
            include=['documents', 'metadatas', 'distances']
        )

        # Convert distances to similarities
        distances = results['distances'][0]
        similarities = [1 - dist for dist in distances]

        # Filter by minimum similarity
        filtered_results = {
            'ids': [],
            'documents': [],
            'metadatas': [],
            'similarities': []
        }

        for i, sim in enumerate(similarities):
            if sim >= min_similarity:
                filtered_results['ids'].append(results['ids'][0][i])
                filtered_results['documents'].append(results['documents'][0][i])
                filtered_results['metadatas'].append(results['metadatas'][0][i])
                filtered_results['similarities'].append(sim)

        print(f"✓ Retrieved {len(filtered_results['ids'])} similar anomalies (threshold: {min_similarity:.2f})")

        return filtered_results

    def build_rag_prompt(
        self,
        query_text: str,
        retrieved_anomalies: Dict
    ) -> str:
        """
        Build context-aware prompt for Perplexity API

        Combines query with retrieved similar incidents to provide
        rich context for LLM-based root cause analysis.

        Args:
            query_text: Query description
            retrieved_anomalies: Retrieved similar anomalies from ChromaDB

        Returns:
            Formatted prompt string
        """
        # System context
        prompt_parts = [
            "You are an expert SRE (Site Reliability Engineer) analyzing production system anomalies.",
            "Use the provided similar incidents from the knowledge base to perform root cause analysis.\n",
            f"CURRENT ANOMALY:\n{query_text}\n"
        ]

        # Add retrieved similar incidents
        if retrieved_anomalies['ids']:
            prompt_parts.append("SIMILAR PAST INCIDENTS:")

            for i, (anomaly_id, doc, meta, sim) in enumerate(zip(
                retrieved_anomalies['ids'],
                retrieved_anomalies['documents'],
                retrieved_anomalies['metadatas'],
                retrieved_anomalies['similarities']
            )):
                prompt_parts.append(f"\nIncident {i+1} (similarity: {sim:.2%}):")
                prompt_parts.append(f"  ID: {anomaly_id}")
                prompt_parts.append(f"  Description: {doc}")
                prompt_parts.append(f"  Severity: {meta.get('severity', 'unknown')}")
                prompt_parts.append(f"  Service: {meta.get('service', 'unknown')}")

                # Load full context from metadata file to get root cause/resolution
                try:
                    metadata_file = Path("rag/embeddings/anomaly_metadata.json")
                    with open(metadata_file, 'r') as f:
                        all_contexts = json.load(f)

                    # Find matching context
                    for ctx in all_contexts:
                        if ctx['id'] == anomaly_id:
                            if 'root_cause' in ctx.get('metadata', {}):
                                prompt_parts.append(f"  Root Cause: {ctx['metadata']['root_cause']}")
                            if 'resolution' in ctx.get('metadata', {}):
                                prompt_parts.append(f"  Resolution: {ctx['metadata']['resolution']}")
                            break
                except Exception as e:
                    pass  # Skip if metadata not available

        else:
            prompt_parts.append("\n(No similar incidents found in knowledge base)")

        # Analysis request
        prompt_parts.append("\n\nBased on the current anomaly and similar past incidents, provide:")
        prompt_parts.append("1. **Root Cause Analysis**: Most likely cause(s) of this anomaly")
        prompt_parts.append("2. **Impact Assessment**: Potential business/system impact")
        prompt_parts.append("3. **Recommended Actions**: Immediate steps to resolve")
        prompt_parts.append("4. **Prevention Strategy**: How to prevent recurrence")
        prompt_parts.append("\nProvide concise, actionable analysis in 200-300 words.")

        return "\n".join(prompt_parts)

    def generate_rca(
        self,
        prompt: str,
        model: str = "sonar",
        max_tokens: int = 1000,
        temperature: float = 0.3
    ) -> Dict:
        """
        Generate root cause analysis using Perplexity API

        Args:
            prompt: RAG prompt with context
            model: Perplexity model name (default: "sonar")
            max_tokens: Maximum response tokens
            temperature: Sampling temperature (0.0-1.0)

        Returns:
            Dictionary with RCA response and metadata
        """
        start_time = time.time()
        provider_order = (
            ['gemini', 'perplexity'] if self.llm_provider == 'gemini'
            else ['perplexity', 'gemini']
        )
        errors = []

        for provider in provider_order:
            if provider == 'perplexity' and self.perplexity_client:
                try:
                    print(f"\nGenerating RCA using Perplexity API ({model})...")
                    response = self.perplexity_client.chat.completions.create(
                        model=model,
                        messages=[
                            {
                                "role": "system",
                                "content": "You are an expert Site Reliability Engineer (SRE) specializing in root cause analysis of production system anomalies."
                            },
                            {"role": "user", "content": prompt}
                        ],
                        max_tokens=max_tokens,
                        temperature=temperature
                    )
                    generation_time = time.time() - start_time
                    usage = {
                        'prompt_tokens': response.usage.prompt_tokens,
                        'completion_tokens': response.usage.completion_tokens,
                        'total_tokens': response.usage.total_tokens
                    }
                    return {
                        'rca': response.choices[0].message.content,
                        'model': model,
                        'provider': 'perplexity',
                        'generation_time': generation_time,
                        'usage': usage,
                        'timestamp': datetime.now().isoformat()
                    }
                except Exception as e:
                    errors.append(f"Perplexity: {e}")
                    print(f"✗ Perplexity unavailable: {e}")

            if provider == 'gemini' and self.gemini_api_key:
                try:
                    print(f"\nGenerating RCA using Gemini API ({self.gemini_model})...")
                    response = requests.post(
                        f"https://generativelanguage.googleapis.com/v1beta/models/{self.gemini_model}:generateContent",
                        headers={"x-goog-api-key": self.gemini_api_key, "Content-Type": "application/json"},
                        json={
                            "systemInstruction": {"parts": [{"text": "You are an expert Site Reliability Engineer (SRE) specializing in root cause analysis of production system anomalies."}]},
                            "contents": [{"parts": [{"text": prompt}]}],
                            "generationConfig": {"maxOutputTokens": max_tokens, "temperature": temperature}
                        },
                        timeout=60
                    )
                    response.raise_for_status()
                    rca_text = response.json()['candidates'][0]['content']['parts'][0]['text']
                    return {
                        'rca': rca_text,
                        'model': self.gemini_model,
                        'provider': 'gemini',
                        'generation_time': time.time() - start_time,
                        'usage': {},
                        'timestamp': datetime.now().isoformat()
                    }
                except Exception as e:
                    errors.append(f"Gemini: {e}")
                    print(f"✗ Gemini unavailable: {e}")

        return {
            'rca': f"ERROR: Failed to generate RCA: {'; '.join(errors) or 'No configured provider'}",
            'model': model,
            'generation_time': time.time() - start_time,
            'usage': {},
            'timestamp': datetime.now().isoformat(),
            'error': '; '.join(errors) or 'No configured provider'
        }

    def query(
        self,
        query_text: str,
        n_similar: int = 3,
        min_similarity: float = 0.5,
        verbose: bool = True
    ) -> Dict:
        """
        Complete RAG pipeline query

        Args:
            query_text: Anomaly description
            n_similar: Number of similar anomalies to retrieve
            min_similarity: Minimum similarity threshold
            verbose: Print detailed output

        Returns:
            Dictionary with RCA, retrieved context, and metadata
        """
        if verbose:
            print("=" * 70)
            print("RAG Pipeline Query")
            print("=" * 70)
            print(f"\nQuery: {query_text}\n")

        # Step 1: Retrieve similar anomalies
        retrieved = self.retrieve_similar_anomalies(
            query_text=query_text,
            n_results=n_similar,
            min_similarity=min_similarity
        )

        if verbose and retrieved['ids']:
            print("\nRetrieved Similar Anomalies:")
            for i, (anomaly_id, sim) in enumerate(zip(retrieved['ids'], retrieved['similarities'])):
                print(f"  {i+1}. {anomaly_id} (similarity: {sim:.2%})")

        # Step 2: Build RAG prompt
        prompt = self.build_rag_prompt(query_text, retrieved)

        # Step 3: Generate RCA using Perplexity API
        rca_result = self.generate_rca(prompt)

        # Combine results
        result = {
            'query': query_text,
            'retrieved_anomalies': {
                'count': len(retrieved['ids']),
                'ids': retrieved['ids'],
                'similarities': retrieved['similarities']
            },
            'rca': rca_result['rca'],
            'metadata': {
                'model': rca_result['model'],
                'generation_time': rca_result['generation_time'],
                'usage': rca_result['usage'],
                'timestamp': rca_result['timestamp']
            }
        }

        if verbose:
            print("\n" + "=" * 70)
            print("Root Cause Analysis")
            print("=" * 70)
            print(f"\n{rca_result['rca']}\n")
            print("=" * 70)

        return result

    def save_result(self, result: Dict, output_file: str):
        """
        Save RAG pipeline result to JSON

        Args:
            result: Query result dictionary
            output_file: Output JSON file path
        """
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w') as f:
            json.dump(result, f, indent=2)

        print(f"\n✓ Saved result to: {output_file}")


def main():
    """Main execution - demonstrate RAG pipeline"""
    print("=" * 70)
    print("Phase 4: RAG Pipeline for Anomaly Root Cause Analysis")
    print("=" * 70)
    print()

    # Initialize pipeline
    pipeline = RAGPipeline(
        vector_store_path="rag/vector_store",
        collection_name="anomaly_knowledge_base",
        embedding_model_name="all-MiniLM-L6-v2"
    )

    # Initialize components
    pipeline.initialize()

    # Example Query 1: High CPU and Memory
    print("\n" + "=" * 70)
    print("Example Query 1: Resource Exhaustion Scenario")
    print("=" * 70)

    query1 = """
    High CPU usage (mean: 88%, max: 94%) and high memory usage (mean: 81%, max: 89%).
    Service is experiencing elevated error rates (3.2%) and slow response times.
    Request rate has spiked from 50 req/s to 120 req/s.
    """

    result1 = pipeline.query(
        query_text=query1.strip(),
        n_similar=3,
        min_similarity=0.5
    )

    # Save result
    pipeline.save_result(result1, "rag/results/query1_resource_exhaustion.json")

    # Example Query 2: Memory Leak Pattern
    print("\n\n" + "=" * 70)
    print("Example Query 2: Memory Leak Scenario")
    print("=" * 70)

    query2 = """
    Memory usage has been steadily increasing over 6 hours from 45% to 87%.
    CPU usage is moderate but increasing (60-75%).
    Response times degrading slowly.
    No traffic spike detected.
    """

    result2 = pipeline.query(
        query_text=query2.strip(),
        n_similar=3,
        min_similarity=0.5
    )

    # Save result
    pipeline.save_result(result2, "rag/results/query2_memory_leak.json")

    # Summary
    print("\n" + "=" * 70)
    print("✅ RAG Pipeline Demonstration Complete!")
    print("=" * 70)
    print(f"\nPipeline Configuration:")
    print(f"  Vector Store: {pipeline.vector_store_path}")
    print(f"  Collection: {pipeline.collection_name}")
    print(f"  Embedding Model: {pipeline.embedding_model_name}")
    print(f"  LLM Model: sonar")
    print(f"\nQueries Executed: 2")
    print(f"Results saved to: rag/results/")
    print()
    print("Production Ready:")
    print("  ✓ Semantic search with ChromaDB")
    print("  ✓ Context-aware prompt engineering")
    print("  ✓ LLM-powered root cause analysis")
    print("  ✓ Structured JSON output")
    print()
    print("Next: Integrate with real-time anomaly detection (Phase 5)")


if __name__ == "__main__":
    main()
