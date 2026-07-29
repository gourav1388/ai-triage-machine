# Grafana Annotation Troubleshooting Guide

## Problem: Annotations show orange lines but no text on hover

**Symptom:** Orange vertical lines appear on timeline, but hovering only shows "Add tag" instead of RCA details.

---

## Solution: Update Annotation Query

The issue is with how the annotation query is configured. Follow these steps:

### Step 1: Test Annotation Data

First, verify annotation data exists:

```bash
python -m phase5.test_annotations
```

This will show you:
- ✓ How many annotations exist
- ✓ What data format they're in
- ✓ The correct query to use

### Step 2: Fix Annotation Configuration

1. **Open Dashboard Settings**
   - Click ⚙️ (gear icon) at top right
   - Select "Annotations"

2. **Find your annotation** (probably called "RCA Tooltips" or similar)

3. **Edit the Query**

   **IMPORTANT:** The query format matters! Use this exact format:

   ```sql
   SELECT
     time AS time,
     text AS text,
     title
   FROM grafana_annotations
   WHERE time >= $__from AND time <= $__to
   ORDER BY time DESC
   ```

   **Key points:**
   - Must use `AS time` and `AS text` explicitly
   - Column names must match exactly
   - Use `$__from` and `$__to` (Grafana variables for time range)

4. **Configure Field Mapping**

   Scroll down in the annotation query editor to find field mapping section:

   **If you see dropdown menus:**
   - Time field: Select `time`
   - Text field: Select `text`
   - Title field: Select `title`
   - Tags field: Select `tags`

   **If you see text inputs:**
   - Time column: `time`
   - Text column: `text`
   - Title column: `title`
   - Tags column: `tags`

5. **Set Annotation Color**
   - Color: `#FF7043` (orange) or `#F2495C` (red)

6. **Enable and Show**
   - ✅ Enabled: ON
   - ❌ Hidden: OFF (unchecked)

7. **Save**
   - Click "Update" or "Save"
   - Go back to dashboard
   - Save dashboard

---

## Alternative: Use Simple Query Format

If the above doesn't work, try this simpler format:

```sql
SELECT
  time,
  text,
  title,
  tags
FROM grafana_annotations
WHERE
  time BETWEEN $__from AND $__to
ORDER BY time DESC
```

Then in Grafana's annotation settings, manually specify:
- Time column: `time`
- Text column: `text`

---

## Verify It Works

### Test 1: Check Annotation Count

Open browser console (F12) → Network tab → Filter for "annotations"

You should see a request to:
```
/api/datasources/proxy/{uid}/query
```

Response should show annotation data with `time`, `text`, `title` fields.

### Test 2: Hover Over Timeline

1. Find an orange vertical line on your CPU timeline
2. Hover your mouse over it
3. You should see a tooltip with:
   - **Title:** "Anomaly: realtime_20260706_..."
   - **Text:** RCA summary (e.g., "High CPU usage detected on node-exporter...")

**If you still see "Add tag":**
- The `text` field is not being read correctly
- Check the query mapping again

---

## Common Issues

### Issue 1: "No annotations found"

**Cause:** No RCAs have been generated yet.

**Solution:**
```bash
# Terminal 1
python -m phase5.anomaly_detection_service

# Terminal 2
python -m phase5.load_generator
```

Wait for anomalies to be detected. Look for this in terminal:
```
✓ Saved RCA for realtime_20261206_143045 to database (Grafana annotation created)
```

### Issue 2: Annotations appear at wrong time

**Cause:** Time format mismatch.

**Check time format:**
```bash
docker exec -it postgres-rca psql -U grafana -d anomaly_rca -c "SELECT time, created_at FROM grafana_annotations LIMIT 1;"
```

Time should be a **big number** (Unix milliseconds), like: `1733493620000`

If it's a small number or a timestamp string, the schema is wrong.

### Issue 3: Text shows as `[object Object]`

**Cause:** Text field contains JSON instead of string.

**Fix:** Check your RCA storage service is saving `rca_summary` as text, not JSON.

### Issue 4: Annotations only show on some panels

**Cause:** Annotations are dashboard-level, not panel-level.

**Solution:**
1. Go to dashboard settings → Annotations
2. Make sure annotation is not scoped to specific panel
3. It should apply to all time-series panels

---

## Debug: Raw Annotation Data

Check what's in the database:

```bash
docker exec -it postgres-rca psql -U grafana -d anomaly_rca -c "
  SELECT
    time,
    title,
    LEFT(text, 50) AS text_preview,
    tags,
    created_at
  FROM grafana_annotations
  ORDER BY created_at DESC
  LIMIT 5;
"
```

**Expected output:**
```
     time      |           title            |            text_preview             |      tags       |      created_at
---------------+----------------------------+-------------------------------------+-----------------+----------------------
 1733493620000 | Anomaly: realtime_...      | High CPU usage detected on node-... | {perplexity,...}| 2026-07-06 14:10:20
```

---

## Alternative Annotation Methods

### Method 1: Use Table Join Query

Instead of querying `grafana_annotations` directly, join with anomalies:

```sql
SELECT
  EXTRACT(EPOCH FROM a.detected_at) * 1000 AS time,
  r.rca_summary AS text,
  a.anomaly_id AS title,
  ARRAY[a.severity, r.generated_by] AS tags
FROM anomalies a
JOIN rca_analyses r ON a.id = r.anomaly_id
WHERE a.detected_at >= TO_TIMESTAMP($__from / 1000)
  AND a.detected_at <= TO_TIMESTAMP($__to / 1000)
ORDER BY a.detected_at DESC
```

### Method 2: Use RCA API Endpoint

Instead of PostgreSQL datasource, use JSON API datasource:

1. Add new datasource: **JSON API**
2. URL: `http://localhost:8002/api/annotations?from=$__from&to=$__to`
3. In annotation settings, select this datasource

---

## Expected Result

Once working correctly, you should see:

**On timeline:**
- Orange vertical line at anomaly timestamp

**On hover:**
```
┌─────────────────────────────────────────────┐
│ Anomaly: realtime_20261206_140927           │
│                                             │
│ High CPU usage detected on node-exporter.  │
│ Load average spiked to 4.2 (1-min). CPU    │
│ utilization reached 43.1%. Likely caused   │
│ by background processes or system updates. │
│                                             │
│ Tags: perplexity, anomaly                  │
└─────────────────────────────────────────────┘
```

---

## Quick Fix Checklist

- [ ] Ran `python -m phase5.test_annotations` to verify data exists
- [ ] Used `SELECT time AS time, text AS text, title FROM ...` format
- [ ] Set Time column = `time`, Text column = `text`
- [ ] Enabled annotation (not hidden)
- [ ] Set annotation color (orange/red)
- [ ] Time range includes annotation timestamps
- [ ] Saved dashboard after changes
- [ ] Refreshed browser (Ctrl+F5)

---

## Still Not Working?

**Screenshot what you see:**
1. Annotation configuration (query + settings)
2. Browser console network tab (annotation request/response)
3. What the hover tooltip shows

**Then check:**
```bash
# 1. Verify annotations exist
python -m phase5.test_annotations

# 2. Check database directly
docker exec -it postgres-rca psql -U grafana -d anomaly_rca -c "SELECT COUNT(*) FROM grafana_annotations;"

# 3. Test API endpoint
curl "http://localhost:8002/api/annotations?from=$(date -d '1 day ago' +%s)000&to=$(date +%s)000"
```

---

**Author:** Research Student, BITS Pilani
**Date:** July 6, 2026
**Phase:** 5 - Grafana Integration
