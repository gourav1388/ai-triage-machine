# Isolation Forest Training Report

**Phase 3: Model Training - Metrics Anomaly Detection**

**Date**: June 16, 2026
**Model**: Isolation Forest (Unsupervised Anomaly Detection)

---

## Executive Summary

Successfully trained Isolation Forest model for metrics anomaly detection. The model was trained on 1,204 samples with 14 features.

## 1. Dataset Information

| Split | Samples | Anomalies Detected | Anomaly Rate |
|-------|---------|-------------------|-------------|
| Train | 1,204 | 37 | 3.07% |
| Validation | 258 | 15 | 5.81% |
| Test | 258 | 10 | 3.88% |

## 2. Feature Engineering

**Features Used**: 14

**Normalization**: StandardScaler (z-score normalization)
- Mean = 0, Std = 1 for all features
- Fitted on training data only (no data leakage)

## 3. Model Configuration

### Best Hyperparameters (from grid search):

- **contamination**: 0.03
- **max_samples**: auto
- **n_estimators**: 50
- **random_state**: 42

## 4. Model Evaluation

### Anomaly Score Statistics

| Metric | Train | Validation | Test |
|--------|-------|------------|------|
| Mean Score | -0.4764 | -0.5351 | -0.5442 |
| Std Score | 0.0488 | 0.0376 | 0.0307 |
| Min Score | -0.6886 | -0.6707 | -0.6696 |
| Max Score | -0.4107 | -0.4809 | -0.4952 |

**Anomaly Threshold**: -0.6114

## 5. Feature Importance

Top 10 most important features for anomaly detection:

| Rank | Feature | Importance |
|------|---------|------------|
| 1 | go_memstats_alloc_bytes | 0.1223 |
| 2 | go_goroutines | 0.0927 |
| 3 | node_load15 | 0.0910 |
| 4 | node_load1 | 0.0814 |
| 5 | node_load5 | 0.0792 |
| 6 | node_memory_MemAvailable_bytes | 0.0758 |
| 7 | node_memory_MemFree_bytes | 0.0702 |
| 8 | node_memory_MemTotal_bytes | 0.0694 |
| 9 | node_cpu_seconds_total&cpu=0&mode=idle | 0.0613 |
| 10 | memory_utilization | 0.0595 |

## 6. Visualizations

1. [01_anomaly_score_distribution.png](visualizations/01_anomaly_score_distribution.png)
2. [02_feature_importance.png](visualizations/02_feature_importance.png)
3. [03_anomaly_rates.png](visualizations/03_anomaly_rates.png)
4. [04_score_boxplot.png](visualizations/04_score_boxplot.png)
5. [05_anomaly_scatter.png](visualizations/05_anomaly_scatter.png)

## 7. Model Artifacts

The following files have been saved:

- `isolation_forest_model.pkl` - Trained Isolation Forest model
- `scaler.pkl` - Fitted StandardScaler for feature normalization
- `feature_importance.csv` - Feature importance rankings
- `training_stats.json` - Complete training statistics

## 8. Usage Instructions

### Loading the Model

```python
import pickle
import pandas as pd

# Load model and scaler
with open('models/isolation_forest/isolation_forest_model.pkl', 'rb') as f:
    model = pickle.load(f)

with open('models/isolation_forest/scaler.pkl', 'rb') as f:
    scaler = pickle.load(f)

# Load new data
new_data = pd.read_csv('new_metrics.csv')

# Prepare features (same columns as training)
features = ['node_cpu_seconds_total&cpu=0&mode=user', 'node_cpu_seconds_total&cpu=0&mode=system', 'node_cpu_seconds_total&cpu=0&mode=idle', ...]
X_new = new_data[features].values

# Normalize
X_new_scaled = scaler.transform(X_new)

# Predict
predictions = model.predict(X_new_scaled)  # -1 = anomaly, 1 = normal
scores = model.score_samples(X_new_scaled)  # Lower = more anomalous

# Convert to binary labels
anomalies = (predictions == -1).astype(int)  # 1 = anomaly, 0 = normal
```

## 9. Next Steps

- [ ] Integrate model with Grafana dashboard
- [ ] Create FastAPI endpoint for real-time inference
- [ ] Set up alerting for detected anomalies
- [ ] Train LSTM Autoencoder for log anomaly detection
- [ ] Compare performance with other anomaly detection algorithms

---

**Report Generated**: Using Python with scikit-learn
**Training Date**: June 16, 2026 15:41:06
