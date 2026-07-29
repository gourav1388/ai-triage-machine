"""
Store Anomaly Embeddings in ChromaDB
======================================

This script stores anomaly embeddings in ChromaDB vector database
for efficient similarity search in the RAG pipeline.

Author: Research Student (BITS Pilani)
Date: July 2, 2026
Phase: 4 - RAG + LLM Integration
"""

import json
import numpy as np
from pathlib import Path
import chromadb
from chromadb.config import Settings
from typing import List, Dict
import time


class ChromaDBStorage:
    """Store and manage anomaly embeddings in ChromaDB"""

    def __init__(self, persist_directory: str = "rag/vector_store"):
        """
        Initialize ChromaDB client

        Args:
            persist_directory: Directory for persistent storage
        """
        self.persist_directory = persist_directory
        self.client = None
        self.collection = None

    def initialize_client(self):
        """Initialize ChromaDB client with persistent storage"""
        print(f"Initializing ChromaDB client...")
        print(f"Persist directory: {self.persist_directory}")

        # Create directory if doesn't exist
        Path(self.persist_directory).mkdir(parents=True, exist_ok=True)

        # Initialize client with persistent storage
        self.client = chromadb.PersistentClient(
            path=self.persist_directory,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )

        print(f"✓ ChromaDB client initialized")

    def create_collection(self, collection_name: str = "anomaly_knowledge_base"):
        """
        Create or get existing collection

        Args:
            collection_name: Name of the collection
        """
        print(f"\nCreating/loading collection: {collection_name}...")

        # Delete existing collection if exists (for clean start)
        try:
            self.client.delete_collection(collection_name)
            print(f"  Deleted existing collection")
        except:
            pass

        # Create new collection
        self.collection = self.client.create_collection(
            name=collection_name,
            metadata={
                "description": "Anomaly knowledge base for RAG pipeline",
                "model": "all-MiniLM-L6-v2",
                "embedding_dim": "384",
                "created_at": time.strftime('%Y-%m-%d %H:%M:%S')
            }
        )

        print(f"✓ Collection created: {collection_name}")

    def load_embeddings(self, embeddings_dir: str = "rag/embeddings") -> tuple:
        """
        Load embeddings and metadata

        Args:
            embeddings_dir: Directory containing embeddings

        Returns:
            Tuple of (embeddings, contexts, config)
        """
        embeddings_path = Path(embeddings_dir)

        print(f"\nLoading embeddings from: {embeddings_path}")

        # Load embeddings
        embeddings_file = embeddings_path / "anomaly_embeddings.npy"
        embeddings = np.load(embeddings_file)
        print(f"✓ Loaded embeddings: {embeddings.shape}")

        # Load metadata
        metadata_file = embeddings_path / "anomaly_metadata.json"
        with open(metadata_file, 'r') as f:
            contexts = json.load(f)
        print(f"✓ Loaded metadata: {len(contexts)} contexts")

        # Load config
        config_file = embeddings_path / "embedding_config.json"
        with open(config_file, 'r') as f:
            config = json.load(f)
        print(f"✓ Loaded config: {config['model_name']}")

        return embeddings, contexts, config

    def prepare_documents(self, contexts: List[Dict]) -> List[str]:
        """
        Prepare documents (text representations) for storage

        Args:
            contexts: Anomaly contexts

        Returns:
            List of document strings
        """
        documents = []

        for context in contexts:
            # Create searchable document text
            doc_parts = [context['description']]

            if 'metadata' in context and 'root_cause' in context['metadata']:
                doc_parts.append(f"Root cause: {context['metadata']['root_cause']}")

            if 'metadata' in context and 'resolution' in context['metadata']:
                doc_parts.append(f"Resolution: {context['metadata']['resolution']}")

            document = " | ".join(doc_parts)
            documents.append(document)

        return documents

    def prepare_metadata(self, contexts: List[Dict]) -> List[Dict]:
        """
        Prepare metadata for storage in ChromaDB

        ChromaDB metadata must be flat dictionary with string/number values

        Args:
            contexts: Anomaly contexts

        Returns:
            List of metadata dictionaries
        """
        metadata_list = []

        for context in contexts:
            meta = {
                'anomaly_id': context['id'],
                'model': context.get('model', 'unknown'),
                'severity': context.get('metadata', {}).get('severity', 'medium'),
                'confidence': float(context.get('metadata', {}).get('confidence', 0.5)),
                'service': context.get('metadata', {}).get('service', 'unknown'),
                'timestamp': context.get('timestamp', ''),
            }

            # Add optional fields if available
            if 'metadata' in context:
                if 'resolution_time_minutes' in context['metadata']:
                    meta['resolution_time'] = int(context['metadata']['resolution_time_minutes'])

                if 'environment' in context['metadata']:
                    meta['environment'] = context['metadata']['environment']

            metadata_list.append(meta)

        return metadata_list

    def store_embeddings(self, embeddings: np.ndarray, contexts: List[Dict]):
        """
        Store embeddings and contexts in ChromaDB

        Args:
            embeddings: Embedding matrix
            contexts: Anomaly contexts
        """
        print(f"\nStoring {len(contexts)} embeddings in ChromaDB...")

        # Prepare data
        ids = [context['id'] for context in contexts]
        documents = self.prepare_documents(contexts)
        metadata_list = self.prepare_metadata(contexts)

        # Convert embeddings to list format
        embeddings_list = embeddings.tolist()

        # Add to collection
        start_time = time.time()

        self.collection.add(
            ids=ids,
            embeddings=embeddings_list,
            documents=documents,
            metadatas=metadata_list
        )

        store_time = time.time() - start_time

        print(f"✓ Stored {len(contexts)} embeddings in {store_time:.2f}s")

    def verify_storage(self):
        """Verify embeddings are stored correctly"""
        print(f"\nVerifying storage...")

        # Get collection count
        count = self.collection.count()
        print(f"✓ Collection count: {count} documents")

        # Peek at first few documents
        results = self.collection.peek(limit=3)

        print(f"\nSample stored documents:")
        for i, (id, doc) in enumerate(zip(results['ids'], results['documents'])):
            print(f"  {i+1}. {id}")
            print(f"     {doc[:80]}...")

    def test_retrieval(self, query_text: str, n_results: int = 3):
        """
        Test retrieval with a sample query

        Args:
            query_text: Query text
            n_results: Number of results to retrieve
        """
        print(f"\n" + "=" * 70)
        print("Testing Retrieval")
        print("=" * 70)

        print(f"\nQuery: \"{query_text}\"")
        print(f"Retrieving top {n_results} similar anomalies...")

        # Need to generate embedding for query
        # For now, use first anomaly embedding as test
        print("(Using stored anomaly as test query)")

        results = self.collection.query(
            query_texts=[query_text],
            n_results=n_results
        )

        print(f"\nTop {n_results} Similar Anomalies:")
        for i, (id, doc, distance) in enumerate(zip(
            results['ids'][0],
            results['documents'][0],
            results['distances'][0]
        )):
            similarity = 1 - distance  # Convert distance to similarity
            print(f"\n  {i+1}. {id} (similarity: {similarity:.4f})")
            print(f"     {doc[:100]}...")

    def get_collection_stats(self) -> Dict:
        """
        Get collection statistics

        Returns:
            Dictionary with statistics
        """
        count = self.collection.count()

        # Get all metadata to compute stats
        results = self.collection.get()

        severities = {}
        services = {}

        for meta in results['metadatas']:
            sev = meta.get('severity', 'unknown')
            severities[sev] = severities.get(sev, 0) + 1

            srv = meta.get('service', 'unknown')
            services[srv] = services.get(srv, 0) + 1

        stats = {
            'total_anomalies': count,
            'severities': severities,
            'services': services
        }

        return stats


def main():
    """Main execution"""
    print("=" * 70)
    print("Phase 4: Store Embeddings in ChromaDB")
    print("=" * 70)
    print()

    # Initialize storage
    storage = ChromaDBStorage(persist_directory="rag/vector_store")

    # Initialize ChromaDB
    storage.initialize_client()

    # Create collection
    storage.create_collection(collection_name="anomaly_knowledge_base")

    # Load embeddings
    embeddings, contexts, config = storage.load_embeddings()

    # Store embeddings
    storage.store_embeddings(embeddings, contexts)

    # Verify storage
    storage.verify_storage()

    # Test retrieval
    test_query = "High CPU usage and memory exhaustion"
    storage.test_retrieval(test_query, n_results=3)

    # Get statistics
    stats = storage.get_collection_stats()

    print(f"\n" + "=" * 70)
    print("✅ ChromaDB Storage Complete!")
    print("=" * 70)
    print(f"\nKnowledge Base Statistics:")
    print(f"  Total anomalies: {stats['total_anomalies']}")
    print(f"\n  By severity:")
    for sev, count in sorted(stats['severities'].items()):
        print(f"    {sev:10s}: {count} anomalies")
    print(f"\n  By service:")
    for srv, count in sorted(stats['services'].items())[:5]:  # Top 5
        print(f"    {srv:30s}: {count} anomalies")

    print(f"\nPersist directory: rag/vector_store/")
    print(f"Collection name: anomaly_knowledge_base")
    print()
    print("Production Ready:")
    print("  ✓ Embeddings stored in persistent ChromaDB")
    print("  ✓ Fast similarity search enabled")
    print("  ✓ Ready for RAG pipeline queries")
    print()
    print("Next step: Build RAG pipeline (run rag/rag_pipeline.py)")


if __name__ == "__main__":
    main()
