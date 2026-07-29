# Data Retention & Cleanup Guide

## Overview

To prevent unlimited database growth in the development environment, an **automatic 15-day data retention policy** has been implemented.

**What gets cleaned up:**
- Anomalies older than 15 days
- Associated RCA analyses
- Grafana annotations

---

## Automatic Cleanup Functions

The database includes built-in cleanup functions that were created during initial setup:

### Functions Available:

1. **`cleanup_old_data(retention_days)`** - Deletes old data
2. **`data_retention_status`** (view) - Shows what data exists and what's eligible for cleanup
3. **`vacuum_after_cleanup()`** - Reclaims disk space after deletion

---

## Usage

### Option 1: Python Cleanup Script (Recommended)

**Check retention status (no deletions):**
```bash
python -m phase5.cleanup_old_data --status
```

**Preview what would be deleted (dry run):**
```bash
python -m phase5.cleanup_old_data --dry-run
```

**Clean up data older than 15 days (default):**
```bash
python -m phase5.cleanup_old_data
```

**Clean up data older than 7 days:**
```bash
python -m phase5.cleanup_old_data --days 7
```

**Clean up data older than 30 days:**
```bash
python -m phase5.cleanup_old_data --days 30
```

---

### Option 2: Direct PostgreSQL Queries

**Check retention status:**
```sql
docker exec -it postgres-rca psql -U grafana -d anomaly_rca -c "SELECT * FROM data_retention_status;"
```

**Preview what would be deleted:**
```sql
docker exec -it postgres-rca psql -U grafana -d anomaly_rca -c "
  SELECT
    (SELECT COUNT(*) FROM anomalies WHERE detected_at < NOW() - INTERVAL '15 days') AS old_anomalies,
    (SELECT COUNT(*) FROM rca_analyses WHERE created_at < NOW() - INTERVAL '15 days') AS old_rcas,
    (SELECT COUNT(*) FROM grafana_annotations WHERE created_at < NOW() - INTERVAL '15 days') AS old_annotations;
"
```

**Run cleanup (15 days):**
```sql
docker exec -it postgres-rca psql -U grafana -d anomaly_rca -c "SELECT * FROM cleanup_old_data();"
```

**Run cleanup (7 days):**
```sql
docker exec -it postgres-rca psql -U grafana -d anomaly_rca -c "SELECT * FROM cleanup_old_data(7);"
```

**Reclaim disk space after cleanup:**
```sql
docker exec -it postgres-rca psql -U grafana -d anomaly_rca -c "SELECT vacuum_after_cleanup();"
```

---

## Automated Cleanup

### Option 1: Windows Task Scheduler

**Create a scheduled task to run weekly:**

1. Open Task Scheduler
2. Create Basic Task
3. Name: "PostgreSQL Cleanup"
4. Trigger: Weekly (e.g., every Sunday at 2 AM)
5. Action: Start a program
   - Program: `python`
   - Arguments: `-m phase5.cleanup_old_data`
   - Start in: `C:\Users\Maahi\Documents\BITS_Pilani\Sem4_Dissertion\generative-ai-performance-engineering\generative-ai-performance-engineering-full`

### Option 2: Cron Job (Linux/Mac)

Add to crontab (`crontab -e`):

```bash
# Run cleanup every Sunday at 2 AM
0 2 * * 0 cd /path/to/project && python -m phase5.cleanup_old_data
```

### Option 3: Docker Exec Cron (from host)

Add to host crontab:

```bash
# Run cleanup every Sunday at 2 AM
0 2 * * 0 docker exec postgres-rca psql -U grafana -d anomaly_rca -c "SELECT * FROM cleanup_old_data();"
```

---

## Monitoring

### Check Current Status

**Using Python script:**
```bash
python -m phase5.cleanup_old_data --status
```

**Example output:**
```
======================================================================
Current Data Retention Status
======================================================================

Table: anomalies
  Total records: 125
  Last 15 days: 120
  Older than 15 days: 5
  Oldest record: 2026-11-15 10:23:45
  Newest record: 2026-07-06 14:12:16
  Table size: 128 kB

Table: grafana_annotations
  Total records: 98
  Last 15 days: 95
  Older than 15 days: 3
  Oldest record: 2026-11-16 08:15:22
  Newest record: 2026-07-06 14:11:31
  Table size: 64 kB

Table: rca_analyses
  Total records: 110
  Last 15 days: 105
  Older than 15 days: 5
  Oldest record: 2026-11-15 10:24:12
  Newest record: 2026-07-06 14:12:18
  Table size: 256 kB
```

### Check Database Size

```bash
docker exec -it postgres-rca psql -U grafana -d anomaly_rca -c "
  SELECT
    pg_database.datname,
    pg_size_pretty(pg_database_size(pg_database.datname)) AS size
  FROM pg_database
  WHERE datname = 'anomaly_rca';
"
```

---

## Example Workflow

### Weekly Maintenance Routine

```bash
# 1. Check current status
python -m phase5.cleanup_old_data --status

# 2. Preview what would be deleted (dry run)
python -m phase5.cleanup_old_data --dry-run

# 3. Perform cleanup if satisfied
python -m phase5.cleanup_old_data

# 4. Verify cleanup worked
python -m phase5.cleanup_old_data --status
```

---

## Retention Policy Details

### Default Settings

- **Retention period:** 15 days
- **Applies to:** All anomalies, RCAs, and annotations
- **Based on:** `detected_at` timestamp for anomalies, `created_at` for RCAs and annotations

### Customization

**Change retention period:**
- Modify the default in `cleanup_old_data()` function
- Or pass `--days` parameter when running script

**Disable cleanup:**
- Simply don't run the cleanup script
- Data will accumulate indefinitely (not recommended for dev)

---

## Safety Features

### Dry Run Mode

Always preview before deleting:
```bash
python -m phase5.cleanup_old_data --dry-run
```

### Transaction Safety

- All deletions happen in a single transaction
- If any error occurs, entire cleanup is rolled back
- No partial deletions

### Cascade Deletes

- When anomaly is deleted, associated RCAs and annotations are automatically deleted
- Enforced by foreign key constraints
- Prevents orphaned records

---

## Troubleshooting

### "Permission denied" error

Make sure you're running as the correct user with database access.

### "Function does not exist" error

The cleanup functions may not be initialized. Run:
```bash
docker exec -it postgres-rca psql -U grafana -d anomaly_rca < phase5/database_schema.sql
```

Or use the Python script:
```bash
python -m phase5.cleanup_old_data --init
```

### Disk space not reclaimed

After cleanup, run VACUUM:
```bash
python -m phase5.cleanup_old_data  # Already includes VACUUM
```

Or manually:
```sql
docker exec -it postgres-rca psql -U grafana -d anomaly_rca -c "SELECT vacuum_after_cleanup();"
```

---

## Performance Impact

### Cleanup Performance

- **Small dataset (< 1000 records):** < 1 second
- **Medium dataset (1000-10000 records):** 1-5 seconds
- **Large dataset (> 10000 records):** 5-30 seconds

### Database Impact

- Cleanup uses DELETE queries (transactional, safe)
- VACUUM reclaims space but locks tables briefly
- **Recommendation:** Run during low-traffic periods (e.g., 2 AM)

---

## Files

**Database Schema:**
- [database_schema.sql](database_schema.sql) - Includes cleanup functions

**Cleanup Scripts:**
- [cleanup_old_data.py](cleanup_old_data.py) - Python cleanup script
- [database_cleanup.sql](database_cleanup.sql) - Standalone SQL cleanup script

**Documentation:**
- [DATA_RETENTION_README.md](DATA_RETENTION_README.md) - This file

---

## Quick Reference

| Task | Command |
|------|---------|
| Check status | `python -m phase5.cleanup_old_data --status` |
| Dry run | `python -m phase5.cleanup_old_data --dry-run` |
| Cleanup (15 days) | `python -m phase5.cleanup_old_data` |
| Cleanup (7 days) | `python -m phase5.cleanup_old_data --days 7` |
| Cleanup (30 days) | `python -m phase5.cleanup_old_data --days 30` |
| Initialize functions | `python -m phase5.cleanup_old_data --init` |
| SQL cleanup | `docker exec -it postgres-rca psql -U grafana -d anomaly_rca -c "SELECT * FROM cleanup_old_data();"` |
| Check DB size | `docker exec -it postgres-rca psql -U grafana -d anomaly_rca -c "SELECT pg_size_pretty(pg_database_size('anomaly_rca'));"` |

---

**Author:** Research Student, BITS Pilani
**Date:** July 6, 2026
**Phase:** 5 - Database Maintenance
