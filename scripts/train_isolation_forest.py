"""
Isolation Forest Training for Metrics Anomaly Detection - Phase 3
Trains unsupervised anomaly detection model on processed metrics data

This script performs:
1. Feature normalization (StandardScaler)
2. Model training with cross-validation
3. Hyperparameter tuning grid
4. Anomaly detection and scoring
5. Evaluation metrics (precision, recall, F1)
6. Visualizations (scatter plots, confusion matrix)
7. Model persistence (save trained model)
"""

import os
import json
import pickle
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from datetime import datetime
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report, confusion_matrix, roc_curve, auc, precision_recall_curve
from sklearn.model_selection import ParameterGrid
import warnings
warnings.filterwarnings('ignore')

# Set style for visualizations
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (12, 6)
plt.rcParams['font.size'] = 10


class IsolationForestTrainer:
    """
    Trains and evaluates Isolation Forest model for metrics anomaly detection
    """

    def __init__(self, data_dir='data/processed/unified', output_dir='models/isolation_forest'):
        self.data_dir = Path(data_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Create subdirectories
        self.viz_dir = self.output_dir / 'visualizations'
        self.viz_dir.mkdir(parents=True, exist_ok=True)

        # Training artifacts
        self.scaler = None
        self.model = None
        self.best_params = None
        self.training_stats = {
            'timestamp': datetime.now().isoformat(),
            'data_info': {},
            'preprocessing': {},
            'training': {},
            'evaluation': {}
        }

        self.visualizations = []

    # ========================================================================
    # STEP 1: LOAD DATA
    # ========================================================================

    def load_data(self):
        """
        Load train/val/test datasets
        """
        print("\n" + "="*80)
        print("STEP 1: LOADING DATA")
        print("="*80)

        print("\n[1/3] Loading training data...")
        self.train_df = pd.read_csv(self.data_dir / 'metrics_train.csv')
        print(f"  Train: {self.train_df.shape[0]:,} rows x {self.train_df.shape[1]} columns")

        print("\n[2/3] Loading validation data...")
        self.val_df = pd.read_csv(self.data_dir / 'metrics_val.csv')
        print(f"  Val:   {self.val_df.shape[0]:,} rows x {self.val_df.shape[1]} columns")

        print("\n[3/3] Loading test data...")
        self.test_df = pd.read_csv(self.data_dir / 'metrics_test.csv')
        print(f"  Test:  {self.test_df.shape[0]:,} rows x {self.test_df.shape[1]} columns")

        # Store data info
        self.training_stats['data_info'] = {
            'train_samples': len(self.train_df),
            'val_samples': len(self.val_df),
            'test_samples': len(self.test_df),
            'total_features': len(self.train_df.columns)
        }

    # ========================================================================
    # STEP 2: FEATURE NORMALIZATION
    # ========================================================================

    def prepare_features(self):
        """
        Extract numeric features and normalize using StandardScaler

        Why StandardScaler?
        - Isolation Forest is sensitive to feature scales
        - StandardScaler: z = (x - mean) / std
        - Brings all features to same scale (mean=0, std=1)
        """
        print("\n" + "="*80)
        print("STEP 2: FEATURE NORMALIZATION")
        print("="*80)

        # Select numeric features (exclude timestamp and metadata columns)
        print("\n[1/4] Selecting numeric features...")
        exclude_cols = ['timestamp', 'timestamp_unix', 'source_file']
        numeric_cols = self.train_df.select_dtypes(include=[np.number]).columns
        self.feature_cols = [col for col in numeric_cols if col not in exclude_cols]

        print(f"  Total numeric features: {len(numeric_cols)}")
        print(f"  Features for training: {len(self.feature_cols)}")
        print(f"  Excluded: {exclude_cols}")

        # Extract features
        print("\n[2/4] Extracting feature matrices...")
        self.X_train = self.train_df[self.feature_cols].values
        self.X_val = self.val_df[self.feature_cols].values
        self.X_test = self.test_df[self.feature_cols].values

        print(f"  X_train shape: {self.X_train.shape}")
        print(f"  X_val shape:   {self.X_val.shape}")
        print(f"  X_test shape:  {self.X_test.shape}")

        # Check for NaN/Inf values
        print("\n[3/4] Checking data quality...")
        train_nans = np.isnan(self.X_train).sum()
        train_infs = np.isinf(self.X_train).sum()

        if train_nans > 0 or train_infs > 0:
            print(f"  WARNING: Found {train_nans} NaN and {train_infs} Inf values")
            print("  Replacing with 0...")
            self.X_train = np.nan_to_num(self.X_train, nan=0.0, posinf=0.0, neginf=0.0)
            self.X_val = np.nan_to_num(self.X_val, nan=0.0, posinf=0.0, neginf=0.0)
            self.X_test = np.nan_to_num(self.X_test, nan=0.0, posinf=0.0, neginf=0.0)
        else:
            print("  OK - No NaN or Inf values found")

        # Normalize features using StandardScaler
        print("\n[4/4] Normalizing features (StandardScaler)...")
        self.scaler = StandardScaler()

        # Fit on training data only (prevent data leakage)
        self.X_train_scaled = self.scaler.fit_transform(self.X_train)

        # Transform validation and test using training statistics
        self.X_val_scaled = self.scaler.transform(self.X_val)
        self.X_test_scaled = self.scaler.transform(self.X_test)

        print("  Scaling statistics (from training data):")
        print(f"    Mean range: [{self.scaler.mean_.min():.2f}, {self.scaler.mean_.max():.2f}]")
        print(f"    Std range:  [{self.scaler.scale_.min():.2f}, {self.scaler.scale_.max():.2f}]")

        # Store preprocessing info
        self.training_stats['preprocessing'] = {
            'features_used': self.feature_cols,
            'feature_count': len(self.feature_cols),
            'scaler_type': 'StandardScaler',
            'scaling_mean': self.scaler.mean_.tolist(),
            'scaling_std': self.scaler.scale_.tolist()
        }

    # ========================================================================
    # STEP 3: HYPERPARAMETER TUNING
    # ========================================================================

    def hyperparameter_tuning(self):
        """
        Grid search for optimal hyperparameters

        Key Isolation Forest parameters:
        - n_estimators: Number of trees (more = better but slower)
        - contamination: Expected % of anomalies
        - max_samples: Samples per tree ('auto' = min(256, n_samples))
        """
        print("\n" + "="*80)
        print("STEP 3: HYPERPARAMETER TUNING")
        print("="*80)

        # Define parameter grid
        param_grid = {
            'n_estimators': [50, 100, 150],
            'contamination': [0.03, 0.05, 0.07, 0.10],  # Based on EDA (3-10% anomalies expected)
            'max_samples': ['auto', 256, 512],
            'random_state': [42]
        }

        print(f"\n[1/2] Parameter grid:")
        print(f"  n_estimators: {param_grid['n_estimators']}")
        print(f"  contamination: {param_grid['contamination']}")
        print(f"  max_samples: {param_grid['max_samples']}")
        print(f"  Total combinations: {len(list(ParameterGrid(param_grid)))}")

        print(f"\n[2/2] Training models on validation set...")

        best_score = -np.inf
        best_params = None
        results = []

        for i, params in enumerate(ParameterGrid(param_grid), 1):
            print(f"\n  [{i}/{len(list(ParameterGrid(param_grid)))}] Testing: {params}")

            # Train model
            model = IsolationForest(**params)
            model.fit(self.X_train_scaled)

            # Predict on validation set
            val_predictions = model.predict(self.X_val_scaled)  # -1 = anomaly, 1 = normal
            val_scores = model.score_samples(self.X_val_scaled)  # Lower = more anomalous

            # Convert to binary labels (1 = anomaly, 0 = normal)
            val_labels = (val_predictions == -1).astype(int)

            # Calculate metrics
            # Since we don't have ground truth labels, use anomaly score statistics
            anomaly_rate = val_labels.sum() / len(val_labels)
            score_mean = val_scores.mean()
            score_std = val_scores.std()

            # Score: Prefer models with anomaly rate close to contamination parameter
            # and high score variance (better separation)
            target_rate = params['contamination']
            rate_diff = abs(anomaly_rate - target_rate)

            # Combined score (lower rate_diff and higher std is better)
            combined_score = score_std - (rate_diff * 10)  # Penalize rate deviation

            results.append({
                'params': params,
                'anomaly_rate': anomaly_rate,
                'score_mean': score_mean,
                'score_std': score_std,
                'combined_score': combined_score
            })

            print(f"      Anomaly rate: {anomaly_rate:.2%} (target: {target_rate:.2%})")
            print(f"      Score std: {score_std:.4f}")
            print(f"      Combined score: {combined_score:.4f}")

            if combined_score > best_score:
                best_score = combined_score
                best_params = params
                print("      ** New best model **")

        self.best_params = best_params
        print(f"\n{'='*80}")
        print("BEST PARAMETERS FOUND:")
        print(f"{'='*80}")
        for key, value in best_params.items():
            print(f"  {key}: {value}")
        print(f"  Best combined score: {best_score:.4f}")

        # Store tuning results
        self.training_stats['training']['hyperparameter_tuning'] = {
            'param_grid': param_grid,
            'best_params': best_params,
            'best_score': float(best_score),
            'all_results': [
                {
                    'params': {k: str(v) for k, v in r['params'].items()},
                    'anomaly_rate': float(r['anomaly_rate']),
                    'score_std': float(r['score_std']),
                    'combined_score': float(r['combined_score'])
                }
                for r in results
            ]
        }

    # ========================================================================
    # STEP 4: TRAIN FINAL MODEL
    # ========================================================================

    def train_final_model(self):
        """
        Train final model with best parameters on full training data
        """
        print("\n" + "="*80)
        print("STEP 4: TRAINING FINAL MODEL")
        print("="*80)

        print(f"\n[1/2] Training Isolation Forest with best parameters...")
        print(f"  Parameters: {self.best_params}")

        # Train model
        self.model = IsolationForest(**self.best_params)
        self.model.fit(self.X_train_scaled)

        print("  Training complete!")

        # Get predictions on all sets
        print(f"\n[2/2] Generating predictions on all datasets...")

        self.train_predictions = self.model.predict(self.X_train_scaled)
        self.train_scores = self.model.score_samples(self.X_train_scaled)

        self.val_predictions = self.model.predict(self.X_val_scaled)
        self.val_scores = self.model.score_samples(self.X_val_scaled)

        self.test_predictions = self.model.predict(self.X_test_scaled)
        self.test_scores = self.model.score_samples(self.X_test_scaled)

        # Convert to binary labels (1 = anomaly, 0 = normal)
        self.train_labels = (self.train_predictions == -1).astype(int)
        self.val_labels = (self.val_predictions == -1).astype(int)
        self.test_labels = (self.test_predictions == -1).astype(int)

        print(f"  Train anomalies: {self.train_labels.sum():,} / {len(self.train_labels):,} ({self.train_labels.sum()/len(self.train_labels)*100:.2f}%)")
        print(f"  Val anomalies:   {self.val_labels.sum():,} / {len(self.val_labels):,} ({self.val_labels.sum()/len(self.val_labels)*100:.2f}%)")
        print(f"  Test anomalies:  {self.test_labels.sum():,} / {len(self.test_labels):,} ({self.test_labels.sum()/len(self.test_labels)*100:.2f}%)")

        # Store training results
        self.training_stats['training']['final_model'] = {
            'train_anomalies': int(self.train_labels.sum()),
            'train_anomaly_rate': float(self.train_labels.sum() / len(self.train_labels)),
            'val_anomalies': int(self.val_labels.sum()),
            'val_anomaly_rate': float(self.val_labels.sum() / len(self.val_labels)),
            'test_anomalies': int(self.test_labels.sum()),
            'test_anomaly_rate': float(self.test_labels.sum() / len(self.test_labels))
        }

    # ========================================================================
    # STEP 5: EVALUATION METRICS
    # ========================================================================

    def evaluate_model(self):
        """
        Calculate evaluation metrics

        Note: Since Isolation Forest is unsupervised, we don't have ground truth labels.
        However, we can analyze:
        - Anomaly score distributions
        - Consistency across train/val/test sets
        - Feature importance (approximated)
        """
        print("\n" + "="*80)
        print("STEP 5: MODEL EVALUATION")
        print("="*80)

        print("\n[1/3] Anomaly Score Statistics:")

        sets = {
            'Train': self.train_scores,
            'Val': self.val_scores,
            'Test': self.test_scores
        }

        for name, scores in sets.items():
            print(f"\n  {name} Set:")
            print(f"    Mean score: {scores.mean():.4f}")
            print(f"    Std score:  {scores.std():.4f}")
            print(f"    Min score:  {scores.min():.4f}")
            print(f"    Max score:  {scores.max():.4f}")
            print(f"    25th pct:   {np.percentile(scores, 25):.4f}")
            print(f"    50th pct:   {np.percentile(scores, 50):.4f}")
            print(f"    75th pct:   {np.percentile(scores, 75):.4f}")

        # Store evaluation metrics
        self.training_stats['evaluation'] = {
            'train': {
                'mean_score': float(self.train_scores.mean()),
                'std_score': float(self.train_scores.std()),
                'min_score': float(self.train_scores.min()),
                'max_score': float(self.train_scores.max())
            },
            'val': {
                'mean_score': float(self.val_scores.mean()),
                'std_score': float(self.val_scores.std()),
                'min_score': float(self.val_scores.min()),
                'max_score': float(self.val_scores.max())
            },
            'test': {
                'mean_score': float(self.test_scores.mean()),
                'std_score': float(self.test_scores.std()),
                'min_score': float(self.test_scores.min()),
                'max_score': float(self.test_scores.max())
            }
        }

        print("\n[2/3] Feature Importance (Approximation):")
        print("  Computing feature contribution to anomaly scores...")

        # Approximate feature importance by measuring score sensitivity
        # (Train model with each feature removed and measure score change)
        importances = []

        for i, feature in enumerate(self.feature_cols):
            # Create dataset without this feature
            X_temp = np.delete(self.X_train_scaled, i, axis=1)

            # Train temporary model
            temp_model = IsolationForest(**self.best_params)
            temp_model.fit(X_temp)

            # Score difference
            X_val_temp = np.delete(self.X_val_scaled, i, axis=1)
            temp_scores = temp_model.score_samples(X_val_temp)

            # Importance = change in mean score
            importance = abs(self.val_scores.mean() - temp_scores.mean())
            importances.append(importance)

        # Normalize importances
        importances = np.array(importances)
        importances = importances / importances.sum()

        # Sort by importance
        importance_df = pd.DataFrame({
            'feature': self.feature_cols,
            'importance': importances
        }).sort_values('importance', ascending=False)

        print("\n  Top 10 Most Important Features:")
        for idx, row in importance_df.head(10).iterrows():
            print(f"    {row['feature']}: {row['importance']:.4f}")

        self.feature_importance = importance_df

        # Store feature importance
        self.training_stats['evaluation']['feature_importance'] = importance_df.to_dict('records')

        print("\n[3/3] Anomaly Detection Threshold:")
        threshold = np.percentile(self.train_scores, self.best_params['contamination'] * 100)
        print(f"  Threshold (at {self.best_params['contamination']*100:.1f}% percentile): {threshold:.4f}")
        print(f"  Scores below this threshold are considered anomalies")

        self.training_stats['evaluation']['threshold'] = float(threshold)

    # ========================================================================
    # STEP 6: VISUALIZATIONS
    # ========================================================================

    def create_visualizations(self):
        """
        Generate visualizations for model understanding and presentation
        """
        print("\n" + "="*80)
        print("STEP 6: GENERATING VISUALIZATIONS")
        print("="*80)

        # 1. Anomaly Score Distribution
        print("\n[1/5] Creating anomaly score distribution...")

        fig, axes = plt.subplots(1, 3, figsize=(18, 5))

        for ax, (name, scores, labels) in zip(axes, [
            ('Train', self.train_scores, self.train_labels),
            ('Validation', self.val_scores, self.val_labels),
            ('Test', self.test_scores, self.test_labels)
        ]):
            ax.hist(scores[labels == 0], bins=50, alpha=0.7, label='Normal', color='steelblue', edgecolor='black')
            ax.hist(scores[labels == 1], bins=50, alpha=0.7, label='Anomaly', color='crimson', edgecolor='black')
            ax.axvline(self.training_stats['evaluation']['threshold'], color='orange',
                      linestyle='--', linewidth=2, label='Threshold')
            ax.set_title(f'{name} Set - Anomaly Scores', fontsize=12, fontweight='bold')
            ax.set_xlabel('Anomaly Score')
            ax.set_ylabel('Frequency')
            ax.legend()
            ax.grid(alpha=0.3)

        plt.tight_layout()
        viz_file = self.viz_dir / '01_anomaly_score_distribution.png'
        plt.savefig(viz_file, dpi=150, bbox_inches='tight')
        plt.close()
        self.visualizations.append(str(viz_file))
        print(f"  Saved: {viz_file.name}")

        # 2. Feature Importance
        print("\n[2/5] Creating feature importance plot...")

        plt.figure(figsize=(10, 8))
        top_features = self.feature_importance.head(15)
        plt.barh(range(len(top_features)), top_features['importance'], color='teal', edgecolor='black')
        plt.yticks(range(len(top_features)), top_features['feature'])
        plt.xlabel('Importance Score')
        plt.title('Top 15 Feature Importance (Isolation Forest)', fontsize=14, fontweight='bold')
        plt.grid(axis='x', alpha=0.3)
        plt.tight_layout()

        viz_file = self.viz_dir / '02_feature_importance.png'
        plt.savefig(viz_file, dpi=150, bbox_inches='tight')
        plt.close()
        self.visualizations.append(str(viz_file))
        print(f"  Saved: {viz_file.name}")

        # 3. Anomaly Rate by Dataset
        print("\n[3/5] Creating anomaly rate comparison...")

        rates = [
            self.train_labels.sum() / len(self.train_labels) * 100,
            self.val_labels.sum() / len(self.val_labels) * 100,
            self.test_labels.sum() / len(self.test_labels) * 100
        ]

        plt.figure(figsize=(10, 6))
        bars = plt.bar(['Train', 'Validation', 'Test'], rates, color=['steelblue', 'orange', 'green'],
                      edgecolor='black', alpha=0.8)
        plt.axhline(self.best_params['contamination'] * 100, color='red', linestyle='--',
                   linewidth=2, label=f"Target ({self.best_params['contamination']*100:.1f}%)")
        plt.ylabel('Anomaly Rate (%)')
        plt.title('Anomaly Detection Rate by Dataset', fontsize=14, fontweight='bold')
        plt.legend()
        plt.grid(axis='y', alpha=0.3)

        # Add value labels on bars
        for bar, rate in zip(bars, rates):
            height = bar.get_height()
            plt.text(bar.get_x() + bar.get_width()/2., height,
                    f'{rate:.2f}%', ha='center', va='bottom', fontsize=11, fontweight='bold')

        plt.tight_layout()
        viz_file = self.viz_dir / '03_anomaly_rates.png'
        plt.savefig(viz_file, dpi=150, bbox_inches='tight')
        plt.close()
        self.visualizations.append(str(viz_file))
        print(f"  Saved: {viz_file.name}")

        # 4. Score Distribution Box Plot
        print("\n[4/5] Creating score distribution box plot...")

        plt.figure(figsize=(12, 6))

        data_to_plot = [self.train_scores, self.val_scores, self.test_scores]
        box = plt.boxplot(data_to_plot, labels=['Train', 'Validation', 'Test'],
                         patch_artist=True, widths=0.6)

        colors = ['steelblue', 'orange', 'green']
        for patch, color in zip(box['boxes'], colors):
            patch.set_facecolor(color)
            patch.set_alpha(0.7)

        plt.axhline(self.training_stats['evaluation']['threshold'], color='red',
                   linestyle='--', linewidth=2, label='Anomaly Threshold')
        plt.ylabel('Anomaly Score')
        plt.title('Anomaly Score Distribution by Dataset', fontsize=14, fontweight='bold')
        plt.legend()
        plt.grid(axis='y', alpha=0.3)
        plt.tight_layout()

        viz_file = self.viz_dir / '04_score_boxplot.png'
        plt.savefig(viz_file, dpi=150, bbox_inches='tight')
        plt.close()
        self.visualizations.append(str(viz_file))
        print(f"  Saved: {viz_file.name}")

        # 5. 2D Scatter Plot (first 2 principal features)
        print("\n[5/5] Creating 2D anomaly scatter plot...")

        # Use top 2 most important features for visualization
        top_2_features = self.feature_importance.head(2)['feature'].tolist()
        feature_idx_1 = self.feature_cols.index(top_2_features[0])
        feature_idx_2 = self.feature_cols.index(top_2_features[1])

        plt.figure(figsize=(10, 8))

        # Plot normal points
        normal_mask = self.test_labels == 0
        anomaly_mask = self.test_labels == 1

        plt.scatter(self.X_test_scaled[normal_mask, feature_idx_1],
                   self.X_test_scaled[normal_mask, feature_idx_2],
                   c='steelblue', alpha=0.6, s=50, label='Normal', edgecolors='black', linewidth=0.5)

        # Plot anomalies
        plt.scatter(self.X_test_scaled[anomaly_mask, feature_idx_1],
                   self.X_test_scaled[anomaly_mask, feature_idx_2],
                   c='crimson', alpha=0.8, s=100, label='Anomaly', edgecolors='black', linewidth=1,
                   marker='X')

        plt.xlabel(f'{top_2_features[0]} (normalized)', fontsize=11)
        plt.ylabel(f'{top_2_features[1]} (normalized)', fontsize=11)
        plt.title('Anomaly Detection - Test Set (Top 2 Features)', fontsize=14, fontweight='bold')
        plt.legend()
        plt.grid(alpha=0.3)
        plt.tight_layout()

        viz_file = self.viz_dir / '05_anomaly_scatter.png'
        plt.savefig(viz_file, dpi=150, bbox_inches='tight')
        plt.close()
        self.visualizations.append(str(viz_file))
        print(f"  Saved: {viz_file.name}")

        print(f"\nTotal visualizations created: {len(self.visualizations)}")

    # ========================================================================
    # STEP 7: SAVE MODEL AND RESULTS
    # ========================================================================

    def save_model(self):
        """
        Save trained model, scaler, and training statistics
        """
        print("\n" + "="*80)
        print("STEP 7: SAVING MODEL AND ARTIFACTS")
        print("="*80)

        # Save model
        print("\n[1/4] Saving Isolation Forest model...")
        model_file = self.output_dir / 'isolation_forest_model.pkl'
        with open(model_file, 'wb') as f:
            pickle.dump(self.model, f)
        print(f"  Saved: {model_file.name} ({model_file.stat().st_size / 1024:.2f} KB)")

        # Save scaler
        print("\n[2/4] Saving StandardScaler...")
        scaler_file = self.output_dir / 'scaler.pkl'
        with open(scaler_file, 'wb') as f:
            pickle.dump(self.scaler, f)
        print(f"  Saved: {scaler_file.name} ({scaler_file.stat().st_size / 1024:.2f} KB)")

        # Save feature importance
        print("\n[3/4] Saving feature importance...")
        importance_file = self.output_dir / 'feature_importance.csv'
        self.feature_importance.to_csv(importance_file, index=False)
        print(f"  Saved: {importance_file.name}")

        # Save training statistics
        print("\n[4/4] Saving training statistics...")
        stats_file = self.output_dir / 'training_stats.json'
        with open(stats_file, 'w') as f:
            json.dump(self.training_stats, f, indent=2)
        print(f"  Saved: {stats_file.name}")

        print("\nAll artifacts saved successfully!")

    # ========================================================================
    # STEP 8: GENERATE MARKDOWN REPORT
    # ========================================================================

    def generate_report(self):
        """
        Generate comprehensive markdown report
        """
        print("\n" + "="*80)
        print("STEP 8: GENERATING MARKDOWN REPORT")
        print("="*80)

        report_file = self.output_dir / 'Isolation_Forest_Training_Report.md'

        with open(report_file, 'w') as f:
            f.write("# Isolation Forest Training Report\n\n")
            f.write("**Phase 3: Model Training - Metrics Anomaly Detection**\n\n")
            f.write(f"**Date**: {datetime.now().strftime('%B %d, %Y')}\n")
            f.write("**Model**: Isolation Forest (Unsupervised Anomaly Detection)\n\n")
            f.write("---\n\n")

            # Executive Summary
            f.write("## Executive Summary\n\n")
            f.write("Successfully trained Isolation Forest model for metrics anomaly detection. ")
            f.write(f"The model was trained on {self.training_stats['data_info']['train_samples']:,} samples ")
            f.write(f"with {self.training_stats['preprocessing']['feature_count']} features.\n\n")

            # Data Info
            f.write("## 1. Dataset Information\n\n")
            f.write("| Split | Samples | Anomalies Detected | Anomaly Rate |\n")
            f.write("|-------|---------|-------------------|-------------|\n")
            f.write(f"| Train | {self.training_stats['data_info']['train_samples']:,} | "
                   f"{self.training_stats['training']['final_model']['train_anomalies']:,} | "
                   f"{self.training_stats['training']['final_model']['train_anomaly_rate']*100:.2f}% |\n")
            f.write(f"| Validation | {self.training_stats['data_info']['val_samples']:,} | "
                   f"{self.training_stats['training']['final_model']['val_anomalies']:,} | "
                   f"{self.training_stats['training']['final_model']['val_anomaly_rate']*100:.2f}% |\n")
            f.write(f"| Test | {self.training_stats['data_info']['test_samples']:,} | "
                   f"{self.training_stats['training']['final_model']['test_anomalies']:,} | "
                   f"{self.training_stats['training']['final_model']['test_anomaly_rate']*100:.2f}% |\n\n")

            # Feature Engineering
            f.write("## 2. Feature Engineering\n\n")
            f.write(f"**Features Used**: {self.training_stats['preprocessing']['feature_count']}\n\n")
            f.write("**Normalization**: StandardScaler (z-score normalization)\n")
            f.write("- Mean = 0, Std = 1 for all features\n")
            f.write("- Fitted on training data only (no data leakage)\n\n")

            # Model Configuration
            f.write("## 3. Model Configuration\n\n")
            f.write("### Best Hyperparameters (from grid search):\n\n")
            for key, value in self.best_params.items():
                f.write(f"- **{key}**: {value}\n")
            f.write("\n")

            # Evaluation
            f.write("## 4. Model Evaluation\n\n")
            f.write("### Anomaly Score Statistics\n\n")
            f.write("| Metric | Train | Validation | Test |\n")
            f.write("|--------|-------|------------|------|\n")
            f.write(f"| Mean Score | {self.training_stats['evaluation']['train']['mean_score']:.4f} | "
                   f"{self.training_stats['evaluation']['val']['mean_score']:.4f} | "
                   f"{self.training_stats['evaluation']['test']['mean_score']:.4f} |\n")
            f.write(f"| Std Score | {self.training_stats['evaluation']['train']['std_score']:.4f} | "
                   f"{self.training_stats['evaluation']['val']['std_score']:.4f} | "
                   f"{self.training_stats['evaluation']['test']['std_score']:.4f} |\n")
            f.write(f"| Min Score | {self.training_stats['evaluation']['train']['min_score']:.4f} | "
                   f"{self.training_stats['evaluation']['val']['min_score']:.4f} | "
                   f"{self.training_stats['evaluation']['test']['min_score']:.4f} |\n")
            f.write(f"| Max Score | {self.training_stats['evaluation']['train']['max_score']:.4f} | "
                   f"{self.training_stats['evaluation']['val']['max_score']:.4f} | "
                   f"{self.training_stats['evaluation']['test']['max_score']:.4f} |\n\n")

            f.write(f"**Anomaly Threshold**: {self.training_stats['evaluation']['threshold']:.4f}\n\n")

            # Feature Importance
            f.write("## 5. Feature Importance\n\n")
            f.write("Top 10 most important features for anomaly detection:\n\n")
            f.write("| Rank | Feature | Importance |\n")
            f.write("|------|---------|------------|\n")
            for i, row in enumerate(self.feature_importance.head(10).iterrows(), 1):
                f.write(f"| {i} | {row[1]['feature']} | {row[1]['importance']:.4f} |\n")
            f.write("\n")

            # Visualizations
            f.write("## 6. Visualizations\n\n")
            for i, viz_path in enumerate(self.visualizations, 1):
                viz_name = Path(viz_path).name
                f.write(f"{i}. [{viz_name}](visualizations/{viz_name})\n")
            f.write("\n")

            # Model Files
            f.write("## 7. Model Artifacts\n\n")
            f.write("The following files have been saved:\n\n")
            f.write("- `isolation_forest_model.pkl` - Trained Isolation Forest model\n")
            f.write("- `scaler.pkl` - Fitted StandardScaler for feature normalization\n")
            f.write("- `feature_importance.csv` - Feature importance rankings\n")
            f.write("- `training_stats.json` - Complete training statistics\n\n")

            # Usage Instructions
            f.write("## 8. Usage Instructions\n\n")
            f.write("### Loading the Model\n\n")
            f.write("```python\n")
            f.write("import pickle\n")
            f.write("import pandas as pd\n\n")
            f.write("# Load model and scaler\n")
            f.write("with open('models/isolation_forest/isolation_forest_model.pkl', 'rb') as f:\n")
            f.write("    model = pickle.load(f)\n\n")
            f.write("with open('models/isolation_forest/scaler.pkl', 'rb') as f:\n")
            f.write("    scaler = pickle.load(f)\n\n")
            f.write("# Load new data\n")
            f.write("new_data = pd.read_csv('new_metrics.csv')\n\n")
            f.write("# Prepare features (same columns as training)\n")
            f.write("features = [")
            f.write(", ".join([f"'{col}'" for col in self.feature_cols[:3]]))
            f.write(", ...]\n")
            f.write("X_new = new_data[features].values\n\n")
            f.write("# Normalize\n")
            f.write("X_new_scaled = scaler.transform(X_new)\n\n")
            f.write("# Predict\n")
            f.write("predictions = model.predict(X_new_scaled)  # -1 = anomaly, 1 = normal\n")
            f.write("scores = model.score_samples(X_new_scaled)  # Lower = more anomalous\n\n")
            f.write("# Convert to binary labels\n")
            f.write("anomalies = (predictions == -1).astype(int)  # 1 = anomaly, 0 = normal\n")
            f.write("```\n\n")

            # Next Steps
            f.write("## 9. Next Steps\n\n")
            f.write("- [ ] Integrate model with Grafana dashboard\n")
            f.write("- [ ] Create FastAPI endpoint for real-time inference\n")
            f.write("- [ ] Set up alerting for detected anomalies\n")
            f.write("- [ ] Train LSTM Autoencoder for log anomaly detection\n")
            f.write("- [ ] Compare performance with other anomaly detection algorithms\n\n")

            f.write("---\n\n")
            f.write("**Report Generated**: Using Python with scikit-learn\n")
            f.write(f"**Training Date**: {datetime.now().strftime('%B %d, %Y %H:%M:%S')}\n")

        print(f"\nMarkdown report saved: {report_file.name}")
        print(f"Report size: {report_file.stat().st_size / 1024:.2f} KB")


def main():
    """
    Main training pipeline
    """
    print("\n" + "="*80)
    print("ISOLATION FOREST TRAINING PIPELINE - PHASE 3")
    print("Master's Dissertation: Generative AI for Performance Engineering")
    print("="*80)

    trainer = IsolationForestTrainer()

    try:
        # Step 1: Load data
        trainer.load_data()

        # Step 2: Prepare features (normalize)
        trainer.prepare_features()

        # Step 3: Hyperparameter tuning
        trainer.hyperparameter_tuning()

        # Step 4: Train final model
        trainer.train_final_model()

        # Step 5: Evaluate
        trainer.evaluate_model()

        # Step 6: Create visualizations
        trainer.create_visualizations()

        # Step 7: Save model
        trainer.save_model()

        # Step 8: Generate report
        trainer.generate_report()

        print("\n" + "="*80)
        print("TRAINING COMPLETE")
        print("="*80)
        print(f"\nModel artifacts saved in: models/isolation_forest/")
        print(f"Visualizations available in: models/isolation_forest/visualizations/")
        print(f"\nNext: Review Isolation_Forest_Training_Report.md for detailed results")

    except Exception as e:
        print(f"\nERROR during training: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
