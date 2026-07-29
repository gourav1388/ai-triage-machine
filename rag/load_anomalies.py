"""
Load Anomaly Detection Results from Phase 3
============================================

This script loads the test data and model predictions from Phase 3,
identifies detected anomalies, and prepares them for embedding generation.

Author: Research Student (BITS Pilani)
Date: July 2, 2026
Phase: 4 - RAG + LLM Integration
"""

import os
import sys
import json
import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, List, Tuple

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))


class AnomalyLoader:
    """Load and process anomaly detection results from Phase 3"""

    def __init__(self, data_dir: str = "data/processed/lo2_microservice",
                 models_dir: str = "models"):
        """
        Initialize anomaly loader

        Args:
            data_dir: Directory containing processed data
            models_dir: Directory containing trained models
        """
        self.data_dir = Path(data_dir)
        self.models_dir = Path(models_dir)

        # Feature names (14 features from Phase 2)
        self.feature_names = [
            'cpu_usage_mean', 'cpu_usage_std', 'cpu_usage_max',
            'memory_usage_mean', 'memory_usage_std', 'memory_usage_max',
            'network_rx_mean', 'network_rx_std',
            'network_tx_mean', 'network_tx_std',
            'disk_io_read_mean', 'disk_io_write_mean',
            'request_rate_mean', 'error_rate_mean'
        ]

    def load_test_data(self) -> Tuple[np.ndarray, np.ndarray]:
        """
        Load test metrics from Phase 2 and engineer features

        Returns:
            X_test: Test features (n_samples, 14)
            y_test: Test labels (n_samples,)
        """
        print("Loading test data from Phase 2...")

        # Load metrics from unified dataset
        test_metrics_path = Path("data/processed/unified/metrics_test.csv")

        if not test_metrics_path.exists():
            raise FileNotFoundError(
                f"Test metrics not found: {test_metrics_path}"
            )

        df_test = pd.read_csv(test_metrics_path)
        print(f"✓ Loaded test metrics: {df_test.shape}")

        # Extract features in EXACT order used during Phase 3 training
        X_test = self._extract_features_correct_order(df_test)
        print(f"✓ Extracted features: {X_test.shape}")

        # No ground truth labels for unsupervised learning
        y_test = np.zeros(len(X_test))

        return X_test, y_test

    def _extract_features_correct_order(self, df: pd.DataFrame) -> np.ndarray:
        """
        Extract 14 features in EXACT order used during Phase 3 training

        CRITICAL: Feature order must match Phase 3 training exactly.
        Diagnostic showed Hypothesis 1 (this order) gives 3.88% anomaly rate.
        Hypothesis 2 (different order) gives 100% anomaly rate.

        Feature Order (based on diagnosis):
        1-3:   node_cpu_seconds_total (user, system, idle)
        4-6:   node_memory_* (MemTotal, MemAvailable, MemFree)
        7-9:   node_load (load1, load5, load15)
        10-12: go_* (goroutines, memstats_alloc_bytes, gc_duration_seconds_sum)
        13-14: cpu_utilization, memory_utilization (derived)

        Args:
            df: DataFrame with raw metrics (multiple rows)

        Returns:
            Feature matrix (n_samples, 14)
        """
        # Define feature columns in EXACT training order
        feature_columns = [
            # Raw CPU metrics (features 1-3)
            'node_cpu_seconds_total&cpu=0&mode=user',
            'node_cpu_seconds_total&cpu=0&mode=system',
            'node_cpu_seconds_total&cpu=0&mode=idle',
            # Raw memory metrics (features 4-6)
            'node_memory_MemTotal_bytes',
            'node_memory_MemAvailable_bytes',
            'node_memory_MemFree_bytes',
            # Load metrics (features 7-9)
            'node_load1',
            'node_load5',
            'node_load15',
            # Go runtime metrics (features 10-12)
            'go_goroutines',
            'go_memstats_alloc_bytes',
            'go_gc_duration_seconds_sum',
            # Derived metrics (features 13-14)
            'cpu_utilization',
            'memory_utilization'
        ]

        # Extract features in exact order
        X = df[feature_columns].values

        # Handle NaN/inf values (fill with 0)
        X = np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)

        return X

    def load_model_predictions(self, model_name: str) -> Dict:
        """
        Load predictions from a specific model

        Args:
            model_name: Name of model (e.g., 'isolation_forest')

        Returns:
            Dictionary with predictions, scores, and metadata
        """
        model_dir = self.models_dir / model_name

        # Try to load predictions file
        predictions_file = model_dir / "test_predictions.npz"

        if predictions_file.exists():
            # Load saved predictions
            data = np.load(predictions_file)
            return {
                'predictions': data['predictions'],
                'scores': data.get('scores', np.zeros(len(data['predictions']))),
                'anomaly_indices': np.where(data['predictions'] == -1)[0]
            }
        else:
            # Model file exists but predictions not saved
            # We'll need to load model and re-run predictions
            print(f"⚠ No saved predictions for {model_name}")
            print(f"  Will generate predictions on-the-fly")
            return None

    def get_anomaly_contexts(self, X_test: np.ndarray, y_test: np.ndarray,
                            model_name: str = "isolation_forest") -> List[Dict]:
        """
        Extract anomaly contexts for detected anomalies

        Args:
            X_test: Test features
            y_test: Test labels (ground truth)
            model_name: Model to use for predictions

        Returns:
            List of anomaly context dictionaries
        """
        print(f"\nExtracting anomaly contexts using {model_name}...")

        # Load model predictions
        pred_data = self.load_model_predictions(model_name)

        if pred_data is None:
            # Generate predictions on-the-fly
            pred_data = self._generate_predictions(X_test, model_name)

        anomaly_indices = pred_data['anomaly_indices']
        predictions = pred_data['predictions']
        scores = pred_data['scores']

        print(f"✓ Found {len(anomaly_indices)} anomalies")

        # Build anomaly contexts
        contexts = []

        for idx in anomaly_indices:
            # Extract features for this anomaly
            features = X_test[idx]

            # Create human-readable context
            context = {
                'id': f"anomaly_{model_name}_{idx:04d}",
                'model': model_name,
                'sample_index': int(idx),
                'anomaly_score': float(scores[idx]),
                'ground_truth': int(y_test[idx]) if len(y_test) > idx else 0,

                # Feature values
                'features': {
                    name: float(value)
                    for name, value in zip(self.feature_names, features)
                },

                # Human-readable description
                'description': self._generate_description(features),

                # Metadata
                'metadata': {
                    'detection_method': model_name,
                    'confidence': abs(float(scores[idx])),
                    'severity': self._calculate_severity(features)
                }
            }

            contexts.append(context)

        return contexts

    def _generate_description(self, features: np.ndarray) -> str:
        """
        Generate human-readable description of anomaly

        Feature order (from _extract_features_correct_order):
        0-2:   node_cpu_seconds_total (user, system, idle) - raw seconds
        3-5:   node_memory_* (MemTotal, MemAvailable, MemFree) - raw bytes
        6-8:   node_load (load1, load5, load15) - load averages
        9-11:  go_* (goroutines, memstats_alloc_bytes, gc_duration) - raw values
        12-13: cpu_utilization, memory_utilization - percentages (0-100)

        Args:
            features: Feature vector (14 values)

        Returns:
            Natural language description
        """
        # Extract key metrics (correct feature positions)
        # Features 6-8: Load averages
        load1, load5, load15 = features[6], features[7], features[8]
        # Features 12-13: Derived percentages (0-100 range)
        cpu_util, mem_util = features[12], features[13]

        # Build description
        desc_parts = []

        # CPU utilization (features[12] is already percentage 0-100)
        if cpu_util > 70:
            desc_parts.append(f"High CPU usage ({cpu_util:.1f}%)")
        elif cpu_util < 10:
            desc_parts.append(f"Unusually low CPU usage ({cpu_util:.1f}%)")

        # Memory utilization (features[13] is already percentage 0-100)
        if mem_util > 70:
            desc_parts.append(f"High memory usage ({mem_util:.1f}%)")
        elif mem_util < 10:
            desc_parts.append(f"Unusually low memory usage ({mem_util:.1f}%)")

        # Load averages (features 6-8)
        if load1 > 8 or load5 > 6:
            desc_parts.append(f"High system load (1m: {load1:.2f}, 5m: {load5:.2f})")
        elif load1 < 0.5:
            desc_parts.append(f"Low system load ({load1:.2f})")

        # Go goroutines (feature 9)
        goroutines = features[9]
        if goroutines > 100:
            desc_parts.append(f"High goroutine count ({goroutines:.0f})")

        # Combine
        if desc_parts:
            return " | ".join(desc_parts)
        else:
            return "Anomalous pattern detected in system metrics"

    def _calculate_severity(self, features: np.ndarray) -> str:
        """
        Calculate anomaly severity based on feature values

        Uses features 12-13 (cpu_utilization, memory_utilization) which are
        percentages in 0-100 range.

        Args:
            features: Feature vector

        Returns:
            Severity level: 'low', 'medium', 'high', 'critical'
        """
        # Features 12-13: cpu_utilization, memory_utilization (0-100 range)
        cpu_util, mem_util = features[12], features[13]
        # Feature 6: load1 (system load)
        load1 = features[6]

        # Critical: Resource exhaustion (>90%)
        if cpu_util > 90 or mem_util > 90:
            return 'critical'

        # High: Heavy load (>75%) or high system load
        if cpu_util > 75 or mem_util > 75 or load1 > 10:
            return 'high'

        # Medium: Elevated (>60%)
        if cpu_util > 60 or mem_util > 60:
            return 'medium'

        # Low: Minor deviations
        return 'low'

    def _generate_predictions(self, X_test: np.ndarray, model_name: str) -> Dict:
        """
        Generate predictions on-the-fly using trained model

        Args:
            X_test: Test features (unscaled)
            model_name: Model to load

        Returns:
            Dictionary with predictions and scores
        """
        print(f"  Loading model and generating predictions...")

        # Load scaler first (models expect scaled data)
        scaler_path = self.models_dir / model_name / "scaler.pkl"
        if not scaler_path.exists():
            # Try isolation_forest scaler (shared)
            scaler_path = self.models_dir / "isolation_forest" / "scaler.pkl"

        if scaler_path.exists():
            scaler = joblib.load(scaler_path)
            X_test_scaled = scaler.transform(X_test)
            print(f"  ✓ Loaded scaler and scaled features")
        else:
            X_test_scaled = X_test
            print(f"  ⚠ No scaler found, using unscaled features")

        # Load model
        model_path = self.models_dir / model_name / f"{model_name}_model.pkl"

        if not model_path.exists():
            # Try alternate names
            alt_names = {
                'isolation_forest': 'isolation_forest_model.pkl',
                'one_class_svm': 'svm_model.pkl',
                'local_outlier_factor': 'lof_model.pkl',
                'random_forest': 'rf_model.pkl',
                'autoencoder': 'autoencoder_model.h5',
                'lstm_autoencoder': 'lstm_model.h5'
            }
            if model_name in alt_names:
                model_path = self.models_dir / model_name / alt_names[model_name]

        if not model_path.exists():
            raise FileNotFoundError(f"Model not found: {model_path}")

        print(f"  ✓ Loading model: {model_path.name}")

        # Load and predict
        if model_path.suffix == '.pkl':
            model = joblib.load(model_path)
            predictions = model.predict(X_test_scaled)

            # Get anomaly scores
            if hasattr(model, 'decision_function'):
                scores = model.decision_function(X_test_scaled)
            elif hasattr(model, 'score_samples'):
                scores = model.score_samples(X_test_scaled)
            else:
                scores = np.zeros(len(predictions))

            print(f"  ✓ Generated predictions using {model.__class__.__name__}")
        else:
            # Neural network model
            try:
                from tensorflow import keras
                model = keras.models.load_model(model_path)

                # Reconstruction error as anomaly score
                reconstructions = model.predict(X_test_scaled, verbose=0)
                scores = np.mean((X_test_scaled - reconstructions) ** 2, axis=1)

                # Threshold for anomaly detection (top 5%)
                threshold = np.percentile(scores, 95)
                predictions = np.where(scores > threshold, -1, 1)

                print(f"  ✓ Generated predictions using neural network")
            except Exception as e:
                print(f"  ⚠ Error loading neural network: {e}")
                print(f"  Skipping {model_name}")
                return None

        anomaly_indices = np.where(predictions == -1)[0]

        print(f"  ✓ Detected {len(anomaly_indices)} anomalies ({len(anomaly_indices)/len(predictions)*100:.2f}%)")

        return {
            'predictions': predictions,
            'scores': scores,
            'anomaly_indices': anomaly_indices
        }

    def save_anomaly_contexts(self, contexts: List[Dict], output_file: str):
        """
        Save anomaly contexts to JSON file

        Args:
            contexts: List of anomaly context dictionaries
            output_file: Output JSON file path
        """
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w') as f:
            json.dump(contexts, f, indent=2)

        print(f"\n✓ Saved {len(contexts)} anomaly contexts to {output_file}")


def main():
    """Main execution"""
    print("=" * 70)
    print("Phase 4: Loading Anomalies from Phase 3")
    print("=" * 70)

    # Initialize loader
    loader = AnomalyLoader()

    # Load test data
    X_test, y_test = loader.load_test_data()

    # Get anomaly contexts from Isolation Forest (best performing model)
    contexts = loader.get_anomaly_contexts(X_test, y_test, model_name="isolation_forest")

    # Display sample
    if contexts:
        print("\n" + "=" * 70)
        print("Sample Anomaly Context:")
        print("=" * 70)
        print(json.dumps(contexts[0], indent=2))

    # Save contexts
    loader.save_anomaly_contexts(contexts, "rag/anomaly_contexts.json")

    print("\n" + "=" * 70)
    print("✅ Anomaly Loading Complete!")
    print("=" * 70)
    print(f"Total anomalies: {len(contexts)}")
    print(f"Output file: rag/anomaly_contexts.json")
    print("\nNext step: Generate embeddings (run rag/generate_embeddings.py)")


if __name__ == "__main__":
    main()
