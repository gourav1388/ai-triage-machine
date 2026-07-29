# ---- Base Python image ----
FROM python:3.10-slim

# ---- Set the working directory ----
WORKDIR /app

# ---- Install system dependencies ----
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# ---- Copy requirements and install ----
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# ---- Copy application code ----
COPY . /app

# ---- Expose Flask port ----
EXPOSE 8000

# ---- Run the sample Flask app with Gunicorn ----
# Use Gunicorn for production-ready concurrent request handling
# --workers 4: Use 4 worker processes
# --threads 8: Each worker can handle 8 threads
# --bind: Listen on all interfaces, port 8000
# --timeout 30: Increase timeout for CPU-intensive endpoints
CMD ["gunicorn", "--workers", "4", "--threads", "8", "--bind", "0.0.0.0:8000", "--timeout", "30", "sample_app:app"]
