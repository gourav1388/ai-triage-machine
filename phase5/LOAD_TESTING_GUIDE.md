# Load Testing Guide for Phase 5 Anomaly Detection

## Overview

This guide shows how to generate **extreme CPU load** (90-95% utilization) to reliably trigger anomalies for your dissertation defense demonstration.

**🆕 UPDATED**: Flask app now has CPU-intensive endpoints that generate real CPU load, perfect for demos!

---

## 🔥 Quick Start - For Demo/Defense (RECOMMENDED)

### NEW: Demo-Extreme Mode (Best for Presentations)

This mode generates **90-95% CPU utilization** reliably for 3 minutes - perfect for demonstrating anomaly detection:

```bash
python phase5/load_generator.py --mode demo-extreme --duration 180
```

**What this does:**
- Hits `/cpu-burn` endpoint (30 million CPU-intensive iterations per request)
- 50 concurrent threads sending requests continuously
- Runs for 3 minutes (enough time for multiple anomaly checks)
- **Guaranteed to trigger anomalies and RCA generation**

---

## Prerequisites: Rebuild Flask App

Since we added new CPU-intensive endpoints, you need to rebuild the Flask container:

```bash
# Stop containers
docker-compose down

# Rebuild Flask app with new endpoints
docker-compose build flask-app

# Start all containers
docker-compose up -d

# Verify Flask app is running
docker ps | grep flask-app
curl http://localhost:8000/ping
```

---

## New CPU-Intensive Endpoints

Your Flask app now has 3 new endpoints for demo testing:

### 1. `/cpu-burn` - High CPU Load (90-95%)
```bash
curl http://localhost:8000/cpu-burn
```
- 30 million iterations of CPU-bound computation
- Takes ~1.5 seconds per request
- **Use this for demos**

### 2. `/memory-stress` - Memory Pressure
```bash
curl http://localhost:8000/memory-stress
```
- Allocates ~100MB memory temporarily
- Tests memory utilization tracking

### 3. `/combined-stress` - Maximum Load
```bash
curl http://localhost:8000/combined-stress
```
- CPU + Memory stress combined
- Use for extreme scenarios

---

## Quick Start - Load Modes

### Option 1: Demo-Extreme Mode (NEW - For Presentations) ⭐
```bash
python phase5/load_generator.py --mode demo-extreme --duration 180
```
**Target**: 90-95% CPU | **Duration**: 3 min | **Endpoint**: `/cpu-burn`

### Option 2: Run Full Demo
Runs all 4 load patterns automatically (~5-6 minutes):
```bash
python phase5/load_generator.py --mode demo
```

### Option 3: Run Individual Patterns

**Baseline (Normal Load)**:
```bash
python phase5/load_generator.py --mode baseline
```

**Traffic Spike (CPU-Intensive)** - UPDATED:
```bash
python phase5/load_generator.py --mode spike
```
Now uses `/cpu-burn` endpoint with 50 concurrent threads

**Sustained High Load (CPU+Memory)** - UPDATED:
```bash
python phase5/load_generator.py --mode sustained
```
Now uses `/combined-stress` endpoint for maximum impact

**Burst Pattern**:
```bash
python phase5/load_generator.py --mode burst
```

### Option 4: Custom Load
```bash
python phase5/load_generator.py --mode custom --rps 100 --duration 120 --threads 10
```

---

## Load Patterns Explained

### 1. Baseline (Normal Load)
- **RPS**: 10 requests/second
- **Duration**: 60 seconds
- **Threads**: 2
- **Purpose**: Establish normal behavior
- **Expected**: No anomalies (system idle → normal load)

### 2. Traffic Spike
- **RPS**: 100 requests/second
- **Duration**: 30 seconds
- **Threads**: 10
- **Purpose**: Simulate sudden traffic increase
- **Expected**: 🔴 Anomaly detected (CPU/memory spike)

### 3. Sustained High Load
- **RPS**: 50 requests/second
- **Duration**: 120 seconds
- **Threads**: 5
- **Purpose**: Simulate resource exhaustion
- **Expected**: 🔴 Anomaly detected (sustained high CPU)

### 4. Burst Pattern
- **Pattern**: 30s high (80 RPS), 30s idle (repeat 2x)
- **Duration**: 120 seconds total
- **Purpose**: Simulate intermittent issues
- **Expected**: 🔴 Anomalies during high bursts

---

## Complete Testing Workflow

### Step 1: Start Load Generator (Terminal 1)

```bash
cd c:\Users\Maahi\Documents\BITS_Pilani\Sem4_Dissertion\generative-ai-performance-engineering\generative-ai-performance-engineering-full

conda run -n genai-phase4-clean python phase5/load_generator.py --mode demo
```

**Expected Output**:
```
======================================================================
Phase 5: Load Generator - Anomaly Detection Testing
======================================================================

This will generate 4 load patterns to trigger anomalies:
  1. Baseline (60s) - Normal load
  2. Spike (30s) - Sudden traffic increase
  3. Sustained High (120s) - Resource exhaustion
  4. Burst (120s) - On/off pattern

Total duration: ~5-6 minutes
Press Ctrl+C to stop at any time

Checking Flask app health...
✓ Flask app is healthy

Press Enter to start load generation...
```

### Step 2: Start Anomaly Detection (Terminal 2)

Open a **second terminal** and run:

```bash
cd c:\Users\Maahi\Documents\BITS_Pilani\Sem4_Dissertion\generative-ai-performance-engineering\generative-ai-performance-engineering-full

conda run -n genai-phase4-clean python phase5/anomaly_detection_service.py
```

This will continuously monitor Prometheus and detect anomalies in real-time.

**Expected Output**:
```
======================================================================
Starting Continuous Monitoring
======================================================================

[2026-07-02 23:30:15] Check #1... ✓ Normal
[2026-07-02 23:30:45] Check #2... ✓ Normal
[2026-07-02 23:31:15] Check #3... 🔴 ANOMALY DETECTED!
  ID: realtime_20261202_233115
  Severity: high
  Description: High CPU usage (85.3%)
```

### Step 3: Monitor Metrics (Optional)

Open Prometheus in browser:
```
http://localhost:9090
```

Query examples:
```promql
# CPU usage
rate(node_cpu_seconds_total{mode="user"}[1m])

# Request rate
rate(app_requests_total[1m])

# Memory usage
node_memory_MemAvailable_bytes
```

---

## What to Expect

### During Baseline Load (10 RPS)
```
Load Pattern: BASELINE (Normal Load)
======================================================================
  Target RPS: 10
  Duration: 60 seconds
  Threads: 2

  [ 5s] Requests:    50 | RPS:   10.0 | Success:    50 | Errors:   0
  [10s] Requests:   100 | RPS:   10.0 | Success:   100 | Errors:   0
```

**Anomaly Detection**: ✓ Normal (no anomalies)

### During Spike (100 RPS)
```
Load Pattern: SPIKE (Sudden Traffic Increase)
======================================================================
  Target RPS: 100
  Duration: 30 seconds
  Threads: 10

  [ 5s] Requests:   500 | RPS:  100.0 | Success:   500 | Errors:   0
  [10s] Requests:  1000 | RPS:  100.0 | Success:  1000 | Errors:   0
```

**Anomaly Detection**: 🔴 ANOMALY! High CPU (70-90%)

### During Sustained High (50 RPS)
```
Load Pattern: SUSTAINED HIGH (Resource Exhaustion)
======================================================================
  Target RPS: 50
  Duration: 120 seconds
  Threads: 5

  [ 5s] Requests:   250 | RPS:   50.0 | Success:   250 | Errors:   0
  [60s] Requests:  3000 | RPS:   50.0 | Success:  3000 | Errors:   0
```

**Anomaly Detection**: 🔴 ANOMALY! Sustained high CPU (60-75%)

---

## Metrics Impact

### What Happens During Load:

**CPU Metrics**:
- `node_cpu_seconds_total{mode="user"}` ↑ increases
- `cpu_utilization` goes from 0.3% → 50-90%

**Memory Metrics**:
- `go_memstats_alloc_bytes` ↑ increases
- `memory_utilization` may increase to 15-30%

**Load Metrics**:
- `node_load1` increases from 0.29 → 2-5
- `node_load5` increases gradually

**App Metrics**:
- `app_requests_total` ↑ increases rapidly
- `go_goroutines` may increase

---

## Troubleshooting

### Issue: "Flask app not reachable"
**Solution**:
```bash
# Check if Flask app is running
docker ps | grep flask-app

# Test manually
curl http://localhost:8000/ping
```

### Issue: "Connection refused"
**Solution**: Flask app container may not be started
```bash
cd docker
docker-compose up -d flask-app
```

### Issue: Load generator too slow
**Solution**: Reduce target RPS or threads
```bash
python phase5/load_generator.py --mode custom --rps 20 --duration 60 --threads 2
```

### Issue: No anomalies detected during load
**Possible Reasons**:
1. Load too low (increase RPS)
2. Model threshold too strict (adjust in config.yaml)
3. Metrics not being scraped (check Prometheus targets)

**Debug**:
```bash
# Check Prometheus is scraping Flask app
curl http://localhost:9090/api/v1/targets | grep flask-app

# Check metrics are increasing
curl http://localhost:8000/metrics | grep app_requests_total
```

---

## Expected Anomaly Rate

After running full demo:
- **Baseline**: 0% anomalies (normal load)
- **Spike**: 80-100% anomalies (CPU spike)
- **Sustained**: 50-80% anomalies (high CPU)
- **Burst**: 50% anomalies (during bursts only)

**Overall**: ~30-50% anomaly detection rate across all patterns

---

## Advanced Usage

### Run Load in Background
```bash
# Start load generator in background
conda run -n genai-phase4-clean python phase5/load_generator.py --mode sustained &

# Run anomaly detection
conda run -n genai-phase4-clean python phase5/anomaly_detection_service.py
```

### Monitor with Watch
```bash
# Terminal 1: Load generator
python phase5/load_generator.py --mode sustained

# Terminal 2: Watch Prometheus metrics
watch -n 1 'curl -s http://localhost:9090/api/v1/query?query=rate(app_requests_total[1m])'
```

### Custom Patterns
```python
# Create custom load generator script
from phase5.load_generator import LoadGenerator

gen = LoadGenerator()

# Ramp up pattern
for rps in [10, 20, 50, 100, 200]:
    gen.run_pattern(f"Ramp {rps} RPS", rps, duration=30, num_threads=rps//10)
    time.sleep(10)
```

---

## Next Steps

After successful load testing:

1. ✅ Verify anomalies detected during high load
2. ✅ Confirm normal operation during baseline
3. → Proceed to **Task 3: RAG Integration**
   - Connect detection to RAG pipeline
   - Auto-generate RCA for detected anomalies
   - Test end-to-end workflow

---

---

## 🎓 Demo Execution Guide - For Dissertation Defense

### Step-by-Step Demo (5-7 minutes)

#### 1. Setup (Before Demo) - 2 minutes

```bash
# Terminal 1: Start anomaly detection service
conda activate genai-phase4-clean
cd c:\Users\Maahi\Documents\BITS_Pilani\Sem4_Dissertion\generative-ai-performance-engineering\generative-ai-performance-engineering-full
python phase5/anomaly_detection_service.py
```

```bash
# Terminal 2: Keep ready for load generation (don't run yet)
cd c:\Users\Maahi\Documents\BITS_Pilani\Sem4_Dissertion\generative-ai-performance-engineering\generative-ai-performance-engineering-full
# Ready to run: python phase5/load_generator.py --mode demo-extreme --duration 180
```

```bash
# Browser: Open Grafana dashboard
http://localhost:3000
# Navigate to: Dashboards → Anomaly Detection - Real-Time Monitoring
```

#### 2. Show Idle State (30 seconds)

**Say**: "The system is currently idle and healthy. CPU utilization is around 5%, no anomalies detected."

**Point out in Grafana**:
- CPU Gauge: ~5% (green)
- Memory Gauge: ~12% (green)
- Anomaly Timeline: No data (no anomalies)
- System Load: ~0.5

#### 3. Start Load Generation (1 minute)

**Say**: "I'll now generate extreme CPU load using our CPU-intensive endpoint with 50 concurrent threads."

```bash
# In Terminal 2, run:
python phase5/load_generator.py --mode demo-extreme --duration 180
```

**Terminal output you'll see**:
```
🔥 DEMO MODE - EXTREME CPU LOAD 🔥
Target: 90-95% CPU utilization in Grafana
Endpoint: /cpu-burn (CPU-intensive computation)
Strategy: 50 concurrent threads hitting CPU-heavy endpoint

📊 Watch Grafana Dashboard...
```

#### 4. Watch and Narrate (2-3 minutes)

**As load builds up, point out**:
- "CPU utilization is climbing... 20%... 50%... 80%... reaching 92%"
- "System load average spiking from 0.5 to 6+"
- "Memory also increasing slightly due to request buffering"

**In Terminal 1 (Detection Service)**:
```
[2026-07-03 16:45:15] Check #15... Analyzing...
[2026-07-03 16:45:15] 🔴 ANOMALY DETECTED!
[2026-07-03 16:45:15] Anomaly Score: -0.42
[2026-07-03 16:45:15] CPU Utilization: 92.3%
[2026-07-03 16:45:15] Generating RCA via Perplexity API...
[2026-07-03 16:45:18] ✅ RCA Generated (2.8s)
```

**Say**: "Anomaly detected! The system is now generating a root cause analysis using our RAG pipeline with Perplexity AI."

#### 5. Show RCA Output (1 minute)

**Read key parts of RCA** (appears in Terminal 1):
```
=== ROOT CAUSE ANALYSIS ===

Summary:
The system is experiencing high CPU load (92.3%) with elevated goroutines (245).
This pattern indicates resource exhaustion from traffic spike.

Root Cause:
Traffic spike causing CPU resource exhaustion. System is handling surge in
concurrent requests exceeding available CPU resources.

Evidence:
- CPU at 92.3% (normal: 40-60%)
- Goroutines: 245 (normal: 50-100)
- System load: 6.2 (normal: <2.0)

Immediate Actions:
1. Scale horizontally - add more worker instances
2. Implement rate limiting to protect backend
3. Monitor for auto-recovery when traffic normalizes

Severity: HIGH
Estimated Recovery: 5-10 minutes after traffic normalizes
```

**Say**: "The AI correctly identified this as a traffic spike causing CPU exhaustion and provided specific remediation steps. The entire process - detection, retrieval, and RCA generation - took under 3 seconds."

#### 6. Show Grafana Changes (30 seconds)

**Point out**:
- CPU Gauge: 92% (RED zone)
- Anomaly Timeline: Red bars visible (if load is extreme enough)
- System Load Graph: Spike to 6+
- Node Exporter Health: Increased goroutines

#### 7. Cooldown (Optional - 30 seconds)

**If time permits, let load stop**:
- "As the load stops, notice CPU returns to normal"
- "System self-recovers - no manual intervention needed"
- "Anomaly automatically clears"

### Expected Timeline

```
Time:   0s    30s   60s   90s   120s  150s  180s
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Load:   idle  ████████████████████████  idle
        5%    ← 50% → ← 92% → ← 85% →  10%

Detect: ----  ---- 🚨── 🚨── 🚨── ----  ----
                   ↑
                   RCA generated here
```

### Demo Success Checklist

- ✅ CPU reaches 90-95% in Grafana
- ✅ Anomaly detected in detection service terminal
- ✅ RCA generated with remediation steps
- ✅ Grafana dashboard shows red bars/gauges
- ✅ System recovers after load stops

---

## ⚙️ Tuning CPU Load

If you need different CPU levels during testing:

**Edit `src/api/sample_app.py`, line 37**:

```python
# For 70-80% CPU
N = 20_000_000

# For 90-95% CPU (current default - best for demos)
N = 30_000_000

# For 95-100% CPU (extreme)
N = 50_000_000
```

Then rebuild:
```bash
docker-compose build flask-app && docker-compose up -d flask-app
```

---

## 🎯 Quick Commands Reference

```bash
# Rebuild Flask app (after endpoint changes)
docker-compose build flask-app && docker-compose up -d

# Test CPU-burn endpoint
curl http://localhost:8000/cpu-burn

# Start detection service (Terminal 1)
conda activate genai-phase4-clean
python phase5/anomaly_detection_service.py

# Run demo load (Terminal 2) - USE THIS FOR DEFENSE!
python phase5/load_generator.py --mode demo-extreme --duration 180

# Open Grafana
http://localhost:3000

# Open Prometheus
http://localhost:9090
```

---

## Summary

The load generator creates realistic traffic patterns that:
- ✅ Trigger 90-95% CPU spikes (demo-extreme mode)
- ✅ Cause reliable anomaly detection
- ✅ Generate RCA with remediation steps
- ✅ Demonstrate complete end-to-end pipeline

**For your dissertation defense, use**:
```bash
python phase5/load_generator.py --mode demo-extreme --duration 180
```

This command will generate extreme CPU load, trigger anomalies, and produce RCA output - perfect for demonstrating your framework!
