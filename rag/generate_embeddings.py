"""
Generate Embeddings for Anomaly Contexts
==========================================

This script generates semantic embeddings for anomaly contexts using
Sentence-Transformers (all-MiniLM-L6-v2 model).

Embeddings capture semantic meaning of anomaly descriptions for
similarity search in the RAG pipeline.

Author: Research Student (BITS Pilani)
Date: July 2, 2026
Phase: 4 - RAG + LLM Integration
"""

import json
import numpy as np
from pathlib import Path
from sentence_transformers import SentenceTransformer
from typing import List, Dict
import time


class EmbeddingGenerator:
    """Generate embeddings for anomaly contexts"""

    def __init__(self, model_name: str = 'all-MiniLM-L6-v2'):
        """
        Initialize embedding generator

        Args:
            model_name: Sentence-Transformers model name
        """
        self.model_name = model_name
        self.model = None
        self.embedding_dim = 384  # Dimension for all-MiniLM-L6-v2

    def load_model(self):
        """Load Sentence-Transformers model"""
        print(f"Loading embedding model: {self.model_name}...")
        print("(First run will download ~90MB model)")

        start_time = time.time()
        self.model = SentenceTransformer(self.model_name)
        load_time = time.time() - start_time

        print(f"✓ Model loaded in {load_time:.2f}s")
        print(f"✓ Embedding dimension: {self.embedding_dim}")

    def load_anomaly_contexts(self, file_path: str) -> List[Dict]:
        """
        Load anomaly contexts from JSON file

        Args:
            file_path: Path to anomaly_contexts.json

        Returns:
            List of anomaly context dictionaries
        """
        print(f"\nLoading anomaly contexts from: {file_path}")

        with open(file_path, 'r') as f:
            contexts = json.load(f)

        print(f"✓ Loaded {len(contexts)} anomaly contexts")

        return contexts

    def create_embedding_text(self, context: Dict) -> str:
        """
        Create rich text representation for embedding

        Combines multiple fields to create semantic context:
        - Description (main anomaly description)
        - Root cause (if available)
        - Service context
        - Severity level

        Args:
            context: Anomaly context dictionary

        Returns:
            Text string for embedding
        """
        parts = []

        # Main description
        if 'description' in context:
            parts.append(context['description'])

        # Service and severity context
        if 'metadata' in context:
            metadata = context['metadata']

            if 'service' in metadata:
                parts.append(f"Service: {metadata['service']}")

            if 'severity' in metadata:
                parts.append(f"Severity: {metadata['severity']}")

            # Root cause provides valuable semantic context
            if 'root_cause' in metadata:
                parts.append(f"Root cause: {metadata['root_cause']}")

        # Combine all parts
        embedding_text = " | ".join(parts)

        return embedding_text

    def generate_embeddings(self, contexts: List[Dict]) -> np.ndarray:
        """
        Generate embeddings for all anomaly contexts

        Args:
            contexts: List of anomaly context dictionaries

        Returns:
            Embedding matrix (n_contexts, embedding_dim)
        """
        print(f"\nGenerating embeddings for {len(contexts)} contexts...")

        # Create embedding texts
        embedding_texts = []
        for i, context in enumerate(contexts):
            text = self.create_embedding_text(context)
            embedding_texts.append(text)

            # Show first example
            if i == 0:
                print(f"\nExample embedding text:")
                print(f"  {text[:150]}...")

        # Generate embeddings (batch processing)
        print(f"\nEncoding {len(embedding_texts)} texts...")
        start_time = time.time()

        embeddings = self.model.encode(
            embedding_texts,
            show_progress_bar=True,
            convert_to_numpy=True
        )

        encode_time = time.time() - start_time

        print(f"✓ Generated embeddings in {encode_time:.2f}s")
        print(f"✓ Embedding shape: {embeddings.shape}")

        # Verify embeddings are normalized (L2 norm ≈ 1.0)
        norms = np.linalg.norm(embeddings, axis=1)
        print(f"✓ L2 norms (should be ~1.0): min={norms.min():.4f}, max={norms.max():.4f}, mean={norms.mean():.4f}")

        return embeddings

    def save_embeddings(self, contexts: List[Dict], embeddings: np.ndarray,
                       output_dir: str = "rag/embeddings"):
        """
        Save embeddings and metadata

        Args:
            contexts: Anomaly contexts
            embeddings: Generated embeddings
            output_dir: Output directory
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        # Save embeddings as numpy array
        embeddings_file = output_path / "anomaly_embeddings.npy"
        np.save(embeddings_file, embeddings)
        print(f"\n✓ Saved embeddings to: {embeddings_file}")

        # Save metadata (contexts without embeddings)
        metadata_file = output_path / "anomaly_metadata.json"
        with open(metadata_file, 'w') as f:
            json.dump(contexts, f, indent=2)
        print(f"✓ Saved metadata to: {metadata_file}")

        # Save embedding configuration
        config = {
            'model_name': self.model_name,
            'embedding_dim': self.embedding_dim,
            'num_contexts': len(contexts),
            'embedding_shape': list(embeddings.shape),
            'created_at': time.strftime('%Y-%m-%d %H:%M:%S')
        }

        config_file = output_path / "embedding_config.json"
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=2)
        print(f"✓ Saved config to: {config_file}")

    def compute_similarity_matrix(self, embeddings: np.ndarray) -> np.ndarray:
        """
        Compute pairwise cosine similarity matrix

        Useful for analyzing similarity between anomalies

        Args:
            embeddings: Embedding matrix (n, d)

        Returns:
            Similarity matrix (n, n)
        """
        # Normalize embeddings (if not already)
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        embeddings_normalized = embeddings / norms

        # Cosine similarity = dot product (since normalized)
        similarity_matrix = embeddings_normalized @ embeddings_normalized.T

        return similarity_matrix

    def analyze_embeddings(self, contexts: List[Dict], embeddings: np.ndarray):
        """
        Analyze embedding quality and similarity patterns

        Args:
            contexts: Anomaly contexts
            embeddings: Generated embeddings
        """
        print("\n" + "=" * 70)
        print("Embedding Analysis")
        print("=" * 70)

        # Compute similarity matrix
        sim_matrix = self.compute_similarity_matrix(embeddings)

        # Find most similar pairs (excluding self-similarity)
        print("\nMost Similar Anomaly Pairs:")
        np.fill_diagonal(sim_matrix, -1)  # Ignore self-similarity

        for i in range(min(3, len(contexts))):
            # Find highest similarity for each anomaly
            max_sim_idx = np.argmax(sim_matrix[i])
            max_sim = sim_matrix[i, max_sim_idx]

            if max_sim > 0:
                print(f"\n  Pair {i+1}:")
                print(f"    Anomaly A: {contexts[i]['id']}")
                print(f"      {contexts[i]['description'][:60]}...")
                print(f"    Anomaly B: {contexts[max_sim_idx]['id']}")
                print(f"      {contexts[max_sim_idx]['description'][:60]}...")
                print(f"    Similarity: {max_sim:.4f}")

        # Statistics
        print(f"\nSimilarity Statistics:")
        print(f"  Mean similarity: {sim_matrix[sim_matrix > 0].mean():.4f}")
        print(f"  Max similarity:  {sim_matrix.max():.4f}")
        print(f"  Min similarity:  {sim_matrix[sim_matrix > 0].min():.4f}")


def main():
    """Main execution"""
    print("=" * 70)
    print("Phase 4: Generate Embeddings for Anomaly Contexts")
    print("=" * 70)
    print()

    # Initialize generator
    generator = EmbeddingGenerator(model_name='all-MiniLM-L6-v2')

    # Load model
    generator.load_model()

    # Load anomaly contexts
    contexts_file = "rag/anomaly_contexts.json"
    contexts = generator.load_anomaly_contexts(contexts_file)

    # Generate embeddings
    embeddings = generator.generate_embeddings(contexts)

    # Save embeddings
    generator.save_embeddings(contexts, embeddings)

    # Analyze embeddings
    generator.analyze_embeddings(contexts, embeddings)

    # Final summary
    print("\n" + "=" * 70)
    print("✅ Embedding Generation Complete!")
    print("=" * 70)
    print(f"Generated embeddings: {embeddings.shape}")
    print(f"Model: {generator.model_name}")
    print(f"Embedding dimension: {generator.embedding_dim}")
    print(f"Output directory: rag/embeddings/")
    print()
    print("Files created:")
    print("  - anomaly_embeddings.npy (embedding vectors)")
    print("  - anomaly_metadata.json (anomaly contexts)")
    print("  - embedding_config.json (configuration)")
    print()
    print("Next step: Store in ChromaDB (run rag/store_in_chromadb.py)")


if __name__ == "__main__":
    main()
