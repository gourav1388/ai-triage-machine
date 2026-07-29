# Setup Node Exporter for Phase 5 Real-Time Monitoring

## Overview
Node Exporter provides system-level metrics (CPU, memory, load) required for anomaly detection.

## Changes Made

### 1. Updated docker-compose.yml
Added node-exporter service:
```yaml
node-exporter:
  image: prom/node-exporter:latest
  container_name: node-exporter
  command:
    - '--path.rootfs=/host'
  ports:
    - "9100:9100"
  volumes:
    - /:/host:ro,rslave
  restart: unless-stopped
```

### 2. Updated prometheus.yml
Added scrape config for node_exporter:
```yaml
- job_name: 'node_exporter'
  static_configs:
    - targets: ['node-exporter:9100']
      labels:
        instance: 'host-system'
```

## Setup Steps

### Step 1: Stop Current Stack
```bash
cd docker
docker-compose down
```

### Step 2: Start with Node Exporter
```bash
docker-compose up -d
```

### Step 3: Verify Services
```bash
docker ps
```

You should see:
- prometheus
- grafana
- loki
- promtail
- flask-app
- fastapi-backend
- **node-exporter** (NEW)

### Step 4: Verify Metrics
```bash
# Check node_exporter directly
curl http://localhost:9100/metrics | grep node_cpu

# Check Prometheus targets
# Open http://localhost:9090/targets in browser
# You should see "node_exporter" target as UP
```

### Step 5: Test Prometheus Client
```bash
conda run -n genai-phase4-clean python phase5/prometheus_client.py
```

Expected output:
```
✓ node_cpu_seconds_total (found)
✓ node_memory_MemTotal_bytes (found)
✓ node_load1 (found)
✓ go_goroutines (found)
```

### Step 6: Run Anomaly Detection Service
```bash
conda run -n genai-phase4-clean python phase5/anomaly_detection_service.py
```

## Required Metrics

The anomaly detection service needs these 14 metrics:

**CPU Metrics (3):**
- node_cpu_seconds_total{cpu="0",mode="user"}
- node_cpu_seconds_total{cpu="0",mode="system"}
- node_cpu_seconds_total{cpu="0",mode="idle"}

**Memory Metrics (3):**
- node_memory_MemTotal_bytes
- node_memory_MemAvailable_bytes
- node_memory_MemFree_bytes

**Load Metrics (3):**
- node_load1
- node_load5
- node_load15

**Go Runtime Metrics (3):**
- go_goroutines
- go_memstats_alloc_bytes
- go_gc_duration_seconds_sum

**Derived Metrics (2):**
- cpu_utilization (calculated)
- memory_utilization (calculated)

## Troubleshooting

### Issue: Node exporter not starting
**Solution:** Check Docker logs:
```bash
docker logs node-exporter
```

### Issue: Metrics not appearing in Prometheus
**Solution:** Check Prometheus configuration reload:
```bash
docker restart prometheus
```
Wait 30 seconds, then check: http://localhost:9090/targets

### Issue: Permission denied on Windows
**Solution:** Node exporter needs access to host filesystem. On Windows with Docker Desktop:
1. Ensure Docker Desktop is running with admin privileges
2. The `/:/host:ro,rslave` mount may not work perfectly on Windows
3. Alternative: node_exporter will still provide many metrics without full host access

## Verification Checklist

- [ ] Node exporter container running
- [ ] Prometheus scraping node_exporter (check /targets)
- [ ] node_cpu_seconds_total available
- [ ] node_memory_* metrics available
- [ ] node_load* metrics available
- [ ] Prometheus client test passes
- [ ] Anomaly detection service initializes successfully

## Next Steps

Once node_exporter is running:
1. Test prometheus_client.py (should show all metrics available)
2. Run anomaly_detection_service.py (10 iteration demo)
3. Verify anomaly detection working in real-time
4. Proceed to Task 3: RAG Integration
