#!/bin/bash

# Data Processing Pipeline for Phase 2
# Processes LO2, LogHub, and Microsoft Cloud datasets

set -e

PROJECT_ROOT="$(pwd)"
RAW_DIR="$PROJECT_ROOT/data/raw"
PROCESSED_DIR="$PROJECT_ROOT/data/processed"
TEMP_DIR="$PROJECT_ROOT/data/temp"

echo "================================================================================"
echo "DATA PROCESSING PIPELINE - PHASE 2"
echo "Master's Dissertation: Generative AI for Performance Engineering"
echo "================================================================================"
echo ""

# Create directories
mkdir -p "$PROCESSED_DIR/lo2_microservice"
mkdir -p "$PROCESSED_DIR/loghub"
mkdir -p "$PROCESSED_DIR/microsoft_cloud"
mkdir -p "$PROCESSED_DIR/unified"
mkdir -p "$PROCESSED_DIR/visualizations"
mkdir -p "$TEMP_DIR"

# ============================================================================
# STEP 1: Process LO2 Dataset
# ============================================================================
echo "================================================================================"
echo "PROCESSING LO2 MICROSERVICES DATASET"
echo "================================================================================"
echo ""

echo "[1/5] Extracting lo2-sample.zip..."
unzip -q "$RAW_DIR/lo2_microservice/lo2-sample.zip" -d "$TEMP_DIR/lo2_sample"
echo "    ✓ Extracted successfully"

echo "[2/5] Analyzing metrics structure..."
METRICS_DIR="$TEMP_DIR/lo2_sample/metrics"
if [ -d "$METRICS_DIR" ]; then
    METRIC_COUNT=$(ls -1 "$METRICS_DIR"/*.csv 2>/dev/null | wc -l)
    echo "    Found $METRIC_COUNT metric CSV files"

    # Sample first metric file
    FIRST_METRIC=$(ls -1 "$METRICS_DIR"/*.csv | head -1)
    if [ -f "$FIRST_METRIC" ]; then
        echo "    Sample metric file: $(basename "$FIRST_METRIC")"
        head -3 "$FIRST_METRIC" | cat
    fi
fi

echo ""
echo "[3/5] Analyzing logs structure..."
LOGS_DIR="$TEMP_DIR/lo2_sample/logs"
if [ -d "$LOGS_DIR" ]; then
    LOG_COUNT=$(find "$LOGS_DIR" -type f \( -name "*.log" -o -name "*.txt" \) | wc -l)
    echo "    Found $LOG_COUNT log files"

    # List service directories
    echo "    Service directories:"
    ls -1 "$LOGS_DIR" | head -10
fi

echo ""
echo "[4/5] Creating summary..."
cat > "$PROCESSED_DIR/lo2_microservice/data_summary.json" << EOF
{
  "dataset": "LO2 Microservices",
  "total_metric_files": $METRIC_COUNT,
  "total_log_files": $LOG_COUNT,
  "extraction_path": "$TEMP_DIR/lo2_sample",
  "status": "extracted_ready_for_processing"
}
EOF
echo "    ✓ Saved: data_summary.json"

echo ""
echo "[5/5] Cleaning up (keeping extracted files for manual processing)..."
echo "    ✓ LO2 dataset extracted to: $TEMP_DIR/lo2_sample"

echo ""
echo "✓ LO2 Dataset Processing Complete"

# ============================================================================
# STEP 2: Process LogHub Dataset
# ============================================================================
echo ""
echo "================================================================================"
echo "PROCESSING LOGHUB DATASETS"
echo "================================================================================"
echo ""

LOGHUB_SOURCES=$(ls -1 "$RAW_DIR/loghub" | wc -l)
echo "Found $LOGHUB_SOURCES log source archives"
echo ""

# Priority sources for production monitoring
PRIORITY_SOURCES=("HDFS" "Hadoop" "Spark" "OpenStack" "Linux" "Apache")

PROCESSED_COUNT=0
for source in "${PRIORITY_SOURCES[@]}"; do
    ARCHIVE=$(find "$RAW_DIR/loghub" -iname "${source}*" -type f | head -1)

    if [ -f "$ARCHIVE" ]; then
        echo "[Processing] $source..."

        EXTRACT_DIR="$TEMP_DIR/loghub_$source"
        mkdir -p "$EXTRACT_DIR"

        # Extract based on file type
        if [[ "$ARCHIVE" == *.tar.gz ]]; then
            tar -xzf "$ARCHIVE" -C "$EXTRACT_DIR" 2>/dev/null || echo "    Warning: Extraction had issues"
        elif [[ "$ARCHIVE" == *.zip ]]; then
            unzip -q "$ARCHIVE" -d "$EXTRACT_DIR" 2>/dev/null || echo "    Warning: Extraction had issues"
        fi

        # Count log files
        LOG_COUNT=$(find "$EXTRACT_DIR" -type f \( -name "*.log" -o -name "*.txt" \) 2>/dev/null | wc -l)
        echo "    Found $LOG_COUNT log files"
        echo "    ✓ Extracted to: $EXTRACT_DIR"

        PROCESSED_COUNT=$((PROCESSED_COUNT + 1))
    fi
done

echo ""
echo "Processed $PROCESSED_COUNT priority sources"

# Create summary
cat > "$PROCESSED_DIR/loghub/statistics.json" << EOF
{
  "dataset": "LogHub",
  "total_sources": $LOGHUB_SOURCES,
  "processed_sources": $PROCESSED_COUNT,
  "extraction_path": "$TEMP_DIR",
  "status": "extracted_ready_for_processing"
}
EOF

echo "✓ LogHub Dataset Processing Complete"

# ============================================================================
# STEP 3: Process Microsoft Cloud Dataset
# ============================================================================
echo ""
echo "================================================================================"
echo "PROCESSING MICROSOFT CLOUD DATASET"
echo "================================================================================"
echo ""

echo "[1/3] Extracting cloud-monitoring-dataset-master.zip..."
unzip -q "$RAW_DIR/microsoft_cloud/cloud-monitoring-dataset-master.zip" -d "$TEMP_DIR/microsoft_cloud"
echo "    ✓ Extracted successfully"

echo "[2/3] Analyzing dataset structure..."
DATA_DIR="$TEMP_DIR/microsoft_cloud/cloud-monitoring-dataset-master/data"

if [ -d "$DATA_DIR" ]; then
    METRIC_CATEGORIES=$(ls -1 "$DATA_DIR" | wc -l)
    echo "    Found $METRIC_CATEGORIES metric categories:"
    ls -1 "$DATA_DIR" | head -10

    echo ""
    echo "    Sample files from first category:"
    FIRST_CAT=$(ls -1 "$DATA_DIR" | head -1)
    ls -1 "$DATA_DIR/$FIRST_CAT" | head -5
fi

echo ""
echo "[3/3] Creating summary..."
cat > "$PROCESSED_DIR/microsoft_cloud/data_summary.json" << EOF
{
  "dataset": "Microsoft Cloud Monitoring",
  "metric_categories": $METRIC_CATEGORIES,
  "extraction_path": "$TEMP_DIR/microsoft_cloud",
  "status": "extracted_ready_for_processing"
}
EOF
echo "    ✓ Saved: data_summary.json"

echo ""
echo "✓ Microsoft Cloud Dataset Processing Complete"

# ============================================================================
# STEP 4: Generate Inventory Report
# ============================================================================
echo ""
echo "================================================================================"
echo "GENERATING INVENTORY REPORT"
echo "================================================================================"
echo ""

# Calculate sizes
RAW_SIZE=$(du -sm "$RAW_DIR" | cut -f1)
PROCESSED_SIZE=$(du -sm "$PROCESSED_DIR" | cut -f1)
TEMP_SIZE=$(du -sm "$TEMP_DIR" | cut -f1)

cat > "$PROCESSED_DIR/dataset_inventory.json" << EOF
{
  "processing_timestamp": "$(date -Iseconds)",
  "datasets": {
    "lo2_microservice": {
      "raw_archive": "lo2-sample.zip",
      "raw_size_mb": $(stat -c%s "$RAW_DIR/lo2_microservice/lo2-sample.zip" 2>/dev/null | awk '{print int($1/1024/1024)}' || echo 0),
      "status": "extracted"
    },
    "loghub": {
      "total_archives": $LOGHUB_SOURCES,
      "processed_archives": $PROCESSED_COUNT,
      "status": "extracted"
    },
    "microsoft_cloud": {
      "raw_archive": "cloud-monitoring-dataset-master.zip",
      "raw_size_mb": $(stat -c%s "$RAW_DIR/microsoft_cloud/cloud-monitoring-dataset-master.zip" 2>/dev/null | awk '{print int($1/1024/1024)}' || echo 0),
      "status": "extracted"
    }
  },
  "storage_summary": {
    "total_raw_size_mb": $RAW_SIZE,
    "total_processed_size_mb": $PROCESSED_SIZE,
    "total_temp_size_mb": $TEMP_SIZE
  }
}
EOF

echo "✓ Inventory report saved: $PROCESSED_DIR/dataset_inventory.json"
echo ""
echo "Storage Summary:"
echo "    Raw data: $RAW_SIZE MB"
echo "    Processed data: $PROCESSED_SIZE MB"
echo "    Temporary files: $TEMP_SIZE MB"

# ============================================================================
# COMPLETION
# ============================================================================
echo ""
echo "================================================================================"
echo "✓ EXTRACTION COMPLETE"
echo "================================================================================"
echo ""
echo "Next Steps:"
echo "1. Extracted datasets are in: $TEMP_DIR"
echo "2. Run Python scripts for detailed processing and feature extraction"
echo "3. Generate EDA reports and visualizations"
echo ""
echo "Processed data available in: $PROCESSED_DIR"
echo "================================================================================"
