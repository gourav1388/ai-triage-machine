"""
Diagnose Feature Engineering Mismatch
======================================

This script diagnoses the feature engineering mismatch between Phase 3 training
and local prediction to fix the 100% anomaly detection rate.

Author: Research Student (BITS Pilani)
Date: July 2, 2026
Phase: 5 - Real-Time Integration
"""

import os
import sys
import joblib
import numpy as np
import pandas as pd
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))


def diagnose_scaler():
    """Examine scaler to understand expected input"""
    print("=" * 70)
    print("Step 1: Examining Scaler")
    print("=" * 70)
    print()

    scaler_path = Path("models/isolation_forest/scaler.pkl")

    if not scaler_path.exists():
        print(f"❌ Scaler not found: {scaler_path}")
        return None

    scaler = joblib.load(scaler_path)

    print(f"Scaler type: {type(scaler).__name__}")
    print(f"\nScaler attributes:")
    print(f"  n_features_in_: {scaler.n_features_in_}")
    print(f"  n_samples_seen_: {scaler.n_samples_seen_}")

    if hasattr(scaler, 'mean_'):
        print(f"\n  Feature means (what scaler saw during training):")
        for i, mean in enumerate(scaler.mean_):
            print(f"    Feature {i}: mean={mean:.4f}, scale={scaler.scale_[i]:.4f}")

    print(f"\nScaler expects {scaler.n_features_in_} features")

    return scaler


def load_test_data():
    """Load test metrics to see what we're working with"""
    print("\n" + "=" * 70)
    print("Step 2: Loading Test Data")
    print("=" * 70)
    print()

    test_file = Path("data/processed/unified/metrics_test.csv")

    if not test_file.exists():
        print(f"❌ Test file not found: {test_file}")
        return None

    df = pd.read_csv(test_file)

    print(f"Test data shape: {df.shape}")
    print(f"\nAvailable columns:")
    for i, col in enumerate(df.columns, 1):
        if col in ['cpu_utilization', 'memory_utilization', 'node_load1', 'node_load5', 'node_load15']:
            sample_val = df[col].iloc[0] if len(df) > 0 else None
            print(f"  {i:2d}. {col:40s} | Sample: {sample_val}")

    print(f"\nFirst row sample:")
    if len(df) > 0:
        print(df.iloc[0][['cpu_utilization', 'memory_utilization', 'node_load1']].to_dict())

    return df


def examine_training_data():
    """Look at training data to understand feature engineering"""
    print("\n" + "=" * 70)
    print("Step 3: Examining Training Data")
    print("=" * 70)
    print()

    train_file = Path("data/processed/unified/metrics_train.csv")

    if not train_file.exists():
        print(f"❌ Training file not found: {train_file}")
        return None

    df_train = pd.read_csv(train_file)

    print(f"Training data shape: {df_train.shape}")
    print(f"Total columns: {len(df_train.columns)}")

    # Look for feature columns
    feature_cols = [col for col in df_train.columns if not col.startswith('timestamp') and col != 'source_file']

    print(f"\n Likely feature columns ({len(feature_cols)} features):")
    for i, col in enumerate(feature_cols[:20], 1):  # Show first 20
        dtype = df_train[col].dtype
        sample = df_train[col].iloc[0] if len(df_train) > 0 else None
        mean_val = df_train[col].mean() if pd.api.types.is_numeric_dtype(df_train[col]) else "N/A"
        print(f"  {i:2d}. {col:50s} | dtype={dtype} | mean={mean_val}")

    return df_train


def test_feature_engineering_hypothesis():
    """Test different feature engineering approaches"""
    print("\n" + "=" * 70)
    print("Step 4: Testing Feature Engineering Hypotheses")
    print("=" * 70)
    print()

    # Load data
    test_file = Path("data/processed/unified/metrics_test.csv")
    if not test_file.exists():
        print("Cannot test - no test data")
        return

    df_test = pd.read_csv(test_file)

    # Load scaler and model
    scaler_path = Path("models/isolation_forest/scaler.pkl")
    model_path = Path("models/isolation_forest/isolation_forest_model.pkl")

    if not scaler_path.exists() or not model_path.exists():
        print("Cannot test - missing scaler or model")
        return

    scaler = joblib.load(scaler_path)
    model = joblib.load(model_path)

    n_features_expected = scaler.n_features_in_

    print(f"Model expects {n_features_expected} features")
    print(f"\nTest data has {len(df_test.columns)} columns")

    # Hypothesis 1: Use raw columns directly (first n_features columns after timestamp)
    print("\n--- Hypothesis 1: Direct Column Selection ---")

    exclude_cols = ['timestamp', 'timestamp_unix', 'source_file']
    feature_cols = [col for col in df_test.columns if col not in exclude_cols]

    print(f"Available feature columns: {len(feature_cols)}")

    if len(feature_cols) >= n_features_expected:
        # Take first n_features_expected columns
        selected_cols = feature_cols[:n_features_expected]

        print(f"Selected {len(selected_cols)} columns:")
        for i, col in enumerate(selected_cols, 1):
            print(f"  {i:2d}. {col}")

        # Extract features
        X_test_h1 = df_test[selected_cols].values

        # Check for NaN/inf
        if np.any(np.isnan(X_test_h1)) or np.any(np.isinf(X_test_h1)):
            print(f"\n⚠️  Found NaN/inf values - filling with 0")
            X_test_h1 = np.nan_to_num(X_test_h1, 0)

        # Scale
        X_test_h1_scaled = scaler.transform(X_test_h1)

        # Predict
        predictions_h1 = model.predict(X_test_h1_scaled)
        anomaly_rate_h1 = (predictions_h1 == -1).sum() / len(predictions_h1) * 100

        print(f"\n✓ Predictions generated")
        print(f"  Anomaly rate: {anomaly_rate_h1:.2f}%")
        print(f"  Anomalies: {(predictions_h1 == -1).sum()}/{len(predictions_h1)}")

        if 3 <= anomaly_rate_h1 <= 10:
            print(f"  ✅ GOOD: Anomaly rate in expected range (3-10%)")
        elif anomaly_rate_h1 > 50:
            print(f"  ❌ BAD: Anomaly rate too high (>{50}%)")
        else:
            print(f"  ⚠️  MARGINAL: Anomaly rate outside typical range")

    else:
        print(f"❌ Not enough feature columns ({len(feature_cols)} < {n_features_expected})")

    # Hypothesis 2: Try specific columns in order
    print("\n--- Hypothesis 2: Specific Column Order ---")

    # Based on Phase 2 feature engineering
    expected_feature_order = [
        'cpu_utilization',
        'memory_utilization',
        'node_load1',
        'node_load5',
        'node_load15',
        'go_goroutines',
        'go_memstats_alloc_bytes',
        'go_gc_duration_seconds_sum',
        'node_cpu_seconds_total&cpu=0&mode=user',
        'node_cpu_seconds_total&cpu=0&mode=system',
        'node_cpu_seconds_total&cpu=0&mode=idle',
        'node_memory_MemTotal_bytes',
        'node_memory_MemAvailable_bytes',
        'node_memory_MemFree_bytes',
    ]

    available = [col for col in expected_feature_order if col in df_test.columns]

    print(f"Available from expected columns: {len(available)}/{len(expected_feature_order)}")

    if len(available) >= n_features_expected:
        selected_cols_h2 = available[:n_features_expected]

        print(f"Selected columns:")
        for i, col in enumerate(selected_cols_h2, 1):
            print(f"  {i:2d}. {col}")

        X_test_h2 = df_test[selected_cols_h2].values
        X_test_h2 = np.nan_to_num(X_test_h2, 0)
        X_test_h2_scaled = scaler.transform(X_test_h2)
        predictions_h2 = model.predict(X_test_h2_scaled)
        anomaly_rate_h2 = (predictions_h2 == -1).sum() / len(predictions_h2) * 100

        print(f"\n✓ Predictions generated")
        print(f"  Anomaly rate: {anomaly_rate_h2:.2f}%")

        if 3 <= anomaly_rate_h2 <= 10:
            print(f"  ✅ GOOD: Anomaly rate in expected range")
        elif anomaly_rate_h2 > 50:
            print(f"  ❌ BAD: Anomaly rate too high")


def main():
    """Main diagnosis"""
    print("\n" + "=" * 70)
    print("Feature Engineering Mismatch Diagnosis")
    print("=" * 70)
    print()

    # Step 1: Examine scaler
    scaler = diagnose_scaler()

    # Step 2: Load test data
    df_test = load_test_data()

    # Step 3: Examine training data
    df_train = examine_training_data()

    # Step 4: Test hypotheses
    test_feature_engineering_hypothesis()

    print("\n" + "=" * 70)
    print("Diagnosis Complete")
    print("=" * 70)
    print()
    print("Next steps:")
    print("1. Identify correct feature order from training data")
    print("2. Update load_anomalies.py to use correct features")
    print("3. Re-run anomaly detection to verify ~5% anomaly rate")


if __name__ == "__main__":
    main()
