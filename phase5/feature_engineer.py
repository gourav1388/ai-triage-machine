"""
Feature Engineering for Real-Time Anomaly Detection
====================================================

This module provides feature engineering that matches Phase 3 training exactly.
Uses the corrected feature order identified in Phase 5 Task 1.

Author: Research Student (BITS Pilani)
Date: July 2, 2026
Phase: 5 - Real-Time Integration
"""

import numpy as np
import pandas as pd
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)


class FeatureEngineer:
    """
    Feature engineering for real-time anomaly detection

    Extracts 14 features in EXACT order used during Phase 3 training.
    """

    def __init__(self):
        """Initialize feature engineer with correct feature order"""

        # 14 features in EXACT training order (from Phase 5 Task 1 diagnosis)
        self.feature_order = [
            # Raw CPU metrics (features 0-2)
            'node_cpu_seconds_total&cpu=0&mode=user',
            'node_cpu_seconds_total&cpu=0&mode=system',
            'node_cpu_seconds_total&cpu=0&mode=idle',
            # Raw memory metrics (features 3-5)
            'node_memory_MemTotal_bytes',
            'node_memory_MemAvailable_bytes',
            'node_memory_MemFree_bytes',
            # Load metrics (features 6-8)
            'node_load1',
            'node_load5',
            'node_load15',
            # Go runtime metrics (features 9-11)
            'go_goroutines',
            'go_memstats_alloc_bytes',
            'go_gc_duration_seconds_sum',
            # Derived metrics (features 12-13)
            'cpu_utilization',
            'memory_utilization'
        ]

        logger.info(f"FeatureEngineer initialized with {len(self.feature_order)} features")

    def transform(self, metrics: Dict) -> np.ndarray:
        """
        Transform raw metrics into feature vector

        Args:
            metrics: Dictionary of metric_name -> value

        Returns:
            Feature vector (14,) in correct training order
        """
        features = []

        for feature_name in self.feature_order:
            # Get metric value, default to 0 if missing
            value = metrics.get(feature_name, 0.0)

            # Handle NaN/inf
            if np.isnan(value) or np.isinf(value):
                value = 0.0

            features.append(float(value))

        return np.array(features)

    def transform_batch(self, metrics_list: List[Dict]) -> np.ndarray:
        """
        Transform batch of metrics into feature matrix

        Args:
            metrics_list: List of metric dictionaries

        Returns:
            Feature matrix (n_samples, 14)
        """
        return np.array([self.transform(metrics) for metrics in metrics_list])

    def calculate_derived_metrics(self, raw_metrics: Dict) -> Dict:
        """
        Calculate derived metrics (cpu_utilization, memory_utilization)
        from raw Prometheus metrics

        Args:
            raw_metrics: Raw Prometheus metrics

        Returns:
            Dictionary with derived metrics added
        """
        metrics = raw_metrics.copy()

        # CPU Utilization (from CPU rate)
        # NOTE: Prometheus client now returns rate() values (per-second usage over 1m window)
        # Values are 0.0 to 1.0 representing the fraction of time spent in each mode
        # Formula: 100 - (idle_rate / total_rate) * 100
        # This gives us current CPU utilization percentage (0-100%)
        cpu_user = raw_metrics.get('node_cpu_seconds_total&cpu=0&mode=user', 0)
        cpu_system = raw_metrics.get('node_cpu_seconds_total&cpu=0&mode=system', 0)
        cpu_idle = raw_metrics.get('node_cpu_seconds_total&cpu=0&mode=idle', 0)

        cpu_total = cpu_user + cpu_system + cpu_idle
        if cpu_total > 0:
            # Calculate percentage: (1 - idle_fraction) * 100
            metrics['cpu_utilization'] = 100 - (cpu_idle / cpu_total * 100)
        else:
            metrics['cpu_utilization'] = 0.0

        # Memory Utilization
        # Formula: ((MemTotal - MemAvailable) / MemTotal) * 100
        mem_total = raw_metrics.get('node_memory_MemTotal_bytes', 0)
        mem_available = raw_metrics.get('node_memory_MemAvailable_bytes', 0)

        if mem_total > 0:
            metrics['memory_utilization'] = ((mem_total - mem_available) / mem_total) * 100
        else:
            metrics['memory_utilization'] = 0.0

        return metrics

    def validate_features(self, features: np.ndarray) -> bool:
        """
        Validate feature vector

        Args:
            features: Feature vector

        Returns:
            True if valid, False otherwise
        """
        # Check shape
        if features.shape != (14,):
            logger.error(f"Invalid feature shape: {features.shape}, expected (14,)")
            return False

        # Check for all NaN/inf
        if np.all(np.isnan(features)) or np.all(np.isinf(features)):
            logger.error("All features are NaN/inf")
            return False

        # Check for reasonable ranges
        # CPU utilization (feature 12) should be 0-100
        cpu_util = features[12]
        if not (0 <= cpu_util <= 100):
            logger.warning(f"CPU utilization out of range: {cpu_util:.2f}%")

        # Memory utilization (feature 13) should be 0-100
        mem_util = features[13]
        if not (0 <= mem_util <= 100):
            logger.warning(f"Memory utilization out of range: {mem_util:.2f}%")

        return True

    def extract_from_dataframe(self, df: pd.DataFrame) -> np.ndarray:
        """
        Extract features from pandas DataFrame

        Compatible with Phase 2/3 data format.

        Args:
            df: DataFrame with metrics columns

        Returns:
            Feature matrix (n_samples, 14)
        """
        # Check if all required columns exist
        missing_cols = [col for col in self.feature_order if col not in df.columns]
        if missing_cols:
            logger.warning(f"Missing columns: {missing_cols}")

        # Extract features in correct order
        X = df[self.feature_order].values

        # Handle NaN/inf
        X = np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)

        return X

    def get_feature_names(self) -> List[str]:
        """Get list of feature names in order"""
        return self.feature_order.copy()

    def get_feature_description(self, feature_idx: int) -> str:
        """
        Get human-readable description of feature

        Args:
            feature_idx: Feature index (0-13)

        Returns:
            Description string
        """
        descriptions = [
            "CPU User Mode Time (seconds)",
            "CPU System Mode Time (seconds)",
            "CPU Idle Time (seconds)",
            "Total Memory (bytes)",
            "Available Memory (bytes)",
            "Free Memory (bytes)",
            "System Load (1 minute)",
            "System Load (5 minutes)",
            "System Load (15 minutes)",
            "Go Goroutines Count",
            "Go Memory Allocated (bytes)",
            "Go GC Duration (seconds)",
            "CPU Utilization (%)",
            "Memory Utilization (%)"
        ]

        if 0 <= feature_idx < len(descriptions):
            return descriptions[feature_idx]
        else:
            return "Unknown feature"


def main():
    """Example usage"""
    import logging
    logging.basicConfig(level=logging.INFO)

    # Initialize
    engineer = FeatureEngineer()

    print("Feature Engineering Test")
    print("=" * 70)
    print()

    # Example metrics (from Prometheus)
    example_metrics = {
        'node_cpu_seconds_total&cpu=0&mode=user': 237728.94,
        'node_cpu_seconds_total&cpu=0&mode=system': 106488.73,
        'node_cpu_seconds_total&cpu=0&mode=idle': 8283451.48,
        'node_memory_MemTotal_bytes': 66889011200,
        'node_memory_MemAvailable_bytes': 37273671469,
        'node_memory_MemFree_bytes': 14538724821,
        'node_load1': 7.41,
        'node_load5': 2.64,
        'node_load15': 1.79,
        'go_goroutines': 7,
        'go_memstats_alloc_bytes': 2575584,
        'go_gc_duration_seconds_sum': 0.000169766,
    }

    # Calculate derived metrics
    print("Step 1: Calculate derived metrics...")
    metrics_with_derived = engineer.calculate_derived_metrics(example_metrics)
    print(f"  CPU Utilization: {metrics_with_derived['cpu_utilization']:.2f}%")
    print(f"  Memory Utilization: {metrics_with_derived['memory_utilization']:.2f}%")
    print()

    # Transform to features
    print("Step 2: Transform to feature vector...")
    features = engineer.transform(metrics_with_derived)
    print(f"  Feature vector shape: {features.shape}")
    print(f"  Features: {features}")
    print()

    # Validate
    print("Step 3: Validate features...")
    valid = engineer.validate_features(features)
    print(f"  Valid: {valid}")
    print()

    # Show feature descriptions
    print("Feature Descriptions:")
    for i, name in enumerate(engineer.get_feature_names()):
        desc = engineer.get_feature_description(i)
        value = features[i]
        print(f"  {i:2d}. {name:50s} = {value:15.2f} | {desc}")

    print()
    print("=" * 70)
    print("✅ Feature Engineering Test Complete")


if __name__ == "__main__":
    main()
