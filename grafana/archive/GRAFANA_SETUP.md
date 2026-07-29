# Grafana Dashboard Setup Guide
**Phase 5: Real-Time Anomaly Detection Dashboard**
**Date**: July 3, 2026
**Author**: Research Student (BITS Pilani)

---

## Overview

This dashboard provides real-time visualization of anomaly detection metrics, service health, and system performance for the containerized microservices monitoring platform.

### Dashboard Components

1. **CPU Utilization Gauge** - Current CPU usage with threshold indicators
2. **Memory Utilization Gauge** - Current memory usage with threshold indicators
3. **System Load Graph** - 1m, 5m, 15m load averages over time
4. **Anomaly Detection Timeline** - Visual timeline of detected anomalies
5. **Node Exporter Health** - Go runtime metrics (goroutines, memory allocation)
6. **Memory Details** - Available, free, and total memory over time
7. **Service Health Status Table** - Real-time health status of all monitored services

---

## Prerequisites

✅ Docker containers running (Prometheus, Grafana, Node Exporter)
✅ Prometheus scraping metrics from node-exporter
✅ Grafana accessible at http://localhost:3000

---

## Installation Steps

### Step 1: Access Grafana

1. Open browser and navigate to: **http://localhost:3000**
2. Login with default credentials:
   - **Username**: `admin`
   - **Password**: `admin`
3. (Optional) Skip password change prompt

### Step 2: Add Prometheus Data Source

1. Click **"Connections"** in the left sidebar (or gear icon)
2. Select **"Data Sources"**
3. Click **"Add data source"**
4. Select **"Prometheus"**
5. Configure:
   - **Name**: `prometheus` (must match dashboard JSON)
   - **URL**: `http://prometheus:9090`
   - **Access**: Server (default)
6. Click **"Save & Test"** - should see green "Data source is working" message

### Step 3: Import Dashboard

1. Click **"Dashboards"** in the left sidebar (four squares icon)
2. Click **"Import"**
3. Click **"Upload JSON file"**
4. Select: `grafana/dashboards/anomaly-detection-dashboard.json`
5. Configure:
   - **UID**: Keep default `phase5-anomaly-detection`
   - **Name**: Phase 5: Anomaly Detection & Service Health
   - **Folder**: (Optional) Create "Phase 5" folder
   - **Prometheus**: Select `prometheus` data source
6. Click **"Import"**

### Step 4: Verify Dashboard

The dashboard should load with 7 panels showing live metrics:
- ✅ CPU and Memory gauges should show current values
- ✅ System load graph should display trends
- ✅ Service health table should show "UP" status for services
- ✅ Dashboard auto-refreshes every 10 seconds

---

## Dashboard Panels Explanation

### 1. CPU Utilization Gauge
**Purpose**: Real-time CPU usage percentage
**Thresholds**:
- Green: 0-50%
- Yellow: 50-80%
- Red: >80%

**Query**:
```promql
100 * (1 - (node_cpu_seconds_total{mode="idle"}[1m] / (node_cpu_seconds_total{mode!="idle"}[1m] + node_cpu_seconds_total{mode="idle"}[1m])))
```

### 2. Memory Utilization Gauge
**Purpose**: Real-time memory usage percentage
**Thresholds**: Same as CPU

**Query**:
```promql
100 * (1 - ((node_memory_MemAvailable_bytes or node_memory_MemFree_bytes) / node_memory_MemTotal_bytes))
```

### 3. System Load Graph
**Purpose**: Track system load over time (1m, 5m, 15m averages)
**Use Case**: Identify load spikes and trends

**Queries**:
- `node_load1` - 1 minute load average
- `node_load5` - 5 minute load average
- `node_load15` - 15 minute load average

### 4. Anomaly Detection Timeline
**Purpose**: Visualize detected anomalies as bars on timeline
**Interpretation**: Red bars indicate anomaly events

**Query** (example):
```promql
rate(node_cpu_seconds_total{mode="idle"}[5m]) < 0.02
```

**Note**: This is a proxy query. For production, you would export custom metrics from the anomaly detection service.

### 5. Node Exporter Health (Go Metrics)
**Purpose**: Monitor node-exporter service health
**Metrics**:
- Go goroutines count
- Memory allocation rate

**Queries**:
- `go_goroutines{job="node-exporter"}`
- `rate(go_memstats_alloc_bytes{job="node-exporter"}[5m])`

### 6. Memory Details
**Purpose**: Detailed memory breakdown over time
**Metrics**:
- Available memory
- Free memory
- Total memory

### 7. Service Health Status Table
**Purpose**: At-a-glance health status of all monitored services
**Display**:
- Green "UP" - Service healthy
- Red "DOWN" - Service unreachable

**Query**:
```promql
up
```

---

## Using the Dashboard

### Real-Time Monitoring

1. **Auto-Refresh**: Dashboard refreshes every 10 seconds automatically
2. **Time Range**: Default last 1 hour, adjustable via top-right time picker
3. **Zoom**: Click and drag on any graph to zoom into specific time range
4. **Legend**: Click series names in legends to show/hide specific metrics

### Detecting Anomalies

When anomaly detection service is running:
1. Monitor **Anomaly Detection Timeline** for red bars
2. Correlate with **CPU/Memory gauges** for resource usage
3. Check **Service Health Status** to identify affected services
4. Review **System Load** for overall system impact

### Common Scenarios

**Scenario 1: High CPU Anomaly**
- CPU Gauge turns red (>80%)
- Anomaly Timeline shows red bar
- System Load spikes
- Action: Check RCA from anomaly detection service logs

**Scenario 2: Service Down**
- Service Health Status shows red "DOWN"
- Missing metrics in graphs
- Action: Check Docker container status

**Scenario 3: Memory Pressure**
- Memory Gauge turns yellow/red
- Available Memory decreases in Memory Details
- Action: Review container resource limits

---

## Customization

### Adding Custom Metrics

To add metrics from anomaly detection service:

1. Export metrics from Python service:
```python
from prometheus_client import Counter, Gauge

anomalies_detected = Counter('anomalies_detected_total', 'Total anomalies detected')
rca_generation_time = Gauge('rca_generation_seconds', 'Time to generate RCA')
```

2. Add panel in Grafana:
   - Click **"Add"** → **"Visualization"**
   - Select **"prometheus"** data source
   - Enter query: `anomalies_detected_total`
   - Configure visualization type and thresholds

### Modifying Thresholds

To adjust alert thresholds:
1. Click panel title → **"Edit"**
2. Navigate to **"Field"** tab
3. Adjust **"Thresholds"** values:
   - Green: Normal range
   - Yellow: Warning
   - Red: Critical
4. Click **"Apply"** and **"Save dashboard"**

### Adding Alerts

To set up Grafana alerts:
1. Edit panel → **"Alert"** tab
2. Click **"Create alert rule from this panel"**
3. Configure:
   - **Condition**: When metric exceeds threshold
   - **Evaluate**: Every 1m for 5m
   - **Contact point**: Email/Slack/webhook
4. Save alert rule

---

## Troubleshooting

### Dashboard Not Loading Data

**Problem**: Panels show "No data"

**Solutions**:
1. Verify Prometheus data source:
   ```bash
   curl http://localhost:9090/-/healthy
   ```
2. Check Prometheus targets:
   - Navigate to http://localhost:9090/targets
   - Ensure node-exporter target shows "UP"
3. Verify query in Prometheus:
   - Go to http://localhost:9090/graph
   - Run query: `up{job="node-exporter"}`
   - Should return results

### Prometheus Data Source Connection Failed

**Problem**: "Data source is not working"

**Solutions**:
1. Check Docker containers:
   ```bash
   docker ps | grep prometheus
   docker ps | grep grafana
   ```
2. Verify Docker network:
   ```bash
   docker network ls
   docker inspect prometheus | grep NetworkMode
   ```
3. Fix connection:
   - If using **host network**: Use `http://localhost:9090`
   - If using **bridge network**: Use `http://prometheus:9090`

### Missing Metrics

**Problem**: Specific metrics not appearing

**Solutions**:
1. Check node-exporter is running:
   ```bash
   curl http://localhost:9100/metrics | grep node_cpu
   ```
2. Verify Prometheus is scraping:
   - Open http://localhost:9090/targets
   - Check scrape status and last scrape time
3. Restart containers if needed:
   ```bash
   docker restart node-exporter prometheus grafana
   ```

### Dashboard Import Fails

**Problem**: JSON import shows errors

**Solutions**:
1. Verify JSON syntax:
   - Open `anomaly-detection-dashboard.json` in editor
   - Check for syntax errors
2. Ensure Prometheus data source exists:
   - Must be named `prometheus` exactly
3. Try manual import:
   - Copy JSON content
   - Paste into Grafana import text box

---

## Performance Considerations

### Data Retention

- **Prometheus**: Default 15 days retention
- **Grafana**: Queries last 1 hour by default
- Adjust in `prometheus.yml`:
  ```yaml
  global:
    retention.time: 30d  # Increase to 30 days
  ```

### Query Performance

For large time ranges:
1. Use **recording rules** in Prometheus for complex queries
2. Increase **scrape interval** if metrics are too frequent
3. Use **downsampling** for historical data

### Auto-Refresh Impact

- Default 10s refresh may increase load
- Adjust refresh rate: Click time picker → **"Refreshing every"**
- For production: Consider 30s-1m refresh

---

## Integration with Anomaly Detection Service

### Future Enhancements

1. **Export Custom Metrics**:
   - Anomalies detected count
   - RCA generation time
   - Detection model confidence scores
   - Service-specific anomaly rates

2. **Alerting Integration**:
   - Grafana alerts → Anomaly detection service
   - Automatic RCA trigger on alert
   - Slack/Email notifications with RCA

3. **Annotations**:
   - Mark anomaly events on timeline
   - Add RCA summary as annotation text
   - Link to detailed RCA logs

---

## Maintenance

### Backup Dashboard

Export dashboard JSON:
1. Open dashboard
2. Click **"Dashboard settings"** (gear icon)
3. Select **"JSON Model"**
4. Copy JSON → Save to file

### Update Dashboard

1. Edit panels in Grafana UI
2. Click **"Save dashboard"** (disk icon)
3. Export updated JSON for version control
4. Commit to git:
   ```bash
   git add grafana/dashboards/anomaly-detection-dashboard.json
   git commit -m "Update Grafana dashboard"
   ```

### Monitor Grafana Health

Check Grafana health:
```bash
curl http://localhost:3000/api/health
```

View Grafana logs:
```bash
docker logs grafana --tail 100
```

---

## Resources

### Prometheus Query Examples

```promql
# CPU usage per core
rate(node_cpu_seconds_total[5m])

# Memory usage percentage
100 * (1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes))

# Disk I/O rate
rate(node_disk_read_bytes_total[5m])

# Network traffic
rate(node_network_receive_bytes_total[5m])
```

### Useful Links

- **Grafana Dashboard**: http://localhost:3000
- **Prometheus**: http://localhost:9090
- **Prometheus Targets**: http://localhost:9090/targets
- **Node Exporter Metrics**: http://localhost:9100/metrics
- **Grafana Docs**: https://grafana.com/docs/

---

## Summary

This dashboard provides:
- ✅ Real-time system metrics visualization
- ✅ Anomaly detection timeline
- ✅ Service health monitoring
- ✅ Customizable thresholds and alerts
- ✅ Integration-ready for anomaly detection service

**Next Steps**:
1. Import dashboard into Grafana
2. Verify all panels loading data
3. Run anomaly detection service alongside dashboard
4. Generate load to see metrics change in real-time
5. Take screenshots for dissertation documentation

---

**Status**: Dashboard ready for deployment
**Last Updated**: July 3, 2026
