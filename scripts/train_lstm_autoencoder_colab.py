"""
LSTM Autoencoder Training for Log Anomaly Detection - Phase 3
Optimized for Google Colab with GPU

This file is designed to be uploaded to Google Colab.
See docs/LSTM_Colab_Training_Guide.md for step-by-step instructions.

Training Duration Estimates:
- T4 GPU (free tier): 2-4 hours
- V100 GPU (Colab Pro): 1-2 hours
- A100 GPU (Colab Pro+): 30-60 minutes
"""

import os
import json
import pickle
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# TensorFlow imports
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras.models import Model
from tensorflow.keras.layers import LSTM, Dense, RepeatVector, TimeDistributed, Input, Dropout
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint, ReduceLROnPlateau

# Scikit-learn imports
from sklearn.metrics import (
    classification_report, confusion_matrix,
    precision_recall_curve, roc_curve, auc,
    precision_score, recall_score, f1_score, accuracy_score
)

# Set random seeds
np.random.seed(42)
tf.random.set_seed(42)

# Configure GPU memory growth (prevents OOM errors)
gpus = tf.config.list_physical_devices('GPU')
if gpus:
    try:
        # Enable memory growth for all GPUs
        for gpu in gpus:
            tf.config.experimental.set_memory_growth(gpu, True)
        print(f"✅ GPU memory growth enabled for {len(gpus)} GPU(s)")
    except RuntimeError as e:
        print(f"⚠️  GPU configuration warning: {e}")
else:
    print("⚠️  No GPU detected - training will be VERY slow on CPU")
    print("   Please enable GPU: Runtime → Change runtime type → T4 GPU")

# Set TensorFlow to use less memory
os.environ['TF_FORCE_GPU_ALLOW_GROWTH'] = 'true'
os.environ['TF_GPU_ALLOCATOR'] = 'cuda_malloc_async'

print("="*80)
print("LSTM AUTOENCODER TRAINING - PHASE 3")
print("Log Anomaly Detection on Google Colab")
print("="*80)
print(f"TensorFlow version: {tf.__version__}")
print(f"GPU available: {len(gpus)} device(s)")
if gpus:
    for i, gpu in enumerate(gpus):
        print(f"  GPU {i}: {gpu.name}")
print("="*80)


class LSTMAutoencoderTrainer:
    """LSTM Autoencoder for log anomaly detection"""

    def __init__(self, data_dir='data/processed/unified', output_dir='models/lstm_autoencoder'):
        self.data_dir = Path(data_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.viz_dir = self.output_dir / 'visualizations'
        self.viz_dir.mkdir(parents=True, exist_ok=True)

        # Configuration
        self.max_words = 5000
        self.max_len = 100

        # Artifacts
        self.tokenizer = None
        self.model = None
        self.history = None
        self.threshold = None

        self.training_stats = {
            'timestamp': datetime.now().isoformat(),
            'config': {},
            'data_info': {},
            'training': {},
            'evaluation': {}
        }

        self.visualizations = []

    def load_data(self):
        """Load log datasets"""
        print("\n" + "="*80)
        print("STEP 1: LOADING LOG DATA")
        print("="*80)

        self.train_df = pd.read_csv(self.data_dir / 'logs_train.csv')
        self.val_df = pd.read_csv(self.data_dir / 'logs_val.csv')
        self.test_df = pd.read_csv(self.data_dir / 'logs_test.csv')

        print(f"Train: {len(self.train_df):,} logs")
        print(f"Val:   {len(self.val_df):,} logs")
        print(f"Test:  {len(self.test_df):,} logs")

        self.X_train_text = self.train_df['log_line'].fillna('').astype(str).values
        self.X_val_text = self.val_df['log_line'].fillna('').astype(str).values
        self.X_test_text = self.test_df['log_line'].fillna('').astype(str).values

        self.y_train = self.train_df['has_error'].values
        self.y_val = self.val_df['has_error'].values
        self.y_test = self.test_df['has_error'].values

        self.training_stats['data_info'] = {
            'train_samples': len(self.train_df),
            'val_samples': len(self.val_df),
            'test_samples': len(self.test_df),
            'train_anomaly_rate': float(self.y_train.sum() / len(self.y_train)),
            'val_anomaly_rate': float(self.y_val.sum() / len(self.y_val)),
            'test_anomaly_rate': float(self.y_test.sum() / len(self.y_test))
        }

    def preprocess_logs(self):
        """Tokenize and pad log sequences"""
        print("\n" + "="*80)
        print("STEP 2: TOKENIZATION")
        print("="*80)

        self.tokenizer = Tokenizer(num_words=self.max_words, char_level=False, oov_token='<OOV>')
        self.tokenizer.fit_on_texts(self.X_train_text)

        vocab_size = len(self.tokenizer.word_index) + 1
        print(f"Vocabulary: {vocab_size:,} tokens")

        X_train_seq = self.tokenizer.texts_to_sequences(self.X_train_text)
        X_val_seq = self.tokenizer.texts_to_sequences(self.X_val_text)
        X_test_seq = self.tokenizer.texts_to_sequences(self.X_test_text)

        self.X_train_padded = pad_sequences(X_train_seq, maxlen=self.max_len, padding='post')
        self.X_val_padded = pad_sequences(X_val_seq, maxlen=self.max_len, padding='post')
        self.X_test_padded = pad_sequences(X_test_seq, maxlen=self.max_len, padding='post')

        print(f"Train shape: {self.X_train_padded.shape}")
        print(f"Val shape:   {self.X_val_padded.shape}")
        print(f"Test shape:  {self.X_test_padded.shape}")

        self.training_stats['config'] = {
            'max_words': self.max_words,
            'max_len': self.max_len,
            'vocab_size': vocab_size
        }

    def build_model(self, embedding_dim=128, lstm_units=128):
        """Build LSTM Autoencoder"""
        print("\n" + "="*80)
        print("STEP 3: BUILDING MODEL")
        print("="*80)

        inputs = Input(shape=(self.max_len,))

        embedding = keras.layers.Embedding(
            input_dim=self.max_words,
            output_dim=embedding_dim,
            input_length=self.max_len,
            mask_zero=True
        )(inputs)

        encoded = LSTM(lstm_units, activation='tanh', return_sequences=False)(embedding)
        encoded = Dropout(0.2)(encoded)

        decoded = RepeatVector(self.max_len)(encoded)
        decoded = LSTM(lstm_units, activation='tanh', return_sequences=True)(decoded)
        decoded = Dropout(0.2)(decoded)

        outputs = TimeDistributed(Dense(self.max_words, activation='softmax'))(decoded)

        self.model = Model(inputs=inputs, outputs=outputs)

        self.model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=0.001),
            loss='sparse_categorical_crossentropy',
            metrics=['accuracy']
        )

        self.model.summary()

        self.training_stats['config'].update({
            'embedding_dim': embedding_dim,
            'lstm_units': lstm_units,
            'optimizer': 'Adam',
            'learning_rate': 0.001
        })

    def train_model(self, epochs=20, batch_size=32):
        """Train LSTM Autoencoder (reduced batch size for memory efficiency)"""
        print("\n" + "="*80)
        print("STEP 4: TRAINING MODEL")
        print("="*80)
        print(f"Epochs: {epochs}, Batch size: {batch_size}")
        print("Note: Using smaller batch size (32) to prevent OOM errors")

        # Prepare targets (cast to int32 to save memory)
        y_train_target = np.expand_dims(self.X_train_padded, -1).astype(np.int32)
        y_val_target = np.expand_dims(self.X_val_padded, -1).astype(np.int32)

        callbacks = [
            EarlyStopping(monitor='val_loss', patience=5, restore_best_weights=True, verbose=1),
            ModelCheckpoint(
                filepath=str(self.output_dir / 'best_model.weights.h5'),
                monitor='val_loss',
                save_best_only=True,
                save_weights_only=True,
                verbose=1
            ),
            ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=3, min_lr=1e-6, verbose=1)
        ]

        self.history = self.model.fit(
            self.X_train_padded, y_train_target,
            batch_size=batch_size,
            epochs=epochs,
            validation_data=(self.X_val_padded, y_val_target),
            callbacks=callbacks,
            verbose=1
        )

        self.training_stats['training'] = {
            'epochs_run': len(self.history.history['loss']),
            'final_train_loss': float(self.history.history['loss'][-1]),
            'final_val_loss': float(self.history.history['val_loss'][-1]),
            'best_val_loss': float(min(self.history.history['val_loss'])),
            'best_epoch': int(np.argmin(self.history.history['val_loss']) + 1)
        }

    def calculate_errors(self):
        """
        Calculate reconstruction errors in batches to prevent OOM

        Issue: Full prediction creates tensor [7000,100,5000] = ~14GB (too large for 15GB GPU)
        Solution: Process in smaller chunks and calculate errors incrementally
        """
        print("\n" + "="*80)
        print("STEP 5: CALCULATING RECONSTRUCTION ERRORS")
        print("="*80)
        print("Note: Processing in small batches to prevent OOM errors")

        # Function to calculate errors in chunks
        def calculate_errors_chunked(X_data, chunk_size=500):
            """Calculate reconstruction errors in chunks to save memory"""
            errors = []
            n_samples = len(X_data)
            n_chunks = (n_samples + chunk_size - 1) // chunk_size

            for i in range(n_chunks):
                start_idx = i * chunk_size
                end_idx = min((i + 1) * chunk_size, n_samples)

                # Process chunk
                X_chunk = X_data[start_idx:end_idx]
                y_chunk_target = np.expand_dims(X_chunk, -1).astype(np.int32)

                # Predict on chunk (batch_size=32 to match training)
                chunk_pred = self.model.predict(X_chunk, batch_size=32, verbose=0)

                # Calculate errors for this chunk
                chunk_errors = np.mean(np.abs(chunk_pred - y_chunk_target), axis=(1, 2))
                errors.extend(chunk_errors)

                # Clear memory
                del chunk_pred, y_chunk_target

                # Progress indicator
                if (i + 1) % 5 == 0 or (i + 1) == n_chunks:
                    print(f"  Processed {end_idx}/{n_samples} samples ({end_idx/n_samples*100:.1f}%)")

            return np.array(errors)

        # Calculate errors for each dataset
        print("\n[1/3] Calculating training set errors...")
        self.train_errors = calculate_errors_chunked(self.X_train_padded, chunk_size=500)

        print("\n[2/3] Calculating validation set errors...")
        self.val_errors = calculate_errors_chunked(self.X_val_padded, chunk_size=500)

        print("\n[3/3] Calculating test set errors...")
        self.test_errors = calculate_errors_chunked(self.X_test_padded, chunk_size=500)

        print(f"\n[Summary]")
        print(f"  Train error: {self.train_errors.mean():.4f} ± {self.train_errors.std():.4f}")
        print(f"  Val error:   {self.val_errors.mean():.4f} ± {self.val_errors.std():.4f}")
        print(f"  Test error:  {self.test_errors.mean():.4f} ± {self.test_errors.std():.4f}")

    def determine_threshold(self, percentile=95):
        """Determine anomaly threshold"""
        print("\n" + "="*80)
        print("STEP 6: DETERMINING THRESHOLD")
        print("="*80)

        normal_errors = self.train_errors[self.y_train == 0]
        self.threshold = np.percentile(normal_errors, percentile)

        print(f"Threshold: {self.threshold:.4f} ({percentile}th percentile)")

        self.training_stats['evaluation']['threshold'] = {
            'value': float(self.threshold),
            'percentile': percentile
        }

    def evaluate_model(self):
        """Evaluate model performance"""
        print("\n" + "="*80)
        print("STEP 7: EVALUATION")
        print("="*80)

        test_pred = (self.test_errors > self.threshold).astype(int)

        print(classification_report(self.y_test, test_pred, target_names=['Normal', 'Anomaly']))

        cm = confusion_matrix(self.y_test, test_pred)
        precision = precision_score(self.y_test, test_pred, zero_division=0)
        recall = recall_score(self.y_test, test_pred, zero_division=0)
        f1 = f1_score(self.y_test, test_pred, zero_division=0)
        accuracy = accuracy_score(self.y_test, test_pred)

        print(f"\nMetrics:")
        print(f"  Accuracy:  {accuracy:.4f}")
        print(f"  Precision: {precision:.4f}")
        print(f"  Recall:    {recall:.4f}")
        print(f"  F1-Score:  {f1:.4f}")

        self.training_stats['evaluation']['test_metrics'] = {
            'accuracy': float(accuracy),
            'precision': float(precision),
            'recall': float(recall),
            'f1_score': float(f1),
            'confusion_matrix': cm.tolist()
        }

    def create_visualizations(self):
        """Generate visualizations"""
        print("\n" + "="*80)
        print("STEP 8: CREATING VISUALIZATIONS")
        print("="*80)

        # 1. Training history
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5))
        ax1.plot(self.history.history['loss'], label='Train')
        ax1.plot(self.history.history['val_loss'], label='Val')
        ax1.set_title('Loss')
        ax1.legend()
        ax2.plot(self.history.history['accuracy'], label='Train')
        ax2.plot(self.history.history['val_accuracy'], label='Val')
        ax2.set_title('Accuracy')
        ax2.legend()
        plt.tight_layout()
        viz_file = self.viz_dir / '01_training_history.png'
        plt.savefig(viz_file, dpi=150)
        plt.close()
        self.visualizations.append(str(viz_file))

        # 2. Error distribution
        fig, axes = plt.subplots(1, 3, figsize=(18, 5))
        for ax, (name, errors, labels) in zip(axes, [
            ('Train', self.train_errors, self.y_train),
            ('Val', self.val_errors, self.y_val),
            ('Test', self.test_errors, self.y_test)
        ]):
            ax.hist(errors[labels==0], bins=50, alpha=0.7, label='Normal', color='blue')
            ax.hist(errors[labels==1], bins=50, alpha=0.7, label='Anomaly', color='red')
            ax.axvline(self.threshold, color='orange', linestyle='--', label='Threshold')
            ax.set_title(name)
            ax.legend()
        plt.tight_layout()
        viz_file = self.viz_dir / '02_error_distribution.png'
        plt.savefig(viz_file, dpi=150)
        plt.close()
        self.visualizations.append(str(viz_file))

        # 3. Confusion matrix
        test_pred = (self.test_errors > self.threshold).astype(int)
        cm = confusion_matrix(self.y_test, test_pred)
        plt.figure(figsize=(8, 6))
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                   xticklabels=['Normal', 'Anomaly'],
                   yticklabels=['Normal', 'Anomaly'])
        plt.title('Confusion Matrix')
        plt.tight_layout()
        viz_file = self.viz_dir / '03_confusion_matrix.png'
        plt.savefig(viz_file, dpi=150)
        plt.close()
        self.visualizations.append(str(viz_file))

        # 4. ROC curve
        fpr, tpr, _ = roc_curve(self.y_test, self.test_errors)
        roc_auc = auc(fpr, tpr)
        plt.figure(figsize=(8, 6))
        plt.plot(fpr, tpr, label=f'AUC = {roc_auc:.3f}')
        plt.plot([0, 1], [0, 1], 'k--')
        plt.xlabel('FPR')
        plt.ylabel('TPR')
        plt.title('ROC Curve')
        plt.legend()
        plt.tight_layout()
        viz_file = self.viz_dir / '04_roc_curve.png'
        plt.savefig(viz_file, dpi=150)
        plt.close()
        self.visualizations.append(str(viz_file))
        self.training_stats['evaluation']['test_metrics']['roc_auc'] = float(roc_auc)

        # 5. PR curve
        precision, recall, _ = precision_recall_curve(self.y_test, self.test_errors)
        pr_auc = auc(recall, precision)
        plt.figure(figsize=(8, 6))
        plt.plot(recall, precision, label=f'AUC = {pr_auc:.3f}')
        plt.xlabel('Recall')
        plt.ylabel('Precision')
        plt.title('Precision-Recall Curve')
        plt.legend()
        plt.tight_layout()
        viz_file = self.viz_dir / '05_pr_curve.png'
        plt.savefig(viz_file, dpi=150)
        plt.close()
        self.visualizations.append(str(viz_file))
        self.training_stats['evaluation']['test_metrics']['pr_auc'] = float(pr_auc)

        print(f"Created {len(self.visualizations)} visualizations")

    def save_model(self):
        """Save model and artifacts"""
        print("\n" + "="*80)
        print("STEP 9: SAVING MODEL")
        print("="*80)

        self.model.save(self.output_dir / 'lstm_model.h5')

        with open(self.output_dir / 'tokenizer.pkl', 'wb') as f:
            pickle.dump(self.tokenizer, f)

        with open(self.output_dir / 'threshold.json', 'w') as f:
            json.dump({'threshold': float(self.threshold)}, f)

        with open(self.output_dir / 'training_stats.json', 'w') as f:
            json.dump(self.training_stats, f, indent=2)

        print("All artifacts saved!")

    def generate_report(self):
        """Generate markdown report"""
        print("\n" + "="*80)
        print("STEP 10: GENERATING REPORT")
        print("="*80)

        report_file = self.output_dir / 'LSTM_Training_Report.md'

        with open(report_file, 'w') as f:
            f.write("# LSTM Autoencoder Training Report\n\n")
            f.write(f"**Date**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

            f.write("## Training Results\n\n")
            f.write(f"- Epochs: {self.training_stats['training']['epochs_run']}\n")
            f.write(f"- Best epoch: {self.training_stats['training']['best_epoch']}\n")
            f.write(f"- Best val loss: {self.training_stats['training']['best_val_loss']:.4f}\n\n")

            f.write("## Test Metrics\n\n")
            metrics = self.training_stats['evaluation']['test_metrics']
            f.write(f"- Accuracy: {metrics['accuracy']:.4f}\n")
            f.write(f"- Precision: {metrics['precision']:.4f}\n")
            f.write(f"- Recall: {metrics['recall']:.4f}\n")
            f.write(f"- F1-Score: {metrics['f1_score']:.4f}\n")
            f.write(f"- ROC-AUC: {metrics['roc_auc']:.4f}\n")
            f.write(f"- PR-AUC: {metrics['pr_auc']:.4f}\n\n")

            f.write("## Visualizations\n\n")
            for viz in self.visualizations:
                f.write(f"- {Path(viz).name}\n")

        print(f"Report saved: {report_file.name}")


def main():
    """Main training pipeline"""
    trainer = LSTMAutoencoderTrainer()

    try:
        trainer.load_data()
        trainer.preprocess_logs()
        trainer.build_model(embedding_dim=128, lstm_units=128)
        trainer.train_model(epochs=20, batch_size=32)  # Reduced from 64 to prevent OOM
        trainer.calculate_errors()
        trainer.determine_threshold(percentile=95)
        trainer.evaluate_model()
        trainer.create_visualizations()
        trainer.save_model()
        trainer.generate_report()

        print("\n" + "="*80)
        print("TRAINING COMPLETE!")
        print("="*80)
        print("Next: Download models/lstm_autoencoder/ folder")

    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
