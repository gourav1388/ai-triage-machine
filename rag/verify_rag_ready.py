"""
RAG Pipeline Readiness Verification
====================================

This script verifies that all RAG pipeline components are properly configured
and ready for use. It checks:
1. ChromaDB vector store
2. Sentence-Transformers model
3. Perplexity API key
4. Knowledge base integrity

Author: Research Student (BITS Pilani)
Date: July 2, 2026
Phase: 4 - RAG + LLM Integration
"""

import os
import sys
from pathlib import Path

# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv()

def check_component(component_name, check_func):
    """Check a component and print status"""
    try:
        check_func()
        print(f"✓ {component_name}")
        return True
    except Exception as e:
        print(f"✗ {component_name}: {e}")
        return False


def check_chromadb():
    """Verify ChromaDB vector store exists"""
    vector_store_path = Path("rag/vector_store")

    if not vector_store_path.exists():
        raise FileNotFoundError(f"Vector store not found: {vector_store_path}")

    # Check for ChromaDB database file
    db_file = vector_store_path / "chroma.sqlite3"
    if not db_file.exists():
        raise FileNotFoundError(f"ChromaDB database not found: {db_file}")

    # Try loading collection
    import chromadb
    from chromadb.config import Settings

    client = chromadb.PersistentClient(
        path=str(vector_store_path),
        settings=Settings(anonymized_telemetry=False)
    )

    collection = client.get_collection("anomaly_knowledge_base")
    count = collection.count()

    if count == 0:
        raise ValueError("Collection is empty")

    return f"Vector store OK ({count} anomalies)"


def check_embeddings():
    """Verify embeddings files exist"""
    embeddings_dir = Path("rag/embeddings")

    required_files = [
        "anomaly_embeddings.npy",
        "anomaly_metadata.json",
        "embedding_config.json"
    ]

    for filename in required_files:
        filepath = embeddings_dir / filename
        if not filepath.exists():
            raise FileNotFoundError(f"Missing: {filepath}")

    return "Embeddings OK"


def check_sentence_transformers():
    """Verify Sentence-Transformers model can be loaded"""
    from sentence_transformers import SentenceTransformer

    model_name = "all-MiniLM-L6-v2"
    model = SentenceTransformer(model_name)

    # Test embedding generation
    test_text = "Test anomaly detection"
    embedding = model.encode(test_text)

    if embedding.shape[0] != 384:
        raise ValueError(f"Unexpected embedding dimension: {embedding.shape[0]}")

    return f"Model OK ({model_name})"


def check_api_key():
    """Verify Perplexity API key is configured"""
    api_key = os.getenv('PERPLEXITY_API_KEY')

    if not api_key:
        raise ValueError("PERPLEXITY_API_KEY not found in environment. Set in .env file.")

    if not api_key.startswith('pplx-'):
        raise ValueError("Invalid API key format (should start with 'pplx-')")

    return f"API key OK ({api_key[:10]}...)"


def check_knowledge_base():
    """Verify knowledge base file exists and is valid"""
    kb_file = Path("rag/anomaly_contexts.json")

    if not kb_file.exists():
        raise FileNotFoundError(f"Knowledge base not found: {kb_file}")

    import json
    with open(kb_file, 'r') as f:
        contexts = json.load(f)

    if not contexts:
        raise ValueError("Knowledge base is empty")

    # Verify structure
    required_keys = ['id', 'description', 'metadata']
    for ctx in contexts[:1]:  # Check first context
        for key in required_keys:
            if key not in ctx:
                raise ValueError(f"Missing key '{key}' in knowledge base")

    return f"Knowledge base OK ({len(contexts)} anomalies)"


def check_rag_pipeline():
    """Verify RAG pipeline script exists"""
    pipeline_file = Path("rag/rag_pipeline.py")

    if not pipeline_file.exists():
        raise FileNotFoundError(f"Pipeline script not found: {pipeline_file}")

    # Try importing
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from rag.rag_pipeline import RAGPipeline

    return "Pipeline script OK"


def main():
    """Run all verification checks"""
    print("=" * 70)
    print("RAG Pipeline Readiness Verification")
    print("=" * 70)
    print()

    checks = [
        ("1. ChromaDB Vector Store", check_chromadb),
        ("2. Embeddings Files", check_embeddings),
        ("3. Sentence-Transformers Model", check_sentence_transformers),
        ("4. Perplexity API Key", check_api_key),
        ("5. Knowledge Base", check_knowledge_base),
        ("6. RAG Pipeline Script", check_rag_pipeline),
    ]

    results = []
    for name, func in checks:
        success = check_component(name, func)
        results.append(success)

    print()
    print("=" * 70)

    if all(results):
        print("✅ All components verified - RAG Pipeline READY!")
        print("=" * 70)
        print()
        print("Next steps:")
        print("  1. Run the pipeline:")
        print("     python rag/rag_pipeline.py")
        print()
        print("  2. Or use in your code:")
        print("     from rag.rag_pipeline import RAGPipeline")
        print("     pipeline = RAGPipeline()")
        print("     pipeline.initialize()")
        print("     result = pipeline.query('High CPU and memory usage...')")
        print()
        print("  3. See rag/README_RAG_USAGE.md for detailed usage guide")
        return 0
    else:
        print("❌ Some components failed verification")
        print("=" * 70)
        print()
        print("Please fix the issues above and run again.")
        print("Refer to docs/Phase_4_Setup_Guide.md for setup instructions.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
