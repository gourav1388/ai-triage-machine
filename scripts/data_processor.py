"""
Data Processing Pipeline for Phase 2
Processes LO2, LogHub, and Microsoft Cloud datasets
"""

import os
import json
import zipfile
import tarfile
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
import re
import warnings
warnings.filterwarnings('ignore')

class DataProcessor:
    def __init__(self, raw_dir='data/raw', processed_dir='data/processed'):
        self.raw_dir = Path(raw_dir)
        self.processed_dir = Path(processed_dir)
        self.temp_dir = Path('data/temp')
        self.temp_dir.mkdir(parents=True, exist_ok=True)

        self.inventory = {
            'datasets': {},
            'processing_timestamp': datetime.now().isoformat(),
            'total_raw_size_mb': 0,
            'total_processed_size_mb': 0
        }

    def get_size_mb(self, path):
        """Get size of file or directory in MB"""
        if os.path.isfile(path):
            return os.path.getsize(path) / (1024 * 1024)
        total = 0
        for root, dirs, files in os.walk(path):
            total += sum(os.path.getsize(os.path.join(root, f)) for f in files)
        return total / (1024 * 1024)

    def extract_archive(self, archive_path, extract_to):
        """Extract zip or tar archive"""
        extract_to = Path(extract_to)
        extract_to.mkdir(parents=True, exist_ok=True)

        if archive_path.suffix == '.zip':
            with zipfile.ZipFile(archive_path, 'r') as zip_ref:
                zip_ref.extractall(extract_to)
        elif archive_path.suffix == '.gz' or '.tar' in archive_path.name:
            with tarfile.open(archive_path, 'r:*') as tar_ref:
                tar_ref.extractall(extract_to)

        return extract_to

    def process_lo2_dataset(self):
        """Process LO2 Microservices Dataset"""
        print("\n" + "="*80)
        print("PROCESSING LO2 MICROSERVICES DATASET")
        print("="*80)

        lo2_raw = self.raw_dir / 'lo2_microservice'
        lo2_processed = self.processed_dir / 'lo2_microservice'
        lo2_processed.mkdir(parents=True, exist_ok=True)

        # Extract lo2-sample.zip
        sample_zip = lo2_raw / 'lo2-sample.zip'
        print(f"\n[1/5] Extracting {sample_zip.name}...")
        temp_extract = self.temp_dir / 'lo2_sample'
        self.extract_archive(sample_zip, temp_extract)

        # Find metrics and logs directories
        metrics_dir = temp_extract / 'metrics'
        logs_dir = temp_extract / 'logs'

        # Process metrics
        print("[2/5] Processing metrics CSV files...")
        metrics_files = list(metrics_dir.glob('*.csv')) if metrics_dir.exists() else []

        if metrics_files:
            print(f"    Found {len(metrics_files)} metric files")
            all_metrics = []

            for i, mfile in enumerate(metrics_files[:10], 1):  # Process first 10 for speed
                try:
                    df = pd.read_csv(mfile)
                    df['source_file'] = mfile.name
                    df['timestamp_unix'] = int(mfile.stem.split('-')[-1])
                    all_metrics.append(df)
                    if i % 5 == 0:
                        print(f"    Processed {i}/{min(10, len(metrics_files))} files")
                except Exception as e:
                    print(f"    Warning: Failed to process {mfile.name}: {e}")

            if all_metrics:
                metrics_df = pd.concat(all_metrics, ignore_index=True)

                # Convert timestamp
                if 'timestamp_unix' in metrics_df.columns:
                    metrics_df['timestamp'] = pd.to_datetime(metrics_df['timestamp_unix'], unit='s', errors='coerce')

                # Save processed metrics
                output_file = lo2_processed / 'metrics_processed.csv'
                metrics_df.to_csv(output_file, index=False)
                print(f"    ✓ Saved: {output_file.name} ({self.get_size_mb(output_file):.2f} MB)")
                print(f"    Shape: {metrics_df.shape[0]:,} rows × {metrics_df.shape[1]} columns")

        # Process logs
        print("\n[3/5] Processing log files...")
        if logs_dir.exists():
            log_files = list(logs_dir.rglob('*.log')) + list(logs_dir.rglob('*.txt'))
            print(f"    Found {len(log_files)} log files")

            if log_files:
                all_logs = []
                for i, lfile in enumerate(log_files[:20], 1):  # Process first 20 for speed
                    try:
                        with open(lfile, 'r', encoding='utf-8', errors='ignore') as f:
                            lines = f.readlines()
                            for line in lines[:1000]:  # First 1000 lines per file
                                all_logs.append({
                                    'log_entry': line.strip(),
                                    'source_file': lfile.name,
                                    'service': lfile.parent.name if lfile.parent != logs_dir else 'unknown'
                                })
                        if i % 5 == 0:
                            print(f"    Processed {i}/{min(20, len(log_files))} files")
                    except Exception as e:
                        print(f"    Warning: Failed to process {lfile.name}: {e}")

                if all_logs:
                    logs_df = pd.DataFrame(all_logs)
                    output_file = lo2_processed / 'logs_processed.csv'
                    logs_df.to_csv(output_file, index=False)
                    print(f"    ✓ Saved: {output_file.name} ({self.get_size_mb(output_file):.2f} MB)")
                    print(f"    Shape: {logs_df.shape[0]:,} rows × {logs_df.shape[1]} columns")

        # Generate summary
        print("\n[4/5] Generating summary statistics...")
        summary = {
            'dataset': 'LO2 Microservices',
            'total_metric_files': len(metrics_files),
            'processed_metric_files': min(10, len(metrics_files)),
            'total_log_files': len(log_files) if logs_dir.exists() else 0,
            'processed_log_files': min(20, len(log_files)) if logs_dir.exists() else 0,
            'metrics_shape': list(metrics_df.shape) if 'metrics_df' in locals() else [0, 0],
            'logs_shape': list(logs_df.shape) if 'logs_df' in locals() else [0, 0]
        }

        with open(lo2_processed / 'data_summary.json', 'w') as f:
            json.dump(summary, f, indent=2)

        print(f"    ✓ Saved: data_summary.json")

        # Cleanup temp
        print("[5/5] Cleaning up temporary files...")
        import shutil
        if temp_extract.exists():
            shutil.rmtree(temp_extract)

        self.inventory['datasets']['lo2_microservice'] = summary
        print(f"\n✓ LO2 Dataset Processing Complete")

    def process_loghub_dataset(self):
        """Process LogHub Multi-Source Dataset"""
        print("\n" + "="*80)
        print("PROCESSING LOGHUB DATASETS")
        print("="*80)

        loghub_raw = self.raw_dir / 'loghub'
        loghub_processed = self.processed_dir / 'loghub'
        loghub_processed.mkdir(parents=True, exist_ok=True)

        # Get all archives
        archives = list(loghub_raw.glob('*.zip')) + list(loghub_raw.glob('*.tar.gz'))
        print(f"\nFound {len(archives)} log source archives")

        # Priority sources for production monitoring
        priority_sources = ['HDFS', 'Hadoop', 'Spark', 'OpenStack', 'Linux', 'Apache']

        all_logs = []
        processed_sources = []

        for archive in archives:
            source_name = archive.stem.replace('.tar', '').replace('_v1', '').replace('_v2', '').replace('_v3_TraceBench', '')

            # Process priority sources first
            if not any(p in source_name for p in priority_sources):
                continue

            print(f"\n[Processing] {source_name}...")

            try:
                temp_extract = self.temp_dir / source_name
                self.extract_archive(archive, temp_extract)

                # Find log files
                log_files = list(temp_extract.rglob('*.log')) + list(temp_extract.rglob('*.txt'))

                if not log_files:
                    print(f"    No log files found in {source_name}")
                    continue

                print(f"    Found {len(log_files)} log files")

                source_logs = []
                for lfile in log_files[:5]:  # First 5 files per source
                    try:
                        with open(lfile, 'r', encoding='utf-8', errors='ignore') as f:
                            lines = f.readlines()[:500]  # First 500 lines
                            for line in lines:
                                if line.strip():
                                    source_logs.append({
                                        'timestamp': datetime.now().isoformat(),
                                        'source': source_name,
                                        'log_entry': line.strip()[:500],  # Truncate long lines
                                        'file': lfile.name
                                    })
                    except Exception as e:
                        continue

                if source_logs:
                    all_logs.extend(source_logs)
                    processed_sources.append(source_name)
                    print(f"    ✓ Processed {len(source_logs)} log entries")

                # Cleanup
                import shutil
                if temp_extract.exists():
                    shutil.rmtree(temp_extract)

            except Exception as e:
                print(f"    ✗ Error processing {source_name}: {e}")

        # Save unified logs
        if all_logs:
            print(f"\n[Saving] Unified log dataset...")
            logs_df = pd.DataFrame(all_logs)
            output_file = loghub_processed / 'unified_logs.csv'
            logs_df.to_csv(output_file, index=False)
            print(f"    ✓ Saved: {output_file.name} ({self.get_size_mb(output_file):.2f} MB)")
            print(f"    Shape: {logs_df.shape[0]:,} rows × {logs_df.shape[1]} columns")
            print(f"    Sources: {', '.join(processed_sources)}")

        # Generate summary
        summary = {
            'dataset': 'LogHub',
            'total_sources': len(archives),
            'processed_sources': len(processed_sources),
            'source_names': processed_sources,
            'total_log_entries': len(all_logs),
            'unified_shape': list(logs_df.shape) if 'logs_df' in locals() else [0, 0]
        }

        with open(loghub_processed / 'statistics.json', 'w') as f:
            json.dump(summary, f, indent=2)

        self.inventory['datasets']['loghub'] = summary
        print(f"\n✓ LogHub Dataset Processing Complete")

    def process_microsoft_cloud_dataset(self):
        """Process Microsoft Cloud Monitoring Dataset"""
        print("\n" + "="*80)
        print("PROCESSING MICROSOFT CLOUD DATASET")
        print("="*80)

        cloud_raw = self.raw_dir / 'microsoft_cloud'
        cloud_processed = self.processed_dir / 'microsoft_cloud'
        cloud_processed.mkdir(parents=True, exist_ok=True)

        # Extract archive
        archive = cloud_raw / 'cloud-monitoring-dataset-master.zip'
        print(f"\n[1/3] Extracting {archive.name}...")
        temp_extract = self.temp_dir / 'microsoft_cloud'
        self.extract_archive(archive, temp_extract)

        # Find data directory
        data_dir = temp_extract / 'cloud-monitoring-dataset-master' / 'data'

        if not data_dir.exists():
            print(f"    ✗ Data directory not found")
            return

        print(f"[2/3] Processing application metrics...")

        # Process each metric category
        all_metrics = []
        metric_dirs = [d for d in data_dir.iterdir() if d.is_dir()]

        print(f"    Found {len(metric_dirs)} metric categories")

        for metric_dir in metric_dirs:
            metric_type = metric_dir.name
            csv_files = list(metric_dir.glob('*.csv'))

            for csv_file in csv_files:
                try:
                    df = pd.read_csv(csv_file)
                    df['metric_type'] = metric_type
                    df['source_file'] = csv_file.name
                    all_metrics.append(df)
                except Exception as e:
                    continue

        if all_metrics:
            metrics_df = pd.concat(all_metrics, ignore_index=True)
            output_file = cloud_processed / 'metrics_processed.csv'
            metrics_df.to_csv(output_file, index=False)
            print(f"    ✓ Saved: {output_file.name} ({self.get_size_mb(output_file):.2f} MB)")
            print(f"    Shape: {metrics_df.shape[0]:,} rows × {metrics_df.shape[1]} columns")

        # Generate summary
        print(f"[3/3] Generating summary...")
        summary = {
            'dataset': 'Microsoft Cloud Monitoring',
            'metric_categories': len(metric_dirs),
            'category_names': [d.name for d in metric_dirs],
            'total_files': sum(len(list(d.glob('*.csv'))) for d in metric_dirs),
            'processed_shape': list(metrics_df.shape) if 'metrics_df' in locals() else [0, 0]
        }

        with open(cloud_processed / 'data_summary.json', 'w') as f:
            json.dump(summary, f, indent=2)

        # Cleanup
        import shutil
        if temp_extract.exists():
            shutil.rmtree(temp_extract)

        self.inventory['datasets']['microsoft_cloud'] = summary
        print(f"\n✓ Microsoft Cloud Dataset Processing Complete")

    def create_unified_dataset(self):
        """Create unified dataset with train/val/test splits"""
        print("\n" + "="*80)
        print("CREATING UNIFIED DATASET")
        print("="*80)

        unified_dir = self.processed_dir / 'unified'
        unified_dir.mkdir(parents=True, exist_ok=True)

        # Combine all logs
        print("\n[1/2] Combining log datasets...")
        all_logs = []

        # LO2 logs
        lo2_logs = self.processed_dir / 'lo2_microservice' / 'logs_processed.csv'
        if lo2_logs.exists():
            df = pd.read_csv(lo2_logs)
            df['dataset_source'] = 'lo2_microservice'
            all_logs.append(df)
            print(f"    + LO2 logs: {df.shape[0]:,} entries")

        # LogHub logs
        loghub_logs = self.processed_dir / 'loghub' / 'unified_logs.csv'
        if loghub_logs.exists():
            df = pd.read_csv(loghub_logs)
            df['dataset_source'] = 'loghub'
            all_logs.append(df)
            print(f"    + LogHub logs: {df.shape[0]:,} entries")

        if all_logs:
            combined_logs = pd.concat(all_logs, ignore_index=True)

            # Train/val/test split
            train_size = int(0.7 * len(combined_logs))
            val_size = int(0.15 * len(combined_logs))

            train_logs = combined_logs[:train_size]
            val_logs = combined_logs[train_size:train_size+val_size]
            test_logs = combined_logs[train_size+val_size:]

            train_logs.to_csv(unified_dir / 'logs_train.csv', index=False)
            val_logs.to_csv(unified_dir / 'logs_val.csv', index=False)
            test_logs.to_csv(unified_dir / 'logs_test.csv', index=False)

            print(f"    ✓ Train: {len(train_logs):,} | Val: {len(val_logs):,} | Test: {len(test_logs):,}")

        # Combine all metrics
        print("\n[2/2] Combining metric datasets...")
        all_metrics = []

        # LO2 metrics
        lo2_metrics = self.processed_dir / 'lo2_microservice' / 'metrics_processed.csv'
        if lo2_metrics.exists():
            df = pd.read_csv(lo2_metrics)
            df['dataset_source'] = 'lo2_microservice'
            all_metrics.append(df)
            print(f"    + LO2 metrics: {df.shape[0]:,} entries")

        # Microsoft Cloud metrics
        cloud_metrics = self.processed_dir / 'microsoft_cloud' / 'metrics_processed.csv'
        if cloud_metrics.exists():
            df = pd.read_csv(cloud_metrics)
            df['dataset_source'] = 'microsoft_cloud'
            all_metrics.append(df)
            print(f"    + Microsoft Cloud metrics: {df.shape[0]:,} entries")

        if all_metrics:
            combined_metrics = pd.concat(all_metrics, ignore_index=True)

            # Train/val/test split
            train_size = int(0.7 * len(combined_metrics))
            val_size = int(0.15 * len(combined_metrics))

            train_metrics = combined_metrics[:train_size]
            val_metrics = combined_metrics[train_size:train_size+val_size]
            test_metrics = combined_metrics[train_size+val_size:]

            train_metrics.to_csv(unified_dir / 'metrics_train.csv', index=False)
            val_metrics.to_csv(unified_dir / 'metrics_val.csv', index=False)
            test_metrics.to_csv(unified_dir / 'metrics_test.csv', index=False)

            print(f"    ✓ Train: {len(train_metrics):,} | Val: {len(val_metrics):,} | Test: {len(test_metrics):,}")

        # Save dataset stats
        stats = {
            'total_logs': len(combined_logs) if 'combined_logs' in locals() else 0,
            'total_metrics': len(combined_metrics) if 'combined_metrics' in locals() else 0,
            'splits': {
                'train': 0.7,
                'val': 0.15,
                'test': 0.15
            }
        }

        with open(unified_dir / 'dataset_stats.json', 'w') as f:
            json.dump(stats, f, indent=2)

        print(f"\n✓ Unified Dataset Creation Complete")

    def generate_inventory_report(self):
        """Generate final inventory report"""
        print("\n" + "="*80)
        print("GENERATING INVENTORY REPORT")
        print("="*80)

        # Calculate sizes
        self.inventory['total_raw_size_mb'] = self.get_size_mb(self.raw_dir)
        self.inventory['total_processed_size_mb'] = self.get_size_mb(self.processed_dir)

        # Save JSON report
        report_file = self.processed_dir / 'dataset_inventory.json'
        with open(report_file, 'w') as f:
            json.dump(self.inventory, f, indent=2)

        print(f"\n✓ Inventory report saved: {report_file}")
        print(f"    Raw data size: {self.inventory['total_raw_size_mb']:.2f} MB")
        print(f"    Processed data size: {self.inventory['total_processed_size_mb']:.2f} MB")
        print(f"    Compression ratio: {self.inventory['total_raw_size_mb']/self.inventory['total_processed_size_mb']:.2f}x")

def main():
    """Main processing pipeline"""
    print("\n" + "="*80)
    print("DATA PROCESSING PIPELINE - PHASE 2")
    print("Master's Dissertation: Generative AI for Performance Engineering")
    print("="*80)

    processor = DataProcessor()

    try:
        # Step 1: Process LO2
        processor.process_lo2_dataset()

        # Step 2: Process LogHub
        processor.process_loghub_dataset()

        # Step 3: Process Microsoft Cloud
        processor.process_microsoft_cloud_dataset()

        # Step 4: Create Unified Dataset
        processor.create_unified_dataset()

        # Step 5: Generate Inventory
        processor.generate_inventory_report()

        print("\n" + "="*80)
        print("✓ ALL PROCESSING COMPLETE")
        print("="*80)
        print(f"\nProcessed data available in: data/processed/")

    except Exception as e:
        print(f"\n✗ Error during processing: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()
