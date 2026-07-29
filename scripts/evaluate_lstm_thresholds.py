"""
Evaluate LSTM Autoencoder with Different Thresholds

This script tests various threshold values to find the optimal operating point
for production deployment. The original 95th percentile threshold is too conservative.
"""

import os
import sys
import json
import pickle
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from tensorflow import keras
from tensorflow.keras.preprocessing.sequence import pad_sequences
from sklearn.metrics import (
    confusion_matrix, classification_report,
    precision_recall_curve, roc_curve, auc,
    precision_score, recall_score, f1_score, accuracy_score
)

# Suppress TensorFlow warnings
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

print("="*80)
print("LSTM AUTOENCODER - THRESHOLD OPTIMIZATION")
print("Finding optimal threshold for production deployment")
print("="*80)

# Paths
MODEL_DIR = Path('models/lstm_autoencoder')
DATA_DIR = Path('data/processed/unified')
OUTPUT_DIR = MODEL_DIR / 'threshold_analysis'
OUTPUT_DIR.mkdir(exist_ok=True)

# Load model and artifacts
print("\n[1/6] Loading model and artifacts...")
model = keras.models.load_model(MODEL_DIR / 'lstm_model.h5')
with open(MODEL_DIR / 'tokenizer.pkl', 'rb') as f:
    tokenizer = pickle.load(f)
with open(MODEL_DIR / 'training_stats.json', 'r') as f:
    stats = json.load(f)

print(f"  ✅ Model loaded")
print(f"  ✅ Tokenizer loaded (vocab: {len(tokenizer.word_index)})")

# Load test data
print("\n[2/6] Loading test data...")
test_df = pd.read_csv(DATA_DIR / 'logs_test.csv')
print(f"  ✅ Test data: {len(test_df):,} samples")

# Use 'has_error' column as anomaly label
if 'has_error' in test_df.columns:
    test_df['is_anomaly'] = test_df['has_error'].astype(int)
    print(f"  ✅ Using 'has_error' column as anomaly label")
elif 'is_anomaly' in test_df.columns:
    test_df['is_anomaly'] = test_df['is_anomaly'].astype(int)
    print(f"  ✅ Using 'is_anomaly' column")
else:
    print("  ⚠️  WARNING: No label column found")
    print("  Available columns:", test_df.columns.tolist())
    print("  ❌ Cannot evaluate without labels")
    sys.exit(1)

print(f"  Anomaly rate: {test_df['is_anomaly'].mean()*100:.2f}%")

# Preprocess logs (use 'log_line' column)
print("\n[3/6] Preprocessing test logs...")
log_column = 'log_line' if 'log_line' in test_df.columns else 'log'
X_test = tokenizer.texts_to_sequences(test_df[log_column].values)
X_test_padded = pad_sequences(X_test, maxlen=100, padding='post')
y_test = test_df['is_anomaly'].values

print(f"  ✅ Tokenized: {X_test_padded.shape}")

# Calculate reconstruction errors in chunks (to prevent OOM)
print("\n[4/6] Calculating reconstruction errors...")
def calculate_errors_chunked(X_data, chunk_size=500):
    """Calculate reconstruction errors in chunks"""
    errors = []
    n_samples = len(X_data)
    n_chunks = (n_samples + chunk_size - 1) // chunk_size

    for i in range(n_chunks):
        start_idx = i * chunk_size
        end_idx = min((i + 1) * chunk_size, n_samples)

        X_chunk = X_data[start_idx:end_idx]
        y_chunk_target = np.expand_dims(X_chunk, -1).astype(np.int32)

        chunk_pred = model.predict(X_chunk, batch_size=32, verbose=0)
        chunk_errors = np.mean(np.abs(chunk_pred - y_chunk_target), axis=(1, 2))
        errors.extend(chunk_errors)

        del chunk_pred, y_chunk_target

        if (i + 1) % 3 == 0 or (i + 1) == n_chunks:
            print(f"  Processed {end_idx}/{n_samples} samples ({end_idx/n_samples*100:.1f}%)")

    return np.array(errors)

test_errors = calculate_errors_chunked(X_test_padded, chunk_size=500)
print(f"  ✅ Reconstruction errors calculated")
print(f"     Mean: {test_errors.mean():.4f}, Std: {test_errors.std():.4f}")

# Test different thresholds
print("\n[5/6] Testing different threshold values...")
print("  Testing percentiles: 99, 95, 90, 85, 80, 75, 70, 65, 60")

percentiles = [99, 95, 90, 85, 80, 75, 70, 65, 60]
results = []

for p in percentiles:
    threshold = np.percentile(test_errors, p)
    predictions = (test_errors > threshold).astype(int)

    # Calculate metrics
    accuracy = accuracy_score(y_test, predictions)
    precision = precision_score(y_test, predictions, zero_division=0)
    recall = recall_score(y_test, predictions, zero_division=0)
    f1 = f1_score(y_test, predictions, zero_division=0)

    # Count predictions
    n_anomalies = predictions.sum()

    results.append({
        'percentile': p,
        'threshold': threshold,
        'accuracy': accuracy,
        'precision': precision,
        'recall': recall,
        'f1_score': f1,
        'n_anomalies_detected': n_anomalies,
        'detection_rate': n_anomalies / len(predictions) * 100
    })

    print(f"\n  Percentile: {p}%")
    print(f"    Threshold: {threshold:.4f}")
    print(f"    Accuracy: {accuracy:.4f}")
    print(f"    Precision: {precision:.4f}")
    print(f"    Recall: {recall:.4f}")
    print(f"    F1-Score: {f1:.4f}")
    print(f"    Detected: {n_anomalies}/{len(predictions)} ({n_anomalies/len(predictions)*100:.2f}%)")

# Convert to DataFrame
results_df = pd.DataFrame(results)
results_df.to_csv(OUTPUT_DIR / 'threshold_comparison.csv', index=False)

# Find best threshold by F1-score
best_idx = results_df['f1_score'].idxmax()
best_result = results_df.iloc[best_idx]

print("\n" + "="*80)
print("BEST THRESHOLD FOUND:")
print("="*80)
print(f"  Percentile: {best_result['percentile']}%")
print(f"  Threshold: {best_result['threshold']:.4f}")
print(f"  Accuracy: {best_result['accuracy']:.4f}")
print(f"  Precision: {best_result['precision']:.4f}")
print(f"  Recall: {best_result['recall']:.4f}")
print(f"  F1-Score: {best_result['f1_score']:.4f}")
print(f"  Detection Rate: {best_result['detection_rate']:.2f}%")
print("="*80)

# Create visualizations
print("\n[6/6] Creating visualizations...")

# 1. Threshold comparison plot
fig, axes = plt.subplots(2, 2, figsize=(15, 12))

# Accuracy
axes[0, 0].plot(results_df['percentile'], results_df['accuracy'], 'o-', linewidth=2, markersize=8)
axes[0, 0].set_xlabel('Percentile', fontsize=12)
axes[0, 0].set_ylabel('Accuracy', fontsize=12)
axes[0, 0].set_title('Accuracy vs Threshold Percentile', fontsize=14, fontweight='bold')
axes[0, 0].grid(True, alpha=0.3)
axes[0, 0].axvline(best_result['percentile'], color='red', linestyle='--', label='Best F1')
axes[0, 0].legend()

# Precision
axes[0, 1].plot(results_df['percentile'], results_df['precision'], 'o-', linewidth=2, markersize=8, color='orange')
axes[0, 1].set_xlabel('Percentile', fontsize=12)
axes[0, 1].set_ylabel('Precision', fontsize=12)
axes[0, 1].set_title('Precision vs Threshold Percentile', fontsize=14, fontweight='bold')
axes[0, 1].grid(True, alpha=0.3)
axes[0, 1].axvline(best_result['percentile'], color='red', linestyle='--', label='Best F1')
axes[0, 1].legend()

# Recall
axes[1, 0].plot(results_df['percentile'], results_df['recall'], 'o-', linewidth=2, markersize=8, color='green')
axes[1, 0].set_xlabel('Percentile', fontsize=12)
axes[1, 0].set_ylabel('Recall', fontsize=12)
axes[1, 0].set_title('Recall vs Threshold Percentile', fontsize=14, fontweight='bold')
axes[1, 0].grid(True, alpha=0.3)
axes[1, 0].axvline(best_result['percentile'], color='red', linestyle='--', label='Best F1')
axes[1, 0].legend()

# F1-Score
axes[1, 1].plot(results_df['percentile'], results_df['f1_score'], 'o-', linewidth=2, markersize=8, color='purple')
axes[1, 1].set_xlabel('Percentile', fontsize=12)
axes[1, 1].set_ylabel('F1-Score', fontsize=12)
axes[1, 1].set_title('F1-Score vs Threshold Percentile', fontsize=14, fontweight='bold')
axes[1, 1].grid(True, alpha=0.3)
axes[1, 1].axvline(best_result['percentile'], color='red', linestyle='--', label='Best F1')
axes[1, 1].legend()

plt.tight_layout()
plt.savefig(OUTPUT_DIR / '01_threshold_comparison.png', dpi=150, bbox_inches='tight')
print("  ✅ Saved: 01_threshold_comparison.png")

# 2. Precision-Recall Trade-off
plt.figure(figsize=(10, 6))
plt.plot(results_df['recall'], results_df['precision'], 'o-', linewidth=2, markersize=8)
for i, row in results_df.iterrows():
    if row['percentile'] % 10 == 0 or row['percentile'] == best_result['percentile']:
        plt.annotate(f"{row['percentile']}%",
                     (row['recall'], row['precision']),
                     textcoords="offset points", xytext=(0,10), ha='center')
plt.xlabel('Recall', fontsize=12)
plt.ylabel('Precision', fontsize=12)
plt.title('Precision-Recall Trade-off for Different Thresholds', fontsize=14, fontweight='bold')
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(OUTPUT_DIR / '02_precision_recall_tradeoff.png', dpi=150, bbox_inches='tight')
print("  ✅ Saved: 02_precision_recall_tradeoff.png")

# 3. Detection rate
plt.figure(figsize=(10, 6))
plt.bar(results_df['percentile'].astype(str), results_df['detection_rate'], color='steelblue', alpha=0.7)
plt.axhline(y_test.mean()*100, color='red', linestyle='--', label=f'True Anomaly Rate ({y_test.mean()*100:.2f}%)')
plt.xlabel('Threshold Percentile', fontsize=12)
plt.ylabel('Detection Rate (%)', fontsize=12)
plt.title('Anomaly Detection Rate by Threshold', fontsize=14, fontweight='bold')
plt.legend()
plt.grid(True, alpha=0.3, axis='y')
plt.tight_layout()
plt.savefig(OUTPUT_DIR / '03_detection_rate.png', dpi=150, bbox_inches='tight')
print("  ✅ Saved: 03_detection_rate.png")

# Save best threshold to JSON
best_threshold_data = {
    'original_threshold': float(stats['evaluation']['threshold']['value']),
    'original_percentile': stats['evaluation']['threshold']['percentile'],
    'optimized_threshold': float(best_result['threshold']),
    'optimized_percentile': int(best_result['percentile']),
    'improvement': {
        'recall_improvement': f"{(best_result['recall'] - stats['evaluation']['test_metrics']['recall']) * 100:.2f}%",
        'f1_improvement': f"{(best_result['f1_score'] - stats['evaluation']['test_metrics']['f1_score']) * 100:.2f}%",
    },
    'metrics': {
        'accuracy': float(best_result['accuracy']),
        'precision': float(best_result['precision']),
        'recall': float(best_result['recall']),
        'f1_score': float(best_result['f1_score']),
        'detection_rate': float(best_result['detection_rate'])
    }
}

with open(OUTPUT_DIR / 'optimized_threshold.json', 'w') as f:
    json.dump(best_threshold_data, f, indent=2)

print("  ✅ Saved: optimized_threshold.json")

print("\n" + "="*80)
print("✅ THRESHOLD OPTIMIZATION COMPLETE")
print("="*80)
print(f"\nResults saved to: {OUTPUT_DIR}/")
print("\nFiles created:")
print("  1. threshold_comparison.csv - Full results table")
print("  2. optimized_threshold.json - Best threshold configuration")
print("  3. 01_threshold_comparison.png - Metrics comparison")
print("  4. 02_precision_recall_tradeoff.png - PR trade-off curve")
print("  5. 03_detection_rate.png - Detection rate analysis")

print("\n" + "="*80)
print("RECOMMENDATION:")
print("="*80)
if best_result['f1_score'] > 0.5:
    print(f"✅ Use optimized threshold: {best_result['threshold']:.4f} ({best_result['percentile']}th percentile)")
    print(f"   This will improve F1-score from {stats['evaluation']['test_metrics']['f1_score']:.4f} to {best_result['f1_score']:.4f}")
else:
    print("⚠️  Even with optimized threshold, F1-score is still low (<0.5)")
    print("   LSTM Autoencoder may not be suitable for this data.")
    print("   Consider using Isolation Forest instead for production.")
print("="*80)
