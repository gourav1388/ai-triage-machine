# Dual Detection Strategy - Threshold + ML

## Overview

The anomaly detection service now uses a **dual detection strategy** that combines:
1. **Threshold-based detection** (rule-based, aligns with Grafana)
2. **ML-based detection** (Isolation Forest, detects unusual patterns)

This provides comprehensive anomaly coverage with both simple rules and intelligent pattern recognition.

## Detection Logic

### 1. Threshold-Based Detection (Grafana-aligned)

Detects anomalies when metrics exceed predefined thresholds:

**CPU Thresholds (12-core system adjusted)**:
- **HIGH**: CPU > 35% (= ~420% on 12 cores)
- **CRITICAL**: CPU > 45% (= ~540% on 12 cores)

**Memory Thresholds**:
- **HIGH**: Memory > 75%
- **CRITICAL**: Memory > 90%

**Why this works**: Simple, explainable, and aligns with what operators see in Grafana dashboards.

### 2. ML-Based Detection (Isolation Forest)

Uses the trained Isolation Forest model to detect unusual patterns:
- Detects anomalies that don't follow normal system behavior
- Catches complex anomalies that simple thresholds miss
- Provides anomaly scores for severity assessment

**Why this works**: Catches subtle anomalies, patterns that aren't obvious threshold violations, and adapts to system behavior.

## Combined Approach

```python
# Anomaly detected if EITHER condition is true:
is_anomaly = threshold_anomaly OR ml_anomaly
```

### Detection Scenarios

#### Scenario 1: Dual Detection (Both trigger)
```
🔴 DUAL DETECTION: HIGH: CPU at 38.5% (threshold: 35%) + ML anomaly (score: -0.42)
```
**Interpretation**: High confidence anomaly - both methods agree

#### Scenario 2: Threshold Only
```
🟡 THRESHOLD DETECTION: HIGH: CPU at 38.5% (threshold: 35%)
```
**Interpretation**: Clear threshold violation, even if ML doesn't see it as unusual

#### Scenario 3: ML Only
```
🤖 ML DETECTION: Anomaly score -0.38
```
**Interpretation**: Unusual pattern detected by ML, even though thresholds aren't violated

## Benefits of Dual Detection

### 1. Catches More Anomalies
- **Threshold**: Catches obvious resource exhaustion
- **ML**: Catches subtle behavioral changes

### 2. Reduces False Negatives
- If ML model misses an obvious high CPU event, thresholds catch it
- If thresholds are too strict, ML catches edge cases

### 3. Provides Context
- Threshold detection: Clear, explainable reason ("CPU > 35%")
- ML detection: Behavioral insight ("unusual pattern for this system")

### 4. Aligns with Grafana
- Operators see yellow/red in Grafana when CPU > 35%/45%
- Detection service triggers anomalies at same thresholds
- Consistent experience across tools

## For Dissertation Defense

### What to Say:
> "Our system uses a dual detection strategy. First, we have threshold-based detection that triggers when CPU exceeds 35% - this is what you see turning yellow in Grafana. Second, we use a trained Isolation Forest model that detects unusual patterns even when thresholds aren't violated. The anomaly is flagged if EITHER detector triggers, giving us comprehensive coverage with both simple rules and intelligent pattern recognition."

### Demo Flow:
1. **Show idle state** - Neither detector triggers
2. **Generate load** - Watch CPU gauge turn yellow at 35%
3. **Anomaly detected** - Service logs will show threshold detection
4. **Show RCA** - Generated for the detected anomaly

### Expected Output:
```
[2026-07-04 01:15:23] Check #15... Analyzing...
[2026-07-04 01:15:23] 🟡 THRESHOLD DETECTION: HIGH: CPU at 38.5% (threshold: 35%)
[2026-07-04 01:15:23] 🔴 ANOMALY DETECTED!
[2026-07-04 01:15:23] Generating RCA via Perplexity API...
[2026-07-04 01:15:26] ✅ RCA Generated (2.8s)
```

## Implementation Details

### Code Location
[phase5/anomaly_detection_service.py:174-235](../phase5/anomaly_detection_service.py#L174-L235)

### Key Features
- Extract CPU/Memory from feature vector (indices 12, 13)
- Check thresholds first (fast, O(1))
- Run ML detection second (slightly slower, but still <10ms)
- Combine results with OR logic
- Log detection type for observability

### Thresholds Match Grafana
- CPU Gauge: Yellow at 35%, Red at 45%
- Detection Service: HIGH at 35%, CRITICAL at 45%
- **Perfect alignment** for consistent operator experience

## Testing

### Test Case 1: Normal Load (< 35% CPU)
- **Expected**: No anomaly detected
- **Grafana**: Green gauge
- **Service**: No alert

### Test Case 2: Medium Load (35-45% CPU)
- **Expected**: HIGH anomaly detected (threshold)
- **Grafana**: Yellow gauge
- **Service**: Threshold alert + RCA

### Test Case 3: High Load (> 45% CPU)
- **Expected**: CRITICAL anomaly detected (threshold)
- **Grafana**: Red gauge
- **Service**: Threshold alert + RCA

### Test Case 4: Unusual Pattern (CPU normal but other metrics anomalous)
- **Expected**: Anomaly detected (ML only)
- **Grafana**: May not show red/yellow
- **Service**: ML alert + RCA

## Critical Bug Fix (Dec 4, 2026)

### Problem: Service Was Not Detecting Current CPU Load

**Root Cause**: The Prometheus client was fetching **cumulative CPU seconds** (counters since boot) instead of **rate values** (current utilization).

**Impact**:
```
Docker Desktop shows: 426% / 1200% = 35.5% CPU ✅ CORRECT
Grafana shows:        37% CPU ✅ CORRECT (after 1m window fix)
Detection service:    3-5% CPU ❌ WRONG (lifetime average since boot!)
```

**Fix Applied**: [phase5/prometheus_client.py:103-135](../phase5/prometheus_client.py#L103-L135)

Changed from instant queries to rate queries:
```python
# OLD: Fetched cumulative counters (wrong!)
value = self.get_metric_value('node_cpu_seconds_total', {'cpu': '0', 'mode': 'user'})
# Returns: 237728.94 seconds (total since boot)

# NEW: Use rate() for current utilization (correct!)
query = f'rate(node_cpu_seconds_total{{cpu="0",mode="{mode}"}}[1m])'
# Returns: 0.30 (30% of 1 core utilized in last minute)
```

**Why This Matters**:
- **Cumulative**: On a system running 3 days, total CPU = 259,200 seconds. Even under load, adding 30 seconds/minute gives ~3% change.
- **Rate**: Shows actual usage over last minute: 0.37 = 37% utilized RIGHT NOW ✅

**Verification**:
```
# Service now logs CPU on every check
[12:31:00] INFO - 📊 CPU=37.5%, Memory=42.3%
[12:31:00] INFO - 🟡 THRESHOLD DETECTION: HIGH: CPU at 37.5% (threshold: 35%)
```

### Additional Fixes

1. **Grafana Timeline Query**: Changed from `idle < 0.02` (>98% CPU) to `> 35%` and `> 45%` for HIGH/CRITICAL
2. **Added Logging**: Service now shows `📊 CPU=X%, Memory=Y%` on every check for visibility
3. **DEBUG Logging**: Changed to DEBUG level to see more diagnostic info

## Summary

The dual detection strategy provides:
- ✅ Comprehensive anomaly coverage
- ✅ Alignment with Grafana thresholds
- ✅ Explainable threshold-based alerts
- ✅ Intelligent ML-based pattern detection
- ✅ Reduced false negatives
- ✅ Clear operator feedback
- ✅ **NOW FIXED**: Correct current CPU utilization detection (not lifetime average)

This ensures your dissertation framework is both academically rigorous (ML-based) and practically useful (threshold-based) for real-world operations.
