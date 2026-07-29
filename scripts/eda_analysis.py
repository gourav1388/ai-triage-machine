"""
Exploratory Data Analysis (EDA) for Phase 2
Generates visualizations and statistical analysis of processed data
"""

import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# Set style for better-looking plots
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (12, 6)
plt.rcParams['font.size'] = 10

class EDAAnalyzer:
    def __init__(self, processed_dir='data/processed', output_dir='data/processed/visualizations'):
        self.processed_dir = Path(processed_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.metrics_file = self.processed_dir / 'lo2_microservice' / 'metrics_engineered.csv'
        self.logs_file = self.processed_dir / 'lo2_microservice' / 'logs_engineered.csv'

        self.plots_created = []

    def load_data(self):
        """Load processed datasets"""
        print("\n" + "="*80)
        print("LOADING PROCESSED DATA")
        print("="*80)

        print(f"\n[1/2] Loading metrics data...")
        self.metrics_df = pd.read_csv(self.metrics_file)
        print(f"  Shape: {self.metrics_df.shape[0]:,} rows x {self.metrics_df.shape[1]} columns")

        print(f"\n[2/2] Loading logs data...")
        self.logs_df = pd.read_csv(self.logs_file)
        print(f"  Shape: {self.logs_df.shape[0]:,} rows x {self.logs_df.shape[1]} columns")

    def analyze_metrics(self):
        """Analyze and visualize metrics data"""
        print("\n" + "="*80)
        print("ANALYZING METRICS DATA")
        print("="*80)

        # Select numeric columns
        numeric_cols = self.metrics_df.select_dtypes(include=[np.number]).columns
        numeric_cols = [col for col in numeric_cols if col not in ['timestamp_unix']]

        print(f"\nNumeric features: {len(numeric_cols)}")

        # 1. Distribution plots for key features
        print("\n[1/6] Creating distribution plots...")

        if 'cpu_utilization' in self.metrics_df.columns:
            plt.figure(figsize=(10, 6))
            plt.hist(self.metrics_df['cpu_utilization'].dropna(), bins=50, edgecolor='black', alpha=0.7)
            plt.title('CPU Utilization Distribution', fontsize=14, fontweight='bold')
            plt.xlabel('CPU Utilization (%)')
            plt.ylabel('Frequency')
            plt.grid(axis='y', alpha=0.5)
            output_file = self.output_dir / '01_cpu_distribution.png'
            plt.savefig(output_file, dpi=150, bbox_inches='tight')
            plt.close()
            self.plots_created.append(str(output_file))
            print(f"  Saved: {output_file.name}")

        if 'memory_utilization' in self.metrics_df.columns:
            plt.figure(figsize=(10, 6))
            plt.hist(self.metrics_df['memory_utilization'].dropna(), bins=50, edgecolor='black', alpha=0.7, color='orange')
            plt.title('Memory Utilization Distribution', fontsize=14, fontweight='bold')
            plt.xlabel('Memory Utilization (%)')
            plt.ylabel('Frequency')
            plt.grid(axis='y', alpha=0.5)
            output_file = self.output_dir / '02_memory_distribution.png'
            plt.savefig(output_file, dpi=150, bbox_inches='tight')
            plt.close()
            self.plots_created.append(str(output_file))
            print(f"  Saved: {output_file.name}")

        # 2. Time series plots
        print("\n[2/6] Creating time series plots...")

        if 'timestamp' in self.metrics_df.columns:
            self.metrics_df['timestamp'] = pd.to_datetime(self.metrics_df['timestamp'])

            if 'cpu_utilization' in self.metrics_df.columns:
                plt.figure(figsize=(14, 6))
                plt.plot(self.metrics_df['timestamp'], self.metrics_df['cpu_utilization'], linewidth=1.5, color='steelblue')
                plt.title('CPU Utilization Over Time', fontsize=14, fontweight='bold')
                plt.xlabel('Time')
                plt.ylabel('CPU Utilization (%)')
                plt.xticks(rotation=45)
                plt.grid(alpha=0.3)
                output_file = self.output_dir / '03_cpu_timeseries.png'
                plt.savefig(output_file, dpi=150, bbox_inches='tight')
                plt.close()
                self.plots_created.append(str(output_file))
                print(f"  Saved: {output_file.name}")

        # 3. Box plots for outlier detection
        print("\n[3/6] Creating box plots...")

        key_features = []
        if 'node_load1' in self.metrics_df.columns:
            key_features.append('node_load1')
        if 'node_load5' in self.metrics_df.columns:
            key_features.append('node_load5')
        if 'go_goroutines' in self.metrics_df.columns:
            key_features.append('go_goroutines')

        if key_features:
            fig, axes = plt.subplots(1, len(key_features), figsize=(15, 5))
            if len(key_features) == 1:
                axes = [axes]

            for ax, feature in zip(axes, key_features):
                ax.boxplot(self.metrics_df[feature].dropna(), vert=True)
                ax.set_title(feature, fontweight='bold')
                ax.set_ylabel('Value')
                ax.grid(axis='y', alpha=0.3)

            plt.tight_layout()
            output_file = self.output_dir / '04_boxplots.png'
            plt.savefig(output_file, dpi=150, bbox_inches='tight')
            plt.close()
            self.plots_created.append(str(output_file))
            print(f"  Saved: {output_file.name}")

        # 4. Correlation heatmap
        print("\n[4/6] Creating correlation heatmap...")

        if len(numeric_cols) > 1:
            corr_matrix = self.metrics_df[numeric_cols].corr()

            plt.figure(figsize=(12, 10))
            sns.heatmap(corr_matrix, annot=False, cmap='coolwarm', center=0,
                       square=True, linewidths=0.5, cbar_kws={"shrink": 0.8})
            plt.title('Feature Correlation Matrix', fontsize=14, fontweight='bold', pad=20)
            plt.tight_layout()
            output_file = self.output_dir / '05_correlation_heatmap.png'
            plt.savefig(output_file, dpi=150, bbox_inches='tight')
            plt.close()
            self.plots_created.append(str(output_file))
            print(f"  Saved: {output_file.name}")

        # 5. Summary statistics
        print("\n[5/6] Computing summary statistics...")

        stats_df = self.metrics_df[numeric_cols].describe()
        print("\nSummary Statistics:")
        print(stats_df.to_string())

        # Save statistics
        stats_file = self.output_dir / 'metrics_statistics.csv'
        stats_df.to_csv(stats_file)
        print(f"\nSaved statistics: {stats_file.name}")

        # 6. Missing value analysis
        print("\n[6/6] Analyzing missing values...")

        missing_pct = (self.metrics_df.isnull().sum() / len(self.metrics_df) * 100).sort_values(ascending=False)
        missing_pct = missing_pct[missing_pct > 0]

        if len(missing_pct) > 0:
            plt.figure(figsize=(10, 6))
            missing_pct.plot(kind='bar', color='coral')
            plt.title('Missing Values by Feature', fontsize=14, fontweight='bold')
            plt.xlabel('Feature')
            plt.ylabel('Missing Percentage (%)')
            plt.xticks(rotation=45, ha='right')
            plt.grid(axis='y', alpha=0.3)
            output_file = self.output_dir / '06_missing_values.png'
            plt.savefig(output_file, dpi=150, bbox_inches='tight')
            plt.close()
            self.plots_created.append(str(output_file))
            print(f"  Saved: {output_file.name}")
        else:
            print("  No missing values found!")

    def analyze_logs(self):
        """Analyze and visualize logs data"""
        print("\n" + "="*80)
        print("ANALYZING LOGS DATA")
        print("="*80)

        # 1. Log level distribution
        print("\n[1/4] Creating log level distribution...")

        error_count = self.logs_df['has_error'].sum()
        warning_count = self.logs_df['has_warning'].sum()
        info_count = self.logs_df['has_info'].sum()
        other_count = len(self.logs_df) - error_count - warning_count - info_count

        labels = ['Error', 'Warning', 'Info', 'Other']
        sizes = [error_count, warning_count, info_count, other_count]
        colors = ['#ff6b6b', '#feca57', '#48dbfb', '#dfe6e9']
        explode = (0.1, 0, 0, 0)  # Explode error slice

        plt.figure(figsize=(10, 8))
        plt.pie(sizes, explode=explode, labels=labels, colors=colors, autopct='%1.1f%%',
               shadow=True, startangle=90, textprops={'fontsize': 12})
        plt.title('Log Level Distribution', fontsize=14, fontweight='bold', pad=20)
        output_file = self.output_dir / '07_log_levels_pie.png'
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        plt.close()
        self.plots_created.append(str(output_file))
        print(f"  Saved: {output_file.name}")

        # 2. Error counts by service
        print("\n[2/4] Creating error counts by service...")

        error_by_service = self.logs_df[self.logs_df['has_error'] == 1].groupby('service').size().sort_values(ascending=False)

        if len(error_by_service) > 0:
            plt.figure(figsize=(10, 6))
            error_by_service.plot(kind='bar', color='crimson', edgecolor='black')
            plt.title('Error Counts by Service', fontsize=14, fontweight='bold')
            plt.xlabel('Service')
            plt.ylabel('Error Count')
            plt.xticks(rotation=45, ha='right')
            plt.grid(axis='y', alpha=0.3)
            output_file = self.output_dir / '08_errors_by_service.png'
            plt.savefig(output_file, dpi=150, bbox_inches='tight')
            plt.close()
            self.plots_created.append(str(output_file))
            print(f"  Saved: {output_file.name}")

        # 3. Log line length distribution
        print("\n[3/4] Creating log line length distribution...")

        plt.figure(figsize=(10, 6))
        plt.hist(self.logs_df['line_length'], bins=50, edgecolor='black', alpha=0.7, color='teal')
        plt.title('Log Line Length Distribution', fontsize=14, fontweight='bold')
        plt.xlabel('Line Length (characters)')
        plt.ylabel('Frequency')
        plt.grid(axis='y', alpha=0.5)
        output_file = self.output_dir / '09_log_length_distribution.png'
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        plt.close()
        self.plots_created.append(str(output_file))
        print(f"  Saved: {output_file.name}")

        # 4. Log statistics
        print("\n[4/4] Computing log statistics...")

        log_stats = {
            'Total Logs': len(self.logs_df),
            'Error Logs': int(error_count),
            'Warning Logs': int(warning_count),
            'Info Logs': int(info_count),
            'Unique Services': self.logs_df['service'].nunique(),
            'Avg Line Length': self.logs_df['line_length'].mean(),
            'Error Rate (%)': (error_count / len(self.logs_df) * 100)
        }

        print("\nLog Statistics:")
        for key, value in log_stats.items():
            if isinstance(value, float):
                print(f"  {key}: {value:.2f}")
            else:
                print(f"  {key}: {value:,}")

        # Save log statistics
        stats_df = pd.DataFrame([log_stats])
        stats_file = self.output_dir / 'logs_statistics.csv'
        stats_df.to_csv(stats_file, index=False)
        print(f"\nSaved statistics: {stats_file.name}")

    def generate_summary_report(self):
        """Generate summary markdown report"""
        print("\n" + "="*80)
        print("GENERATING SUMMARY REPORT")
        print("="*80)

        report_file = self.output_dir / 'EDA_Summary.md'

        with open(report_file, 'w') as f:
            f.write("# Exploratory Data Analysis (EDA) Report\n\n")
            f.write("**Phase 2: Data Preparation**\n\n")
            f.write("---\n\n")

            f.write("## Visualizations Created\n\n")
            for i, plot in enumerate(self.plots_created, 1):
                plot_name = Path(plot).name
                f.write(f"{i}. [{plot_name}]({plot_name})\n")

            f.write("\n---\n\n")
            f.write("## Metrics Dataset Overview\n\n")
            f.write(f"- **Total Samples**: {len(self.metrics_df):,}\n")
            f.write(f"- **Features**: {len(self.metrics_df.columns)}\n")
            f.write(f"- **Numeric Features**: {len(self.metrics_df.select_dtypes(include=[np.number]).columns)}\n\n")

            f.write("## Logs Dataset Overview\n\n")
            f.write(f"- **Total Log Entries**: {len(self.logs_df):,}\n")
            f.write(f"- **Error Entries**: {self.logs_df['has_error'].sum():,}\n")
            f.write(f"- **Warning Entries**: {self.logs_df['has_warning'].sum():,}\n")
            f.write(f"- **Services**: {self.logs_df['service'].nunique()}\n\n")

            f.write("---\n\n")
            f.write("**Report Generated**: Using Python with matplotlib & seaborn\n")

        print(f"\nSummary report saved: {report_file.name}")
        print(f"Total visualizations created: {len(self.plots_created)}")

def main():
    """Main EDA pipeline"""
    print("\n" + "="*80)
    print("EXPLORATORY DATA ANALYSIS - PHASE 2")
    print("Master's Dissertation: Generative AI for Performance Engineering")
    print("="*80)

    analyzer = EDAAnalyzer()

    try:
        # Load data
        analyzer.load_data()

        # Analyze metrics
        analyzer.analyze_metrics()

        # Analyze logs
        analyzer.analyze_logs()

        # Generate summary
        analyzer.generate_summary_report()

        print("\n" + "="*80)
        print("EDA COMPLETE")
        print("="*80)
        print(f"\nVisualizations available in: data/processed/visualizations/")

    except Exception as e:
        print(f"\nERROR during EDA: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()
