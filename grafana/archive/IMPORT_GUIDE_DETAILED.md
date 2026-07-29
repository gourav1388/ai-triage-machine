# Grafana Dashboard Import - Detailed Step-by-Step Guide
**Date**: July 15, 2026
**For**: Phase 5 Anomaly Detection Dashboard

---

## Prerequisites Check ✅

Before starting, verify these URLs work:
- **Grafana**: http://localhost:3000 (should show Grafana login page)
- **Prometheus**: http://localhost:9090 (should show Prometheus UI)

If either doesn't load, check Docker containers are running:
```bash
docker ps | grep -E "grafana|prometheus"
```

---

## Part 1: Access Grafana and Login

### Step 1.1: Open Grafana in Browser
1. Open your web browser (Chrome, Firefox, Edge, etc.)
2. Type in address bar: `http://localhost:3000`
3. Press Enter
4. Wait for Grafana login page to load

**What you should see**:
- Page title: "Welcome to Grafana"
- Two input boxes: "Email or username" and "Password"
- Orange "Log in" button

### Step 1.2: Login to Grafana
1. In the **"Email or username"** field, type: `admin`
2. In the **"Password"** field, type: `admin`
3. Click the orange **"Log in"** button

**What happens next**:
- Grafana may ask you to change the password
- You'll see a popup: "Change Password"
- **You can click "Skip"** at the bottom to skip password change (recommended for development)

### Step 1.3: After Login
You should now see the Grafana home page with:
- Left sidebar with icons (menu, dashboards, explore, etc.)
- Main area showing "Welcome to Grafana" or recent dashboards
- Top-right corner showing your username "admin"

**✅ Checkpoint**: You're now logged into Grafana!

---

## Part 2: Add Prometheus Data Source (If Not Already Added)

### Step 2.1: Check if Prometheus Already Exists
1. Look at the **left sidebar** (vertical menu with icons)
2. Find the **plug icon** (it looks like a connection/plug symbol) or hover over icons to find "Connections"
3. Click on **"Connections"** (or "Data sources" in older versions)

**What you should see**:
- A page titled "Connections" or "Data sources"
- A list showing any existing data sources
- If you see **"prometheus"** in the list → **Skip to Part 3** (data source already exists!)
- If no "prometheus" data source → Continue below

### Step 2.2: Add New Prometheus Data Source
1. Click the blue **"Add new data source"** button (or "Add data source")
2. You'll see a list of data source types

### Step 2.3: Select Prometheus
1. In the search box at top, type: `prometheus`
2. Click on the **"Prometheus"** card/box (has orange Prometheus logo)

### Step 2.4: Configure Prometheus Data Source
You'll see a form with many fields. Fill in ONLY these:

**Name** (at top):
- Type: `prometheus` (all lowercase, no spaces)
- This MUST be exactly "prometheus" for the dashboard to work

**URL** (in "HTTP" section):
- Type: `http://prometheus:9090`
- **Important**: Use `prometheus` not `localhost` (Docker network name)
- If you get connection error later, try: `http://localhost:9090`

**Access** (below URL):
- Should show: "Server (default)"
- Leave it as "Server"

**All other fields**:
- Leave them empty or at default values
- Scroll past sections like "Auth", "Custom HTTP Headers", etc.

### Step 2.5: Test and Save
1. Scroll to the **bottom** of the page
2. Click the blue **"Save & test"** button
3. Wait a few seconds

**What you should see**:
- ✅ Green alert box: "Data source is working"
- If you see red error: Change URL to `http://localhost:9090` and click "Save & test" again

**✅ Checkpoint**: Prometheus data source is now configured!

---

## Part 3: Import the Dashboard

### Step 3.1: Navigate to Dashboard Import
1. Look at the **left sidebar** again
2. Find the icon with **4 small squares** (looks like a grid) - this is "Dashboards"
3. **Hover over** the dashboards icon (don't click yet)
4. A submenu should appear to the right
5. In the submenu, click **"Import"** (or just click the icon if no submenu appears, then find "New" → "Import")

**Alternative path if above doesn't work**:
- Click the **"+"** (plus) icon in the left sidebar
- Then click **"Import dashboard"**

**What you should see**:
- Page titled: "Import dashboard"
- Options: "Import via grafana.com", "Import via panel json", "Upload JSON file"

### Step 3.2: Upload Dashboard JSON File
1. Click the blue button: **"Upload JSON file"**
2. A file browser window opens

### Step 3.3: Select Your Dashboard File
Navigate to your dashboard file:

**Full path**:
```
C:\Users\Maahi\Documents\BITS_Pilani\Sem4_Dissertion\generative-ai-performance-engineering\generative-ai-performance-engineering-full\grafana\dashboards\anomaly-detection-dashboard.json
```

**Step-by-step navigation**:
1. Go to: `C:\Users\Maahi\Documents\`
2. Open folder: `BITS_Pilani`
3. Open folder: `Sem4_Dissertion`
4. Open folder: `generative-ai-performance-engineering`
5. Open folder: `generative-ai-performance-engineering-full`
6. Open folder: `grafana`
7. Open folder: `dashboards`
8. Select file: `anomaly-detection-dashboard.json`
9. Click **"Open"**

**What you should see after selecting**:
- The page updates showing dashboard preview
- Title: "Phase 5: Anomaly Detection & Service Health"
- Some preview panels may show
- A form at the bottom with import options

### Step 3.4: Configure Import Options
You'll see a form with these fields:

**Name** (dashboard name):
- Should show: "Phase 5: Anomaly Detection & Service Health"
- **Leave it as-is**

**Unique identifier (UID)**:
- Should show: `phase5-anomaly-detection`
- **Leave it as-is**

**Folder**:
- Dropdown menu showing "General" or similar
- **You can leave as "General"** OR
- Click dropdown and select "Create new folder"
  - Type: `Phase 5`
  - Click "Create"
  - Select the new "Phase 5" folder

**prometheus - Select a Prometheus data source**:
- This is the MOST IMPORTANT field!
- Click the **dropdown menu**
- You should see: "prometheus" in the list
- **Select "prometheus"** (the one you created in Part 2)

**Important**: If you DON'T see a dropdown for "prometheus", it means:
- The dashboard expects a data source named "prometheus"
- You must have created one in Part 2
- Go back to Part 2 and ensure you named it exactly "prometheus"

### Step 3.5: Complete Import
1. After selecting "prometheus" from dropdown
2. Click the blue **"Import"** button at the bottom
3. Wait 2-5 seconds for dashboard to load

**What you should see**:
- Dashboard loads with 7 panels
- You should immediately see metrics/graphs
- Top-right shows time range "Last 1 hour"
- Auto-refresh icon shows "10s"

**✅ Checkpoint**: Dashboard is now imported!

---

## Part 4: Verify Dashboard is Working

### Step 4.1: Check Panel Layout
You should see **7 panels** arranged like this:

**Top Row (3 panels)**:
1. **Left**: CPU Utilization (Gauge - circular meter)
2. **Center**: Memory Utilization (Gauge - circular meter)
3. **Right**: System Load (Line graph with 3 lines)

**Middle Row (3 panels)**:
4. **Left**: Anomaly Detection Timeline (Bar chart)
5. **Center**: Node Exporter Health (Line graph)
6. **Right**: Memory Details (Line graph)

**Bottom Row (1 panel)**:
7. **Full width**: Service Health Status (Table with rows)

### Step 4.2: Verify Each Panel Shows Data

**Panel 1: CPU Utilization** (top-left)
- Should show a circular gauge
- Shows a percentage (e.g., "2.5%")
- Color should be green (if CPU < 50%)
- If shows "No data": See troubleshooting below

**Panel 2: Memory Utilization** (top-center)
- Should show a circular gauge
- Shows a percentage (e.g., "45.2%")
- Color depends on value (green/yellow/red)
- If shows "No data": See troubleshooting below

**Panel 3: System Load** (top-right)
- Should show 3 colored lines
- Legend shows: load1, load5, load15
- Values should be low (0.05 - 0.5 for idle system)
- If shows "No data": See troubleshooting below

**Panel 4: Anomaly Detection Timeline** (middle-left)
- May show red bars (this is expected - see note below)
- OR may show "No data" (also OK)
- **Note**: This panel uses a proxy metric and may show constant anomalies in idle system

**Panel 5: Node Exporter Health** (middle-center)
- Should show 2 lines
- Legend shows: goroutines, memory allocation
- If shows "No data": See troubleshooting below

**Panel 6: Memory Details** (middle-right)
- Should show 3 lines
- Legend shows: MemAvailable, MemFree, MemTotal
- MemTotal should be flat line (your total RAM)
- If shows "No data": See troubleshooting below

**Panel 7: Service Health Status** (bottom)
- Should show a table with rows
- Expected rows:
  - prometheus (localhost:9090) - Value: 1
  - node_exporter (host-system) - Value: 1
  - flask_app (flask-app:8000) - Value: 1
- All should have Value = 1 (means UP)
- If shows "No data": See troubleshooting below

### Step 4.3: Check Auto-Refresh
1. Look at **top-right corner** of dashboard
2. You should see a circular arrow icon with "10s" next to it
3. This means dashboard refreshes every 10 seconds
4. Watch the gauges - they should update automatically

**To test**: Note the current time (shown in top-right), wait 10 seconds, time should update.

---

## Part 5: Troubleshooting "No Data" Issues

### Issue 1: All Panels Show "No Data"

**Cause**: Prometheus data source not connected

**Fix**:
1. Click the **gear icon** (⚙️) at top of dashboard (dashboard settings)
2. Click **"Data sources"** in the left menu
3. Check if "prometheus" shows next to panels
4. If blank or different name:
   - Go back to Part 2
   - Ensure data source is named exactly "prometheus"
   - Re-import dashboard

**Alternative Fix**:
1. Go to: Connections → Data Sources → prometheus
2. Click **"Save & test"** at bottom
3. Should see green "Data source is working"
4. If error: Change URL to `http://localhost:9090`
5. Save & test again
6. Return to dashboard (Dashboards → Phase 5)

### Issue 2: Some Panels Show Data, Some Don't

**Cause**: Specific metrics missing

**Fix for CPU Panel**:
1. Click **panel title** "CPU Utilization"
2. Click **"Edit"** (pencil icon)
3. You'll see the query at bottom
4. Current query:
   ```
   100 * (1 - (node_cpu_seconds_total{mode="idle"}[1m] / (node_cpu_seconds_total{mode!="idle"}[1m] + node_cpu_seconds_total{mode="idle"}[1m])))
   ```
5. Try this simpler query instead:
   ```
   100 - (avg(rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)
   ```
6. Click **"Apply"** (top-right)
7. Click **"Save dashboard"** (disk icon, top-right)

**Fix for Memory Panel**:
1. Click panel title "Memory Utilization" → Edit
2. Try this simpler query:
   ```
   100 * (1 - (node_memory_MemFree_bytes / node_memory_MemTotal_bytes))
   ```
3. Apply and Save

### Issue 3: Prometheus Data Source Test Fails

**Error**: "HTTP Error Bad Gateway" or "Connection refused"

**Fix Option 1** - Change to localhost:
1. Go to: Connections → Data Sources → prometheus
2. Change URL from `http://prometheus:9090` to `http://localhost:9090`
3. Click "Save & test"
4. Should now work

**Fix Option 2** - Check Docker networking:
1. Open terminal
2. Run:
   ```bash
   docker inspect grafana | findstr NetworkMode
   docker inspect prometheus | findstr NetworkMode
   ```
3. If different networks, both should be in same Docker network
4. Or use localhost URL (Option 1)

### Issue 4: Service Health Table is Empty

**Fix**:
1. Click panel title "Service Health Status" → Edit
2. Check query shows: `up`
3. Click "Query inspector" button
4. If shows no results:
   - Go to: http://localhost:9090/targets (Prometheus targets page)
   - Check if any targets show "UP"
   - If all down, restart containers:
     ```bash
     docker restart prometheus node-exporter flask-app
     ```

---

## Part 6: Test Dashboard with Load

Now let's generate some load to see the dashboard react!

### Step 6.1: Keep Dashboard Open
- Keep your browser open with Grafana dashboard visible
- Position it so you can see the CPU and Memory gauges

### Step 6.2: Open Terminal
1. Open new terminal/command prompt window
2. Navigate to project directory:
   ```bash
   cd C:\Users\Maahi\Documents\BITS_Pilani\Sem4_Dissertion\generative-ai-performance-engineering\generative-ai-performance-engineering-full
   ```

### Step 6.3: Activate Conda Environment
```bash
conda activate genai-phase4-clean
```

### Step 6.4: Run Load Generator
```bash
python phase5/load_generator.py --mode spike
```

**What you should see in terminal**:
- "Starting load generator..."
- "Mode: spike"
- Request logs showing activity

### Step 6.5: Watch Dashboard
Within 10-30 seconds, you should see:
- ✅ **CPU Gauge** increases (may turn yellow/red if high)
- ✅ **System Load graph** shows upward spike
- ✅ **Memory Gauge** may increase slightly
- ✅ Panels refresh automatically every 10 seconds

### Step 6.6: Stop Load Generator
1. Go back to terminal
2. Press **Ctrl+C**
3. Load generator stops

### Step 6.7: Watch Recovery
- CPU should decrease back to low values (green)
- System load should drop
- Dashboard shows recovery in real-time

---

## Part 7: Take Screenshots for Dissertation

Now that dashboard is working, capture screenshots:

### Screenshot 1: Full Dashboard
1. Make sure all 7 panels are visible
2. Press **F11** to go fullscreen (optional)
3. Take screenshot: **Windows Key + Shift + S**
4. Select area covering entire dashboard
5. Save as: `grafana_full_dashboard.png`

### Screenshot 2: CPU/Memory Gauges During Load
1. Run load generator again: `python phase5/load_generator.py --mode spike`
2. Wait for CPU/Memory to increase
3. Take screenshot of just the gauges
4. Save as: `grafana_gauges_under_load.png`

### Screenshot 3: System Load Spike
1. Focus on System Load panel (top-right)
2. Shows spike when load is running
3. Take screenshot
4. Save as: `grafana_system_load_spike.png`

### Screenshot 4: Service Health Table
1. Scroll to bottom panel
2. Shows all services UP (green)
3. Take screenshot
4. Save as: `grafana_service_health.png`

**Save screenshots to**:
```
C:\Users\Maahi\Documents\BITS_Pilani\Sem4_Dissertion\generative-ai-performance-engineering\generative-ai-performance-engineering-full\docs\screenshots\grafana\
```

---

## Summary Checklist

Before proceeding to commit:

- [ ] Grafana accessible at http://localhost:3000
- [ ] Logged in with admin/admin
- [ ] Prometheus data source added and tested (green success)
- [ ] Dashboard imported successfully
- [ ] All 7 panels visible
- [ ] CPU Gauge shows data
- [ ] Memory Gauge shows data
- [ ] System Load shows 3 lines
- [ ] Service Health table shows UP services
- [ ] Auto-refresh working (10 seconds)
- [ ] Load test completed (saw metrics change)
- [ ] Screenshots captured
- [ ] Ready to commit!

---

## Quick Reference Commands

```bash
# Check Docker containers
docker ps | grep -E "grafana|prometheus|node-exporter"

# Test Prometheus
curl http://localhost:9090/-/healthy

# Test Grafana
curl http://localhost:3000/api/health

# Run load test
conda activate genai-phase4-clean
python phase5/load_generator.py --mode spike

# Check Prometheus targets
# Open in browser: http://localhost:9090/targets
```

---

## Need More Help?

If you're still stuck, please provide:
1. Screenshot of the error/issue you're seeing
2. Which step you're stuck on (e.g., "Step 3.4 - no dropdown for prometheus")
3. Output of: `docker ps | grep grafana`
4. Output of: `curl http://localhost:9090/api/v1/targets`

I can provide more specific guidance based on what you're seeing!

---

**Status**: Ready to import! 🚀
**Last Updated**: July 3, 2026
