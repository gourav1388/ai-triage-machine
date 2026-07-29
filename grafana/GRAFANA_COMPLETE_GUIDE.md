# Grafana Complete Setup & Usage Guide
**Phase 5: Real-Time Anomaly Detection Dashboard**
**Last Updated:** July 10, 2026
**Author:** Research Student (BITS Pilani)

---

## Table of Contents
1. [Overview](#overview)
2. [Quick Start](#quick-start)
3. [Initial Setup](#initial-setup)
4. [Dashboard Components](#dashboard-components)
5. [RCA Integration](#rca-integration)
6. [Troubleshooting](#troubleshooting)

---

## Overview

The Anomaly Detection Dashboard provides real-time visualization of system metrics, anomaly detection, and AI-generated root cause analysis (RCA) for a containerized microservices platform.

### Dashboard Panels (7 total)

1. **CPU Utilization Gauge** - Real-time CPU usage with thresholds
2. **Memory Utilization Gauge** - Real-time memory usage with thresholds
3. **System Load Graph** - 1m, 5m, 15m load averages timeline
4. **Anomaly Detection Timeline** - Visual markers for detected anomalies
5. **Node Exporter Health** - Go runtime metrics (goroutines, memory)
6. **Memory Details** - Available, free, total memory over time
7. **Service Health Status** - Real-time service health monitoring

### Key Features

- ✅ **Real-time metrics** from Prometheus
- ✅ **Anomaly annotations** with orange vertical lines
- ✅ **RCA integration** via PostgreSQL database
- ✅ **Interactive tooltips** showing detailed RCA text
- ✅ **Auto-refresh** every 5 seconds

---

## Quick Start

### Prerequisites

```bash
# Verify containers are running
docker ps

# Expected containers:
# - prometheus (healthy)
# - grafana (healthy)
# - postgres-rca (healthy)
# - node-exporter (healthy)
```

### Access Dashboard

1. **URL:** [http://localhost:3000](http://localhost:3000)
2. **Credentials:** admin / admin
3. **Dashboard:** Navigate to Dashboards → Anomaly Detection Dashboard

---

## Initial Setup

### Step 1: Add Prometheus Data Source

1. Go to **Connections** → **Data Sources**
2. Click **Add data source** → Select **Prometheus**
3. Configure:
   - **Name:** `Prometheus` (case-sensitive)
   - **URL:** `http://prometheus:9090`
   - **Access:** Server (default)
4. Click **Save & Test** (should show "Data source is working")

### Step 2: Add PostgreSQL Data Source (for RCA)

1. Go to **Connections** → **Data Sources**
2. Click **Add data source** → Select **PostgreSQL**
3. Configure:
   - **Name:** `RCA Database` (case-sensitive)
   - **Host:** `postgres-rca:5432`
   - **Database:** `anomaly_rca`
   - **User:** `grafana`
   - **Password:** `grafana123`
   - **TLS/SSL Mode:** disable
   - **Version:** 15+
4. Click **Save & Test** (should show "Database Connection OK")

### Step 3: Import Dashboard

#### Method 1: Via Grafana UI (Recommended)

1. Go to **Dashboards** → **New** → **Import**
2. Click **Upload JSON file**
3. Select: `grafana/dashboards/anomaly-detection-dashboard.json`
4. Select data sources:
   - **Prometheus:** Prometheus
   - **RCA Database:** RCA Database
5. Click **Import**

#### Method 2: Via Docker Volume (Pre-configured)

Dashboard is auto-loaded from:
```
docker/grafana/provisioning/dashboards/anomaly-detection-dashboard.json
```

If using provisioning, restart Grafana:
```bash
docker restart grafana
```

---

## Dashboard Components

### 1. CPU & Memory Gauges

**Purpose:** Show current utilization with color-coded thresholds

**Thresholds:**
- Green: 0-60% (normal)
- Yellow: 60-80% (warning)
- Red: 80-100% (critical)

**Metrics:**
- CPU: `rate(node_cpu_seconds_total{mode="user"}[1m]) * 100`
- Memory: `(1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100`

### 2. Anomaly Detection Timeline

**Purpose:** Visual timeline showing when anomalies were detected

**Features:**
- **Orange vertical lines** mark anomaly timestamps
- **Hover tooltip** shows:
  - Anomaly ID
  - Severity (low/medium/high/critical)
  - Detected time
  - Full RCA text (if generated)
- **Bar height** indicates severity level

**Query:**
```promql
# Aggregated count of anomalies per service
sum by(service_name) (anomaly_detected)
```

### 3. System Load Graph

**Purpose:** Monitor system load averages over time

**Metrics:**
- Load 1m (short-term)
- Load 5m (medium-term)
- Load 15m (long-term)

**Interpretation:**
- Load < CPU cores = healthy
- Load > CPU cores = system under stress

### 4. Service Health Status Table

**Purpose:** Real-time health monitoring of all services

**Columns:**
- Service Name
- Status (UP/DOWN)
- Last Scrape
- Scrape Duration

---

## RCA Integration

### How RCA Annotations Work

1. **Anomaly Detection Service** detects anomaly
2. **Perplexity API** generates RCA text
3. **PostgreSQL** stores RCA in `grafana_annotations` table
4. **Grafana** queries annotations and displays as orange lines

### Annotation Query

The dashboard uses this SQL query to fetch annotations:

```sql
SELECT
  time,
  title,
  text,
  tags
FROM grafana_annotations
WHERE time >= $__from AND time <= $__to
ORDER BY time ASC
```

**Note:** `time` column is epoch milliseconds (bigint), not timestamp.

### Viewing RCA Details

1. **Hover over orange line** on any timeline panel
2. **Tooltip shows:**
   - Title: "Anomaly: {anomaly_id}"
   - Full RCA analysis text
   - Tags: perplexity, anomaly
3. **Click annotation** to get more details

### Manual RCA Queries

Access the chat interface for ad-hoc queries:
- **URL:** [http://localhost:8002/chat](http://localhost:8002/chat)
- **Example queries:**
  - "What anomalies were detected in the last hour?"
  - "Explain the most recent high-severity anomaly"
  - "What are the common patterns in today's anomalies?"

---

## Troubleshooting

### Issue: Dashboard Shows "No Data"

**Check Prometheus:**
```bash
# Verify Prometheus is collecting metrics
curl http://localhost:9090/api/v1/targets

# Should show all targets as "up"
```

**Check Grafana Data Source:**
1. Go to Connections → Data Sources → Prometheus
2. Click "Save & Test"
3. Should show green "Data source is working"

**Verify time range:**
- Click time picker (top right)
- Try "Last 5 minutes" or "Last 15 minutes"

### Issue: Annotations Not Showing

**Verify PostgreSQL connection:**
```bash
# Test database connectivity
docker exec postgres-rca psql -U grafana -d anomaly_rca -c "SELECT COUNT(*) FROM grafana_annotations;"
```

**Check annotation query:**
1. Dashboard settings → Annotations
2. Verify "RCA Annotations" is enabled
3. Check query syntax matches schema

**Verify data exists:**
```bash
# Check recent annotations
docker exec postgres-rca psql -U grafana -d anomaly_rca -c "SELECT time, title FROM grafana_annotations ORDER BY time DESC LIMIT 5;"
```

### Issue: Wrong Time Zone

**Fix:**
1. User icon (bottom left) → Preferences
2. Set **Timezone:** Browser Time
3. Save

### Issue: Panels Not Loading

**Refresh dashboard:**
1. Click refresh button (top right)
2. Or press Ctrl+R (browser refresh)

**Check browser console:**
1. F12 → Console tab
2. Look for errors (CORS, network, etc.)

**Restart Grafana:**
```bash
docker restart grafana
```

---

## Advanced Configuration

### Custom Dashboards

To create custom panels:
1. Click **Add** → **Visualization**
2. Select data source (Prometheus or RCA Database)
3. Write PromQL query or SQL query
4. Configure visualization type
5. Save panel

### Alerting

To set up alerts:
1. Edit panel → Alert tab
2. Create alert rule
3. Set conditions (e.g., CPU > 80% for 5 minutes)
4. Configure notification channels

### Variables

Dashboard supports template variables:
- `$service` - Filter by service name
- `$severity` - Filter by anomaly severity

Edit variables: Dashboard settings → Variables

---

## Dashboard Maintenance

### Backup Dashboard

Export as JSON:
1. Dashboard settings (gear icon)
2. JSON Model
3. Copy JSON
4. Save to file

### Update Dashboard

1. Make changes in UI
2. Dashboard settings → JSON Model
3. Copy updated JSON
4. Update `grafana/dashboards/anomaly-detection-dashboard.json`
5. Commit to Git

### Reset Dashboard

If dashboard becomes corrupted:
1. Delete from Grafana UI
2. Re-import from JSON file

---

## Performance Optimization

### Reduce Query Load

- Increase refresh interval (Settings → Refresh)
- Reduce time range window
- Use query caching (Prometheus)

### Database Optimization

For large annotation datasets:
```sql
-- Add index on time column
CREATE INDEX idx_grafana_annotations_time ON grafana_annotations(time DESC);

-- Clean old annotations (15-day retention)
DELETE FROM grafana_annotations WHERE time < EXTRACT(EPOCH FROM NOW() - INTERVAL '15 days') * 1000;
```

---

## Related Documentation

- **Phase 5 Complete:** [phase5/PHASE5_COMPLETE.md](../phase5/PHASE5_COMPLETE.md)
- **Database Integration:** [phase5/PHASE5_DATABASE_INTEGRATION_COMPLETE.md](../phase5/PHASE5_DATABASE_INTEGRATION_COMPLETE.md)
- **Load Testing:** [phase5/LOAD_TESTING_GUIDE.md](../phase5/LOAD_TESTING_GUIDE.md)
- **Demo Guide:** [DEMO_GUIDE.md](../DEMO_GUIDE.md)

---

## Quick Reference

### Important URLs

- **Grafana:** [http://localhost:3000](http://localhost:3000)
- **Prometheus:** [http://localhost:9090](http://localhost:9090)
- **RCA Chat:** [http://localhost:8002/chat](http://localhost:8002/chat)
- **RCA API:** [http://localhost:8002/api/stats](http://localhost:8002/api/stats)

### Default Credentials

- **Grafana:** admin / admin
- **PostgreSQL:** grafana / grafana123

### Useful Commands

```bash
# View Grafana logs
docker logs grafana --tail 50 --follow

# Restart Grafana
docker restart grafana

# Check database stats
curl http://localhost:8002/api/stats

# Verify annotations
docker exec postgres-rca psql -U grafana -d anomaly_rca -c "SELECT COUNT(*) FROM grafana_annotations;"
```

---

**For issues or questions, refer to the troubleshooting section or check Docker logs.**
