# Raw Datasets Directory

This directory contains the raw datasets for Phase 2 data preparation.

## Dataset Sources

### LO2 Microservices
- **Download from**: https://zenodo.org/records/14938118
- **Files to download**:
  - `lo2-sample.zip` (1 GB)
  - `data-appendix.pdf` (documentation)
  - `lo2-scripts.zip` (processing scripts)
- **Place in**: `data/raw/lo2_microservice/`

### LogHub
- **Download from**: https://github.com/logpai/loghub
- **Priority sources**: HDFS, Hadoop, Spark, OpenStack, Linux, Apache
- **Place in**: `data/raw/loghub/`

### Microsoft Cloud Monitoring
- **Download from**: https://github.com/Azure/AzurePublicDataset
- **File**: `cloud-monitoring-dataset-master.zip`
- **Place in**: `data/raw/microsoft_cloud/`

## Note

Large dataset files (*.zip, *.tar, *.tar.gz) are excluded from git to save space.
Download the datasets manually using the links above.

## Processing

After downloading, run:
```bash
bash scripts/process_data.sh
```

This will extract and organize the datasets for model training.
