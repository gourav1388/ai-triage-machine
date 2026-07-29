"""
Feature Engineering Pipeline for Phase 2
Transforms raw data into ML-ready features for model training
"""

import os
import json
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

class FeatureEngineer:
    def __init__(self, temp_dir='data/temp', processed_dir='data/processed'):
        self.temp_dir = Path(temp_dir)
        self.processed_dir = Path(processed_dir)
        self.unified_dir = self.processed_dir / 'unified'
        self.unified_dir.mkdir(parents=True, exist_ok=True)

        self.feature_stats = {
            'timestamp': datetime.now().isoformat(),
            'metrics': {},
            'logs': {},
            'unified': {}
        }

    def process_lo2_metrics(self, max_files=10):
        """Process LO2 metrics and extract features"""
        print("\n" + "="*80)
        print("PROCESSING LO2 METRICS")
        print("="*80)

        metrics_dir = self.temp_dir / 'lo2_sample' / 'metrics'

        if not metrics_dir.exists():
            print("❌ Metrics directory not found. Please extract lo2-sample.zip first.")
            return None

        metric_files = sorted(list(metrics_dir.glob('*.csv')))[:max_files]
        print(f"\nProcessing {len(metric_files)} metric files...")

        all_metrics = []

        for i, mfile in enumerate(metric_files, 1):
            try:
                print(f"  [{i}/{len(metric_files)}] Processing {mfile.name}...", end='')

                # Read CSV
                df = pd.read_csv(mfile, low_memory=False)

                # Extract timestamp from filename
                timestamp_unix = int(mfile.stem.split('-')[-1])
                df['timestamp_unix'] = timestamp_unix
                df['timestamp'] = pd.to_datetime(timestamp_unix, unit='s')
                df['source_file'] = mfile.name

                # Select key metrics (reduce dimensionality)
                key_metrics = [
                    'timestamp', 'timestamp_unix', 'source_file',
                    # CPU metrics
                    'node_cpu_seconds_total&cpu=0&mode=user',
                    'node_cpu_seconds_total&cpu=0&mode=system',
                    'node_cpu_seconds_total&cpu=0&mode=idle',
                    # Memory metrics
                    'node_memory_MemTotal_bytes',
                    'node_memory_MemAvailable_bytes',
                    'node_memory_MemFree_bytes',
                    # Load metrics
                    'node_load1',
                    'node_load5',
                    'node_load15',
                    # Go runtime
                    'go_goroutines',
                    'go_memstats_alloc_bytes',
                    'go_gc_duration_seconds_sum'
                ]

                # Select available columns
                available_cols = [col for col in key_metrics if col in df.columns]
                df_subset = df[available_cols].copy()

                all_metrics.append(df_subset)
                print(" OK")

            except Exception as e:
                print(f" ERROR: {e}")
                continue

        if not all_metrics:
            print("ERROR: No metrics processed")
            return None

        # Combine all metrics
        print("\n[Combining] Merging all metric files...")
        metrics_df = pd.concat(all_metrics, ignore_index=True)

        # Feature engineering
        print("[Engineering] Creating features...")

        # Calculate CPU utilization
        if 'node_cpu_seconds_total&cpu=0&mode=idle' in metrics_df.columns:
            metrics_df['cpu_utilization'] = 100 - (
                metrics_df['node_cpu_seconds_total&cpu=0&mode=idle'] /
                (metrics_df['node_cpu_seconds_total&cpu=0&mode=user'] +
                 metrics_df['node_cpu_seconds_total&cpu=0&mode=system'] +
                 metrics_df['node_cpu_seconds_total&cpu=0&mode=idle']) * 100
            ).fillna(0)

        # Calculate memory utilization
        if 'node_memory_MemTotal_bytes' in metrics_df.columns:
            metrics_df['memory_utilization'] = (
                (metrics_df['node_memory_MemTotal_bytes'] -
                 metrics_df['node_memory_MemAvailable_bytes']) /
                metrics_df['node_memory_MemTotal_bytes'] * 100
            ).fillna(0)

        # Statistical features (rolling windows would be added here for time series)
        numeric_cols = metrics_df.select_dtypes(include=[np.number]).columns

        print(f"\n[Summary] Processed metrics:")
        print(f"  Total rows: {len(metrics_df):,}")
        print(f"  Total columns: {len(metrics_df.columns)}")
        print(f"  Numeric features: {len(numeric_cols)}")
        print(f"  Memory usage: {metrics_df.memory_usage(deep=True).sum() / 1024**2:.2f} MB")

        # Save processed metrics
        output_file = self.processed_dir / 'lo2_microservice' / 'metrics_engineered.csv'
        metrics_df.to_csv(output_file, index=False)
        print(f"\nSaved: {output_file}")

        self.feature_stats['metrics'] = {
            'total_rows': len(metrics_df),
            'total_columns': len(metrics_df.columns),
            'numeric_features': len(numeric_cols),
            'files_processed': len(metric_files)
        }

        return metrics_df

    def process_logs_simple(self, max_entries=10000):
        """Simple log processing with basic features"""
        print("\n" + "="*80)
        print("PROCESSING LOGS")
        print("="*80)

        logs_dir = self.temp_dir / 'lo2_sample' / 'logs'

        if not logs_dir.exists():
            print("⚠️  Logs directory not found. Skipping log processing.")
            return None

        print(f"\nScanning log files...")
        log_files = list(logs_dir.rglob('*.log')) + list(logs_dir.rglob('*.txt'))

        if not log_files:
            print("⚠️  No log files found.")
            return None

        print(f"Found {len(log_files)} log files")

        all_logs = []
        total_processed = 0

        for i, lfile in enumerate(log_files[:20], 1):  # Process first 20 files
            if total_processed >= max_entries:
                break

            try:
                print(f"  [{i}/{min(20, len(log_files))}] Processing {lfile.name}...", end='')

                with open(lfile, 'r', encoding='utf-8', errors='ignore') as f:
                    lines = f.readlines()[:1000]  # First 1000 lines per file

                    for line_num, line in enumerate(lines, 1):
                        if total_processed >= max_entries:
                            break

                        line = line.strip()
                        if not line:
                            continue

                        # Extract basic features
                        log_entry = {
                            'log_line': line[:500],  # Truncate long lines
                            'source_file': lfile.name,
                            'service': lfile.parent.name if lfile.parent != logs_dir else 'unknown',
                            'line_number': line_num,
                            'line_length': len(line),
                            'has_error': 1 if any(kw in line.lower() for kw in ['error', 'fail', 'exception']) else 0,
                            'has_warning': 1 if 'warning' in line.lower() or 'warn' in line.lower() else 0,
                            'has_info': 1 if 'info' in line.lower() else 0,
                        }

                        all_logs.append(log_entry)
                        total_processed += 1

                print(f" OK ({total_processed} entries)")

            except Exception as e:
                print(f" ERROR: {e}")
                continue

        if not all_logs:
            print("ERROR: No logs processed")
            return None

        logs_df = pd.DataFrame(all_logs)

        print(f"\n[Summary] Processed logs:")
        print(f"  Total entries: {len(logs_df):,}")
        print(f"  Error entries: {logs_df['has_error'].sum():,}")
        print(f"  Warning entries: {logs_df['has_warning'].sum():,}")
        print(f"  Services: {logs_df['service'].nunique()}")

        # Save processed logs
        output_file = self.processed_dir / 'lo2_microservice' / 'logs_engineered.csv'
        logs_df.to_csv(output_file, index=False)
        print(f"\nSaved: {output_file}")

        self.feature_stats['logs'] = {
            'total_entries': len(logs_df),
            'error_count': int(logs_df['has_error'].sum()),
            'warning_count': int(logs_df['has_warning'].sum()),
            'services': int(logs_df['service'].nunique())
        }

        return logs_df

    def create_train_val_test_splits(self, df, target_name, test_size=0.15, val_size=0.15):
        """Split data into train/val/test sets"""
        print("\n" + "="*80)
        print(f"CREATING TRAIN/VAL/TEST SPLITS - {target_name}")
        print("="*80)

        total_rows = len(df)

        # Calculate split sizes
        test_count = int(total_rows * test_size)
        val_count = int(total_rows * val_size)
        train_count = total_rows - test_count - val_count

        print(f"\nTotal rows: {total_rows:,}")
        print(f"  Train: {train_count:,} ({train_count/total_rows*100:.1f}%)")
        print(f"  Val:   {val_count:,} ({val_count/total_rows*100:.1f}%)")
        print(f"  Test:  {test_count:,} ({test_count/total_rows*100:.1f}%)")

        # Simple split (no shuffling to preserve temporal order if exists)
        train_df = df.iloc[:train_count].copy()
        val_df = df.iloc[train_count:train_count+val_count].copy()
        test_df = df.iloc[train_count+val_count:].copy()

        # Save splits
        train_file = self.unified_dir / f'{target_name}_train.csv'
        val_file = self.unified_dir / f'{target_name}_val.csv'
        test_file = self.unified_dir / f'{target_name}_test.csv'

        print("\n[Saving] Writing split files...")
        train_df.to_csv(train_file, index=False)
        print(f"  Saved: {train_file.name}")

        val_df.to_csv(val_file, index=False)
        print(f"  Saved: {val_file.name}")

        test_df.to_csv(test_file, index=False)
        print(f"  Saved: {test_file.name}")

        return {
            'train_size': len(train_df),
            'val_size': len(val_df),
            'test_size': len(test_df),
            'train_file': str(train_file),
            'val_file': str(val_file),
            'test_file': str(test_file)
        }

    def generate_summary(self):
        """Generate feature engineering summary"""
        print("\n" + "="*80)
        print("GENERATING SUMMARY")
        print("="*80)

        summary_file = self.unified_dir / 'feature_engineering_summary.json'

        with open(summary_file, 'w') as f:
            json.dump(self.feature_stats, f, indent=2)

        print(f"\nSummary saved: {summary_file}")
        print("\nFeature Engineering Summary:")
        print(json.dumps(self.feature_stats, indent=2))

def main():
    """Main feature engineering pipeline"""
    print("\n" + "="*80)
    print("FEATURE ENGINEERING PIPELINE - PHASE 2")
    print("Master's Dissertation: Generative AI for Performance Engineering")
    print("="*80)

    engineer = FeatureEngineer()

    try:
        # Step 1: Process LO2 Metrics
        metrics_df = engineer.process_lo2_metrics(max_files=10)

        # Step 2: Process Logs (simple version)
        logs_df = engineer.process_logs_simple(max_entries=10000)

        # Step 3: Create splits for metrics
        if metrics_df is not None:
            metrics_splits = engineer.create_train_val_test_splits(
                metrics_df, 'metrics'
            )
            engineer.feature_stats['unified']['metrics_splits'] = metrics_splits

        # Step 4: Create splits for logs
        if logs_df is not None:
            logs_splits = engineer.create_train_val_test_splits(
                logs_df, 'logs'
            )
            engineer.feature_stats['unified']['logs_splits'] = logs_splits

        # Step 5: Generate summary
        engineer.generate_summary()

        print("\n" + "="*80)
        print("FEATURE ENGINEERING COMPLETE")
        print("="*80)
        print(f"\nProcessed data available in: data/processed/unified/")

    except Exception as e:
        print(f"\nERROR during feature engineering: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()
