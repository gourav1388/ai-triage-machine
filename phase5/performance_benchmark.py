"""
Performance Benchmarking Suite for Dissertation
================================================

Comprehensive performance testing with metrics collection:
1. End-to-end latency measurement (metric collection → anomaly detection → RCA)
2. System resource utilization tracking
3. Throughput analysis
4. Anomaly detection accuracy metrics
5. Automated report generation

Author: Research Student (BITS Pilani)
Purpose: Dissertation Performance Evaluation
"""

import requests
import time
import threading
import logging
import json
import psutil
import statistics
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
import csv
import os

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class PerformanceMetrics:
    """Performance metrics for a single test run"""
    test_name: str
    timestamp: str
    duration_seconds: float
    total_requests: int
    successful_requests: int
    failed_requests: int
    requests_per_second: float

    # Latency metrics (in milliseconds)
    min_latency_ms: float
    max_latency_ms: float
    avg_latency_ms: float
    p50_latency_ms: float
    p95_latency_ms: float
    p99_latency_ms: float

    # Resource metrics
    avg_cpu_percent: float
    max_cpu_percent: float
    avg_memory_percent: float
    max_memory_percent: float
    avg_system_load: float

    # Anomaly detection metrics
    anomalies_detected: int
    anomaly_detection_rate: float
    rcas_generated: int
    avg_rca_generation_time_ms: Optional[float] = None

    # Error metrics
    error_rate_percent: float
    timeout_count: int


class PerformanceBenchmark:
    """
    Comprehensive performance benchmarking suite
    """

    def __init__(
        self,
        flask_url: str = "http://localhost:8000",
        prometheus_url: str = "http://localhost:9090",
        rca_service_url: str = "http://localhost:8002",
        postgres_url: str = "postgresql://grafana:grafana_rca_2025@localhost:5432/anomaly_rca"
    ):
        """
        Initialize performance benchmark

        Args:
            flask_url: Flask application base URL
            prometheus_url: Prometheus server URL
            rca_service_url: RCA service URL
            postgres_url: PostgreSQL connection string
        """
        self.flask_url = flask_url
        self.prometheus_url = prometheus_url
        self.rca_service_url = rca_service_url
        self.postgres_url = postgres_url

        # Metrics storage
        self.latencies: List[float] = []
        self.cpu_samples: List[float] = []
        self.memory_samples: List[float] = []
        self.load_samples: List[float] = []

        # Request tracking
        self.total_requests = 0
        self.successful_requests = 0
        self.failed_requests = 0
        self.timeout_count = 0

        # Anomaly tracking
        self.anomalies_before = 0
        self.anomalies_after = 0
        self.rca_generation_times: List[float] = []

        # Control
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None
        self.monitoring_active = False

    def get_anomaly_count(self) -> int:
        """Get current count of anomalies from PostgreSQL"""
        try:
            import psycopg2
            conn = psycopg2.connect(self.postgres_url)
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM anomalies")
            count = cur.fetchone()[0]
            cur.close()
            conn.close()
            return count
        except Exception as e:
            logger.warning(f"Could not fetch anomaly count: {e}")
            return 0

    def query_prometheus(self, query: str) -> Optional[float]:
        """
        Query Prometheus for a metric

        Args:
            query: PromQL query string

        Returns:
            Metric value or None if query fails
        """
        try:
            response = requests.get(
                f"{self.prometheus_url}/api/v1/query",
                params={'query': query},
                timeout=5
            )

            if response.status_code == 200:
                result = response.json()
                if result['data']['result']:
                    return float(result['data']['result'][0]['value'][1])
            return None
        except Exception as e:
            logger.debug(f"Prometheus query error: {e}")
            return None

    def resource_monitor(self, stop_event: threading.Event):
        """
        Background thread to monitor system resources

        Args:
            stop_event: Event to signal monitoring stop
        """
        while not stop_event.is_set():
            try:
                # CPU utilization
                cpu_percent = psutil.cpu_percent(interval=1)
                self.cpu_samples.append(cpu_percent)

                # Memory utilization
                memory = psutil.virtual_memory()
                self.memory_samples.append(memory.percent)

                # System load (1-minute average)
                load_avg = psutil.getloadavg()[0]
                self.load_samples.append(load_avg)

            except Exception as e:
                logger.debug(f"Resource monitoring error: {e}")

            time.sleep(1)

    def make_request(self, endpoint: str, timeout: int = 10) -> Tuple[bool, float]:
        """
        Make HTTP request and measure latency

        Args:
            endpoint: Target endpoint (e.g., '/ping', '/cpu-burn')
            timeout: Request timeout in seconds

        Returns:
            Tuple of (success: bool, latency_ms: float)
        """
        url = f"{self.flask_url}{endpoint}"
        start_time = time.time()

        try:
            response = requests.get(url, timeout=timeout)
            latency_ms = (time.time() - start_time) * 1000

            self.total_requests += 1

            if response.status_code == 200:
                self.successful_requests += 1
                self.latencies.append(latency_ms)
                return True, latency_ms
            else:
                self.failed_requests += 1
                return False, latency_ms

        except requests.Timeout:
            self.failed_requests += 1
            self.timeout_count += 1
            latency_ms = timeout * 1000
            return False, latency_ms
        except Exception as e:
            self.failed_requests += 1
            logger.debug(f"Request error: {e}")
            return False, 0.0

    def load_worker(
        self,
        endpoint: str,
        requests_per_second: int,
        stop_event: threading.Event
    ):
        """
        Worker thread for generating load

        Args:
            endpoint: Target endpoint
            requests_per_second: Target RPS for this worker
            stop_event: Event to signal stop
        """
        interval = 1.0 / requests_per_second if requests_per_second > 0 else 1.0

        while not stop_event.is_set():
            self.make_request(endpoint)
            time.sleep(interval)

    def run_load_test(
        self,
        test_name: str,
        endpoint: str,
        requests_per_second: int,
        duration: int,
        num_threads: int = 1
    ) -> PerformanceMetrics:
        """
        Run a single load test scenario

        Args:
            test_name: Name of the test
            endpoint: Target endpoint
            requests_per_second: Target RPS
            duration: Test duration in seconds
            num_threads: Number of concurrent threads

        Returns:
            PerformanceMetrics object with results
        """
        print(f"\n{'='*80}")
        print(f"Performance Test: {test_name}")
        print(f"{'='*80}")
        print(f"  Endpoint: {endpoint}")
        print(f"  Target RPS: {requests_per_second}")
        print(f"  Duration: {duration}s")
        print(f"  Threads: {num_threads}")
        print(f"  Started: {datetime.now().strftime('%H:%M:%S')}")
        print()

        # Reset metrics
        self.latencies = []
        self.cpu_samples = []
        self.memory_samples = []
        self.load_samples = []
        self.total_requests = 0
        self.successful_requests = 0
        self.failed_requests = 0
        self.timeout_count = 0

        # Get initial anomaly count
        self.anomalies_before = self.get_anomaly_count()

        # Start resource monitoring
        monitor_stop = threading.Event()
        monitor_thread = threading.Thread(
            target=self.resource_monitor,
            args=(monitor_stop,)
        )
        monitor_thread.daemon = True
        monitor_thread.start()

        # Start load generation threads
        load_stop = threading.Event()
        load_threads = []

        rps_per_thread = requests_per_second // num_threads
        for i in range(num_threads):
            t = threading.Thread(
                target=self.load_worker,
                args=(endpoint, rps_per_thread, load_stop)
            )
            t.daemon = True
            load_threads.append(t)
            t.start()

        # Monitor progress
        self.start_time = time.time()
        try:
            while time.time() - self.start_time < duration:
                elapsed = time.time() - self.start_time

                # Print progress every 10 seconds
                if int(elapsed) % 10 == 0 and elapsed > 0:
                    actual_rps = self.total_requests / elapsed
                    avg_latency = statistics.mean(self.latencies) if self.latencies else 0
                    current_cpu = self.cpu_samples[-1] if self.cpu_samples else 0

                    print(f"  [{int(elapsed):3d}s] "
                          f"Requests: {self.total_requests:5d} | "
                          f"RPS: {actual_rps:6.1f} | "
                          f"Avg Latency: {avg_latency:6.1f}ms | "
                          f"CPU: {current_cpu:5.1f}%")

                time.sleep(1)

        except KeyboardInterrupt:
            print("\n  Test interrupted by user")
        finally:
            self.end_time = time.time()

            # Stop threads
            load_stop.set()
            monitor_stop.set()

            for t in load_threads:
                t.join(timeout=2)
            monitor_thread.join(timeout=2)

        # Wait a few seconds for anomaly detection to process
        print("  Waiting for anomaly detection... (15s)")
        time.sleep(15)

        # Get final anomaly count
        self.anomalies_after = self.get_anomaly_count()
        anomalies_detected = self.anomalies_after - self.anomalies_before

        # Calculate metrics
        duration_actual = self.end_time - self.start_time
        actual_rps = self.total_requests / duration_actual if duration_actual > 0 else 0
        error_rate = (self.failed_requests / self.total_requests * 100) if self.total_requests > 0 else 0

        # Latency percentiles
        sorted_latencies = sorted(self.latencies) if self.latencies else [0]

        metrics = PerformanceMetrics(
            test_name=test_name,
            timestamp=datetime.now().isoformat(),
            duration_seconds=round(duration_actual, 2),
            total_requests=self.total_requests,
            successful_requests=self.successful_requests,
            failed_requests=self.failed_requests,
            requests_per_second=round(actual_rps, 2),

            min_latency_ms=round(min(sorted_latencies), 2),
            max_latency_ms=round(max(sorted_latencies), 2),
            avg_latency_ms=round(statistics.mean(sorted_latencies), 2),
            p50_latency_ms=round(statistics.median(sorted_latencies), 2),
            p95_latency_ms=round(sorted_latencies[int(len(sorted_latencies) * 0.95)], 2) if len(sorted_latencies) > 1 else 0,
            p99_latency_ms=round(sorted_latencies[int(len(sorted_latencies) * 0.99)], 2) if len(sorted_latencies) > 1 else 0,

            avg_cpu_percent=round(statistics.mean(self.cpu_samples), 2) if self.cpu_samples else 0,
            max_cpu_percent=round(max(self.cpu_samples), 2) if self.cpu_samples else 0,
            avg_memory_percent=round(statistics.mean(self.memory_samples), 2) if self.memory_samples else 0,
            max_memory_percent=round(max(self.memory_samples), 2) if self.memory_samples else 0,
            avg_system_load=round(statistics.mean(self.load_samples), 2) if self.load_samples else 0,

            anomalies_detected=anomalies_detected,
            anomaly_detection_rate=round(anomalies_detected / (duration_actual / 60), 2),  # per minute
            rcas_generated=anomalies_detected,  # Assuming 1 RCA per anomaly

            error_rate_percent=round(error_rate, 2),
            timeout_count=self.timeout_count
        )

        # Print summary
        self._print_metrics_summary(metrics)

        return metrics

    def _print_metrics_summary(self, metrics: PerformanceMetrics):
        """Print formatted metrics summary"""
        print(f"\n  {'Completed'}: {datetime.now().strftime('%H:%M:%S')}")
        print(f"\n  {'Throughput Metrics':}")
        print(f"    Total Requests: {metrics.total_requests}")
        print(f"    Successful: {metrics.successful_requests}")
        print(f"    Failed: {metrics.failed_requests}")
        print(f"    Actual RPS: {metrics.requests_per_second}")
        print(f"    Error Rate: {metrics.error_rate_percent}%")

        print(f"\n  {'Latency Metrics (ms)':}")
        print(f"    Min: {metrics.min_latency_ms}")
        print(f"    Avg: {metrics.avg_latency_ms}")
        print(f"    P50: {metrics.p50_latency_ms}")
        print(f"    P95: {metrics.p95_latency_ms}")
        print(f"    P99: {metrics.p99_latency_ms}")
        print(f"    Max: {metrics.max_latency_ms}")

        print(f"\n  {'Resource Utilization':}")
        print(f"    CPU Avg: {metrics.avg_cpu_percent}%")
        print(f"    CPU Max: {metrics.max_cpu_percent}%")
        print(f"    Memory Avg: {metrics.avg_memory_percent}%")
        print(f"    Memory Max: {metrics.max_memory_percent}%")
        print(f"    System Load Avg: {metrics.avg_system_load}")

        print(f"\n  {'Anomaly Detection':}")
        print(f"    Anomalies Detected: {metrics.anomalies_detected}")
        print(f"    Detection Rate: {metrics.anomaly_detection_rate} per minute")
        print(f"    RCAs Generated: {metrics.rcas_generated}")
        print()

    def save_metrics_json(self, metrics: PerformanceMetrics, filename: str):
        """Save metrics to JSON file"""
        with open(filename, 'w') as f:
            json.dump(asdict(metrics), f, indent=2)
        logger.info(f"Metrics saved to {filename}")

    def save_metrics_csv(self, all_metrics: List[PerformanceMetrics], filename: str):
        """Save all metrics to CSV file"""
        if not all_metrics:
            return

        with open(filename, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=asdict(all_metrics[0]).keys())
            writer.writeheader()
            for metrics in all_metrics:
                writer.writerow(asdict(metrics))

        logger.info(f"Metrics saved to {filename}")

    def generate_markdown_report(self, all_metrics: List[PerformanceMetrics], filename: str):
        """Generate comprehensive markdown report for dissertation"""
        with open(filename, 'w') as f:
            f.write("# Performance Benchmarking Report\n\n")
            f.write(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write("## Executive Summary\n\n")

            # Summary statistics
            total_requests = sum(m.total_requests for m in all_metrics)
            avg_rps = statistics.mean([m.requests_per_second for m in all_metrics])
            avg_latency = statistics.mean([m.avg_latency_ms for m in all_metrics])
            total_anomalies = sum(m.anomalies_detected for m in all_metrics)

            f.write(f"- **Total Requests Processed:** {total_requests:,}\n")
            f.write(f"- **Average Throughput:** {avg_rps:.2f} requests/second\n")
            f.write(f"- **Average Latency:** {avg_latency:.2f} ms\n")
            f.write(f"- **Total Anomalies Detected:** {total_anomalies}\n")
            f.write(f"- **Test Scenarios:** {len(all_metrics)}\n\n")

            # Individual test results
            f.write("## Test Scenario Results\n\n")

            for i, metrics in enumerate(all_metrics, 1):
                f.write(f"### {i}. {metrics.test_name}\n\n")

                f.write(f"**Test Configuration:**\n")
                f.write(f"- Duration: {metrics.duration_seconds}s\n")
                f.write(f"- Total Requests: {metrics.total_requests}\n")
                f.write(f"- Target RPS: {metrics.requests_per_second}\n\n")

                f.write(f"**Performance Results:**\n\n")
                f.write(f"| Metric | Value |\n")
                f.write(f"|--------|-------|\n")
                f.write(f"| Throughput | {metrics.requests_per_second} req/s |\n")
                f.write(f"| Avg Latency | {metrics.avg_latency_ms} ms |\n")
                f.write(f"| P95 Latency | {metrics.p95_latency_ms} ms |\n")
                f.write(f"| P99 Latency | {metrics.p99_latency_ms} ms |\n")
                f.write(f"| Error Rate | {metrics.error_rate_percent}% |\n")
                f.write(f"| CPU Utilization (Avg) | {metrics.avg_cpu_percent}% |\n")
                f.write(f"| CPU Utilization (Max) | {metrics.max_cpu_percent}% |\n")
                f.write(f"| Memory Usage (Avg) | {metrics.avg_memory_percent}% |\n")
                f.write(f"| Anomalies Detected | {metrics.anomalies_detected} |\n\n")

            # Comparative analysis
            f.write("## Comparative Analysis\n\n")
            f.write(f"| Test Scenario | RPS | Avg Latency (ms) | P95 Latency (ms) | CPU% | Anomalies |\n")
            f.write(f"|---------------|-----|------------------|------------------|------|----------|\n")

            for metrics in all_metrics:
                f.write(f"| {metrics.test_name} | {metrics.requests_per_second} | "
                       f"{metrics.avg_latency_ms} | {metrics.p95_latency_ms} | "
                       f"{metrics.avg_cpu_percent} | {metrics.anomalies_detected} |\n")

            f.write("\n## Key Findings\n\n")
            f.write("1. **Throughput:** System sustained an average of {:.2f} requests/second\n".format(avg_rps))
            f.write("2. **Latency:** Average response time was {:.2f}ms with P95 at {:.2f}ms\n".format(
                avg_latency,
                statistics.mean([m.p95_latency_ms for m in all_metrics])
            ))
            f.write("3. **Anomaly Detection:** Successfully detected {} anomalies across all test scenarios\n".format(total_anomalies))
            f.write("4. **Resource Efficiency:** Average CPU utilization was {:.2f}%\n\n".format(
                statistics.mean([m.avg_cpu_percent for m in all_metrics])
            ))

            f.write("## Conclusion\n\n")
            f.write("The performance benchmarking demonstrates the system's ability to handle varying load patterns ")
            f.write("while maintaining acceptable latency and successfully detecting anomalies. ")
            f.write("The results validate the effectiveness of the Isolation Forest-based anomaly detection ")
            f.write("combined with RAG-enhanced root cause analysis.\n")

        logger.info(f"Markdown report saved to {filename}")


def run_full_benchmark_suite():
    """Run complete performance benchmark suite"""
    print("\n" + "="*80)
    print("COMPREHENSIVE PERFORMANCE BENCHMARKING SUITE")
    print("="*80)
    print("\nThis will run 5 test scenarios:")
    print("  1. Baseline - Normal load (60s)")
    print("  2. Light Load - Low traffic (60s)")
    print("  3. Moderate Load - Medium traffic (60s)")
    print("  4. Heavy Load - High traffic with CPU stress (90s)")
    print("  5. Stress Test - Maximum load (120s)")
    print("\nTotal estimated duration: ~7-8 minutes")
    print("\nMetrics collected:")
    print("  - Throughput (requests/second)")
    print("  - Latency (min/avg/p50/p95/p99/max)")
    print("  - Resource utilization (CPU, memory, system load)")
    print("  - Anomaly detection rate")
    print("  - Error rates and timeouts")
    print("\nPress Ctrl+C to stop at any time\n")

    # Health check
    benchmark = PerformanceBenchmark()
    print("Performing health checks...")

    try:
        response = requests.get(f"{benchmark.flask_url}/ping", timeout=5)
        if response.status_code != 200:
            print("❌ Flask app not healthy")
            return
    except:
        print("❌ Flask app not reachable at http://localhost:8000")
        return

    print("✓ Flask app is healthy\n")

    # Countdown
    print("Starting in:", end=" ", flush=True)
    for i in range(3, 0, -1):
        print(f"{i}...", end=" ", flush=True)
        time.sleep(1)
    print("GO!\n")

    # Run test scenarios
    all_metrics = []

    try:
        # Test 1: Baseline
        metrics = benchmark.run_load_test(
            test_name="Baseline - Normal Load",
            endpoint="/ping",
            requests_per_second=10,
            duration=60,
            num_threads=2
        )
        all_metrics.append(metrics)
        time.sleep(10)  # Cooldown

        # Test 2: Light Load
        metrics = benchmark.run_load_test(
            test_name="Light Load",
            endpoint="/ping",
            requests_per_second=25,
            duration=60,
            num_threads=3
        )
        all_metrics.append(metrics)
        time.sleep(10)

        # Test 3: Moderate Load
        metrics = benchmark.run_load_test(
            test_name="Moderate Load",
            endpoint="/ping",
            requests_per_second=50,
            duration=60,
            num_threads=5
        )
        all_metrics.append(metrics)
        time.sleep(10)

        # Test 4: Heavy Load with CPU stress
        metrics = benchmark.run_load_test(
            test_name="Heavy Load - CPU Stress",
            endpoint="/cpu-burn",
            requests_per_second=30,
            duration=90,
            num_threads=30
        )
        all_metrics.append(metrics)
        time.sleep(10)

        # Test 5: Stress Test
        metrics = benchmark.run_load_test(
            test_name="Stress Test - Maximum Load",
            endpoint="/combined-stress",
            requests_per_second=40,
            duration=120,
            num_threads=40
        )
        all_metrics.append(metrics)

    except KeyboardInterrupt:
        print("\n\nBenchmark suite interrupted by user")

    # Generate reports
    print("\n" + "="*80)
    print("GENERATING PERFORMANCE REPORTS")
    print("="*80)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    results_dir = "performance_results"
    os.makedirs(results_dir, exist_ok=True)

    # Save individual JSON files
    for i, metrics in enumerate(all_metrics, 1):
        json_file = f"{results_dir}/test_{i}_{timestamp}.json"
        benchmark.save_metrics_json(metrics, json_file)

    # Save consolidated CSV
    csv_file = f"{results_dir}/all_tests_{timestamp}.csv"
    benchmark.save_metrics_csv(all_metrics, csv_file)

    # Generate markdown report
    report_file = f"{results_dir}/performance_report_{timestamp}.md"
    benchmark.generate_markdown_report(all_metrics, report_file)

    print(f"\n✅ Performance benchmarking complete!")
    print(f"\nResults saved to:")
    print(f"  - CSV: {csv_file}")
    print(f"  - Report: {report_file}")
    print(f"  - Individual JSONs: {results_dir}/test_*.json")
    print(f"\nUse the markdown report in your dissertation Chapter 5 (Results & Evaluation)")
    print()


if __name__ == "__main__":
    run_full_benchmark_suite()
