# Grafana RCA Panels Setup Guide

## Overview
This guide walks through adding RCA visualization panels to your Grafana dashboard.

**What you'll add:**
1. PostgreSQL datasource for RCA database
2. Table panel showing recent RCA history
3. Annotations for timeline hover tooltips

---

## Part 1: Add PostgreSQL Datasource

### Step-by-Step:

1. **Open Grafana**
   - URL: http://localhost:3000
   - Login: `admin` / `admin`

2. **Navigate to Data Sources**
   - Left sidebar → ⚙️ **Configuration** → **Data sources**
   - Click **Add data source**

3. **Select PostgreSQL**
   - Search for "PostgreSQL"
   - Click on **PostgreSQL**

4. **Configure Connection**
   ```
   Name: RCA Database

   PostgreSQL Connection:
   - Host: postgres:5432
   - Database: anomaly_rca
   - User: grafana
   - Password: grafana_rca_2025
   - TLS/SSL Mode: disable

   PostgreSQL details:
   - Version: 15
   - TimescaleDB: OFF
   ```

5. **Save & Test**
   - Scroll to bottom
   - Click **Save & test**
   - Should see: ✅ "Database Connection OK"

---

## Part 2: Add RCA History Table Panel

### Option A: Add via UI (Recommended for Learning)

1. **Open Your Dashboard**
   - Go to your "Anomaly Detection" dashboard
   - Click **Add panel** (top right)
   - Select **Add a new panel**

2. **Configure Data Source**
   - At top, change datasource to **RCA Database** (PostgreSQL)

3. **Write SQL Query**
   - Switch to **Code** mode
   - Paste this query:

```sql
SELECT
  detected_at AS time,
  anomaly_id,
  service_name,
  severity,
  cpu_utilization,
  memory_utilization,
  rca_summary,
  rca_text AS "Full RCA"
FROM anomalies_with_rca
WHERE detected_at >= NOW() - INTERVAL '24 hours'
ORDER BY detected_at DESC
LIMIT 50
```

**Note:** Adding `rca_text` column allows viewing full RCA details (see Part 4 below for how to display it).

4. **Configure Visualization**
   - On the right panel:
     - **Visualization type:** Table
   - **Panel options:**
     - Title: `Recent RCA Analyses (Last 24 Hours)`
     - Description: `AI-generated root cause analyses for detected anomalies`

5. **Format Columns**
   - Click on column headers to configure:
     - `time`: Format as `YYYY-MM-DD HH:mm:ss`
     - `anomaly_id`: Link (optional)
     - `severity`: Add color mapping:
       - `critical` → Red background
       - `high` → Orange background
       - `medium` → Yellow background
       - `low` → Green background
     - `cpu_utilization`: Display as `42.5%` (add % suffix)
     - `memory_utilization`: Display as `12.3%` (add % suffix)
     - `rca_summary`: Text wrap enabled

6. **Set Panel Size & Position**
   - Panel settings (top right):
     - Width: 24 (full width)
     - Height: 8-10 rows
   - Position below your existing panels

7. **Save**
   - Click **Apply** (top right)
   - Click **Save dashboard** (disk icon)
   - Add note: "Added RCA history table"

### Option B: Import JSON (Quick Setup)

If you prefer to import the panel configuration:

1. **Get Panel JSON** (see below in "Panel JSON Configuration" section)
2. **Edit Dashboard JSON**
   - Dashboard settings → JSON Model
   - Copy panel JSON into `panels` array
   - Save

---

## Part 3: Add Grafana Annotations

Annotations show RCA summaries when you hover over the timeline.

### Step-by-Step:

1. **Open Dashboard Settings**
   - Click ⚙️ (gear icon) at top of dashboard
   - Select **Annotations**

2. **Add New Annotation**
   - Click **Add annotation query**

3. **Configure Annotation**
   ```
   Name: RCA Annotations

   Data source: RCA Database (PostgreSQL)

   Enable: ✅ ON
   Hidden: ❌ OFF (show by default)

   Color: Orange (#FF7F00) or Red (#DC382D)

   Query:
   ```

   ```sql
   SELECT
     time,
     title,
     text,
     tags
   FROM grafana_annotations
   WHERE time >= $__from AND time <= $__to
   ORDER BY time DESC
   ```

4. **Map Columns**
   - Time column: `time`
   - Text column: `text`
   - Title column: `title`
   - Tags column: `tags`

5. **Save**
   - Click **Update** (in annotation settings)
   - Click **Save dashboard**

---

## Part 4: Verify Everything Works

### Test RCA Table:

1. Open your dashboard
2. You should see the **Recent RCA Analyses** table
3. It should show:
   - The test anomaly you created earlier
   - Columns: time, anomaly_id, service, severity, CPU, Memory, RCA summary
   - Severity should be color-coded

### Test Annotations:

1. Hover over the **CPU Utilization timeline** (time-series graph)
2. At times when anomalies were detected, you should see:
   - **Orange/Red marker** on the timeline
   - **Popup tooltip** showing RCA summary when you hover
   - Example: "High CPU on test-service due to test workload"

### Troubleshooting:

**If table is empty:**
- Check datasource connection: **Save & test** again
- Verify data exists: Run query in Grafana's **Explore** tab
- Check time range: Extend to "Last 7 days" if needed

**If annotations don't show:**
- Check annotation is enabled (✅ in settings)
- Verify query syntax in annotation settings
- Check `$__from` and `$__to` variables are used correctly
- Ensure timestamp column is BIGINT (milliseconds)

---

## Panel JSON Configuration (Optional)

### RCA History Table Panel JSON:

```json
{
  "datasource": {
    "type": "postgres",
    "uid": "RCA_Database"
  },
  "fieldConfig": {
    "defaults": {
      "custom": {
        "align": "auto",
        "displayMode": "auto",
        "inspect": false
      },
      "mappings": [],
      "thresholds": {
        "mode": "absolute",
        "steps": [
          {
            "color": "green",
            "value": null
          }
        ]
      }
    },
    "overrides": [
      {
        "matcher": {
          "id": "byName",
          "options": "severity"
        },
        "properties": [
          {
            "id": "mappings",
            "value": [
              {
                "options": {
                  "critical": {
                    "color": "dark-red",
                    "index": 0
                  }
                },
                "type": "value"
              },
              {
                "options": {
                  "high": {
                    "color": "dark-orange",
                    "index": 1
                  }
                },
                "type": "value"
              },
              {
                "options": {
                  "medium": {
                    "color": "dark-yellow",
                    "index": 2
                  }
                },
                "type": "value"
              },
              {
                "options": {
                  "low": {
                    "color": "dark-green",
                    "index": 3
                  }
                },
                "type": "value"
              }
            ]
          },
          {
            "id": "custom.displayMode",
            "value": "color-background"
          }
        ]
      },
      {
        "matcher": {
          "id": "byName",
          "options": "cpu_utilization"
        },
        "properties": [
          {
            "id": "unit",
            "value": "percent"
          }
        ]
      },
      {
        "matcher": {
          "id": "byName",
          "options": "memory_utilization"
        },
        "properties": [
          {
            "id": "unit",
            "value": "percent"
          }
        ]
      }
    ]
  },
  "gridPos": {
    "h": 10,
    "w": 24,
    "x": 0,
    "y": 20
  },
  "id": 10,
  "options": {
    "footer": {
      "fields": "",
      "reducer": [
        "sum"
      ],
      "show": false
    },
    "showHeader": true,
    "sortBy": [
      {
        "desc": true,
        "displayName": "time"
      }
    ]
  },
  "pluginVersion": "9.5.3",
  "targets": [
    {
      "datasource": {
        "type": "postgres",
        "uid": "RCA_Database"
      },
      "editorMode": "code",
      "format": "table",
      "rawQuery": true,
      "rawSql": "SELECT\n  detected_at AS time,\n  anomaly_id,\n  service_name,\n  severity,\n  cpu_utilization,\n  memory_utilization,\n  rca_summary\nFROM anomalies_with_rca\nWHERE detected_at >= NOW() - INTERVAL '24 hours'\nORDER BY detected_at DESC\nLIMIT 50",
      "refId": "A",
      "sql": {
        "columns": [
          {
            "parameters": [],
            "type": "function"
          }
        ],
        "groupBy": [
          {
            "property": {
              "type": "string"
            },
            "type": "groupBy"
          }
        ],
        "limit": 50
      }
    }
  ],
  "title": "Recent RCA Analyses (Last 24 Hours)",
  "type": "table"
}
```

---

## Part 4: View Full RCA Text (Not Just Summary)

The `rca_summary` column only shows the first 200 characters. Here's how to see the full RCA text:

### Method 1: Add Full RCA Column (Easiest)

The query already includes `rca_text AS "Full RCA"` column.

**Configure the column:**
1. Edit table panel
2. **Overrides** → Add field override
3. **Match field by name:** `Full RCA`
4. **Add override properties:**
   - **Width:** 600 (or adjust to screen)
   - **Cell display mode:** Color text or Auto
   - **Custom display:** Text (multiline) if available
   - **Text wrapping:** Enabled

**Result:** The Full RCA column will show complete RCA text inline.

### Method 2: Enable Row Expansion

Allow users to click a "+" icon to expand each row:

1. Edit table panel
2. **Table options** → Enable "**Show table footer**"
3. Unfortunately, Grafana 9.5.3 doesn't have built-in row expansion

**Alternative:** Use wider Full RCA column with text wrapping.

### Method 3: Tooltip on Hover

Make the RCA summary show full text on hover:

1. Edit table panel
2. **Overrides** → Match field: `rca_summary`
3. **Add override:** Custom cell renderer
   - Unfortunately, custom tooltips require Grafana plugins

**Workaround:** Just use the Full RCA column from Method 1.

### Method 4: Click to View in New Tab (Best UX)

Make the anomaly_id clickable to view full RCA in a dedicated page:

**Coming in Natural Language Query Interface!** We'll build a web UI where you can:
- Click anomaly ID to see formatted RCA
- Search RCAs by natural language
- Better readability than table view

---

## What's Next?

After completing these steps, you'll have:
- ✅ RCA data visible in Grafana table
- ✅ Full RCA text in "Full RCA" column
- ✅ Hover tooltips on timeline showing RCA summaries
- ✅ Color-coded severity levels
- ✅ Full historical RCA tracking

**Next Phase:** Natural Language Query Interface (chat UI)

---

## Quick Reference Commands

**Check if data exists in database:**
```bash
docker exec -it postgres-rca psql -U grafana -d anomaly_rca -c "SELECT COUNT(*) FROM anomalies;"
```

**View recent anomalies:**
```bash
docker exec -it postgres-rca psql -U grafana -d anomaly_rca -c "SELECT anomaly_id, severity, detected_at FROM anomalies ORDER BY detected_at DESC LIMIT 5;"
```

**Test RCA API:**
```powershell
Invoke-RestMethod -Uri "http://localhost:8002/api/anomalies?limit=5" -Method GET | ConvertTo-Json -Depth 5
```
