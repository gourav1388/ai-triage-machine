from flask import Flask, Response
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST
import logging, random, time, os

app = Flask(__name__)
REQUESTS = Counter('app_requests_total', 'Total requests')

os.makedirs('logs', exist_ok=True)
# Configure logging with immediate flush
log_handler = logging.FileHandler('logs/app.log')
log_handler.setFormatter(logging.Formatter('%(asctime)s %(message)s'))
logger = logging.getLogger()
logger.setLevel(logging.INFO)
logger.addHandler(log_handler)

@app.route('/metrics')
def metrics():
    # Return metrics with the proper content type so Prometheus accepts them.
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)

@app.route('/ping')
def ping():
    REQUESTS.inc()
    latency = random.uniform(0.01, 0.5)
    time.sleep(latency)
    logging.info(f"ping latency={latency}")
    return "pong"

@app.route('/cpu-burn')
def cpu_burn():
    """CPU-intensive endpoint for demo - generates high CPU load"""
    REQUESTS.inc()
    # Configurable CPU work - adjusted for high concurrency
    # N = 5M: ~0.3s, light CPU (with high concurrency = high total CPU)
    # N = 10M: ~0.5s, moderate CPU
    # N = 20M: ~1.0s, high CPU
    N = 10_000_000  # Reduced for better concurrency handling
    x = 0
    for i in range(N):
        x += i * i  # CPU-bound computation
    logging.info(f"cpu-burn completed N={N} result={x}")
    return {"result": x, "iterations": N}

@app.route('/memory-stress')
def memory_stress():
    """Memory-intensive endpoint for demo - generates memory pressure"""
    REQUESTS.inc()
    # Allocate ~100MB of memory temporarily
    big_list = [i * i for i in range(5_000_000)]
    total = sum(big_list)
    logging.info(f"memory-stress completed size={len(big_list)} sum={total}")
    return {"sum": total, "size": len(big_list)}

@app.route('/combined-stress')
def combined_stress():
    """Combined CPU + Memory stress for maximum load"""
    REQUESTS.inc()
    # CPU work
    x = 0
    for i in range(20_000_000):
        x += i * i
    # Memory allocation
    big_list = [i * i for i in range(3_000_000)]
    result = sum(big_list) + x
    logging.info(f"combined-stress completed result={result}")
    return {"result": result}

if __name__ == '__main__':
    # Enable threading for handling concurrent requests
    # Without this, Flask dev server processes requests serially
    app.run(host='0.0.0.0', port=8000, threaded=True)
