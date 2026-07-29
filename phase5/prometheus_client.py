"""
Prometheus Client for Real-Time Metrics Collection
===================================================

This module polls Prometheus for system metrics needed for anomaly detection.

Author: Research Student (BITS Pilani)
Date: July 2, 2026
Phase: 5 - Real-Time Integration
"""

import requests
import time
import logging
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class PrometheusClient:
    """
    Client for polling Prometheus metrics API

    Fetches current metric values for anomaly detection.
    """

    def __init__(self, url: str = "http://localhost:9090", timeout: int = 10):
        """
        Initialize Prometheus client

        Args:
            url: Prometheus server URL
            timeout: Request timeout in seconds
        """
        self.url = url.rstrip('/')
        self.timeout = timeout
        self.api_url = f"{self.url}/api/v1"

        logger.info(f"PrometheusClient initialized: {self.url}")

    def query(self, query_str: str) -> Optional[Dict]:
        """
        Execute instant query

        Args:
            query_str: PromQL query string

        Returns:
            Query result or None if error
        """
        endpoint = f"{self.api_url}/query"
        params = {'query': query_str}

        try:
            response = requests.get(endpoint, params=params, timeout=self.timeout)
            response.raise_for_status()

            data = response.json()

            if data['status'] != 'success':
                logger.error(f"Query failed: {data.get('error', 'unknown error')}")
                return None

            return data['data']

        except requests.exceptions.RequestException as e:
            logger.error(f"Prometheus query error: {e}")
            return None

    def get_metric_value(self, metric_name: str, labels: Dict[str, str] = None) -> Optional[float]:
        """
        Get current value of a specific metric

        Args:
            metric_name: Metric name
            labels: Optional label filters

        Returns:
            Metric value or None if not found
        """
        # Build query with labels
        if labels:
            label_str = ','.join([f'{k}="{v}"' for k, v in labels.items()])
            query_str = f'{metric_name}{{{label_str}}}'
        else:
            query_str = metric_name

        result = self.query(query_str)

        if not result or not result.get('result'):
            logger.warning(f"No data for metric: {query_str}")
            return None

        # Extract value from first result
        try:
            value = float(result['result'][0]['value'][1])
            return value
        except (IndexError, KeyError, ValueError) as e:
            logger.error(f"Error parsing metric value: {e}")
            return None

    def get_current_metrics(self) -> Dict[str, float]:
        """
        Get all metrics needed for anomaly detection

        Returns metrics in format compatible with FeatureEngineer.

        IMPORTANT: Uses rate() for CPU metrics to get current utilization,
        not cumulative values since boot.

        Returns:
            Dictionary of metric_name -> value
        """
        metrics = {}

        # CPU metrics using rate() to get per-second change over 1 minute
        # This gives us actual CPU utilization, not cumulative counters
        cpu_modes = ['user', 'system', 'idle']

        for mode in cpu_modes:
            # Use rate() to convert cumulative counter to per-second usage
            query = f'rate(node_cpu_seconds_total{{cpu="0",mode="{mode}"}}[1m])'
            result = self.query(query)

            if result and result.get('result'):
                try:
                    value = float(result['result'][0]['value'][1])
                    # Store in format expected by FeatureEngineer
                    key = f"node_cpu_seconds_total&cpu=0&mode={mode}"
                    metrics[key] = value
                    logger.debug(f"CPU {mode}: {value:.6f} (rate per second)")
                except (IndexError, KeyError, ValueError) as e:
                    logger.error(f"Error parsing CPU metric: {e}")

        # Memory metrics (no labels)
        memory_metrics = [
            'node_memory_MemTotal_bytes',
            'node_memory_MemAvailable_bytes',
            'node_memory_MemFree_bytes',
        ]

        for metric_name in memory_metrics:
            value = self.get_metric_value(metric_name)
            if value is not None:
                metrics[metric_name] = value

        # Load metrics
        load_metrics = ['node_load1', 'node_load5', 'node_load15']
        for metric_name in load_metrics:
            value = self.get_metric_value(metric_name)
            if value is not None:
                metrics[metric_name] = value

        # Go runtime metrics
        go_metrics = [
            'go_goroutines',
            'go_memstats_alloc_bytes',
            'go_gc_duration_seconds_sum',
        ]

        for metric_name in go_metrics:
            value = self.get_metric_value(metric_name)
            if value is not None:
                metrics[metric_name] = value

        logger.info(f"Collected {len(metrics)} metrics from Prometheus")

        return metrics

    def health_check(self) -> bool:
        """
        Check if Prometheus is reachable

        Returns:
            True if healthy, False otherwise
        """
        try:
            response = requests.get(f"{self.url}/-/healthy", timeout=self.timeout)
            return response.status_code == 200
        except requests.exceptions.RequestException as e:
            logger.error(f"Prometheus health check failed: {e}")
            return False

    def get_targets(self) -> Optional[List[Dict]]:
        """
        Get list of Prometheus targets

        Returns:
            List of target information or None if error
        """
        endpoint = f"{self.api_url}/targets"

        try:
            response = requests.get(endpoint, timeout=self.timeout)
            response.raise_for_status()

            data = response.json()

            if data['status'] != 'success':
                return None

            return data['data']['activeTargets']

        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching targets: {e}")
            return None

    def get_metric_names(self) -> Optional[List[str]]:
        """
        Get list of all available metric names

        Returns:
            List of metric names or None if error
        """
        endpoint = f"{self.api_url}/label/__name__/values"

        try:
            response = requests.get(endpoint, timeout=self.timeout)
            response.raise_for_status()

            data = response.json()

            if data['status'] != 'success':
                return None

            return data['data']

        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching metric names: {e}")
            return None


def main():
    """Test Prometheus client"""
    import logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    print("=" * 70)
    print("Prometheus Client Test")
    print("=" * 70)
    print()

    # Initialize client
    client = PrometheusClient(url="http://localhost:9090")

    # Health check
    print("Step 1: Health Check...")
    healthy = client.health_check()
    if healthy:
        print("  ✓ Prometheus is healthy")
    else:
        print("  ✗ Prometheus is not reachable")
        print("  Make sure Prometheus is running on http://localhost:9090")
        return

    print()

    # Get targets
    print("Step 2: Check Targets...")
    targets = client.get_targets()
    if targets:
        print(f"  ✓ Found {len(targets)} active targets")
        for i, target in enumerate(targets[:3], 1):  # Show first 3
            print(f"    {i}. {target.get('scrapeUrl', 'unknown')}")
    else:
        print("  ⚠ No targets found")

    print()

    # Get available metrics
    print("Step 3: Check Available Metrics...")
    metric_names = client.get_metric_names()
    if metric_names:
        print(f"  ✓ Found {len(metric_names)} metrics")

        # Check for required metrics
        required_metrics = [
            'node_cpu_seconds_total',
            'node_memory_MemTotal_bytes',
            'node_load1',
            'go_goroutines'
        ]

        print("  Checking required metrics:")
        for metric in required_metrics:
            if metric in metric_names:
                print(f"    ✓ {metric}")
            else:
                print(f"    ✗ {metric} (missing)")
    else:
        print("  ⚠ Could not fetch metric names")

    print()

    # Get current metrics
    print("Step 4: Fetch Current Metrics...")
    metrics = client.get_current_metrics()

    if metrics:
        print(f"  ✓ Collected {len(metrics)} metrics")
        print()
        print("  Sample metrics:")

        # CPU
        cpu_user = metrics.get('node_cpu_seconds_total&cpu=0&mode=user')
        if cpu_user:
            print(f"    CPU User: {cpu_user:.2f} seconds")

        # Memory
        mem_total = metrics.get('node_memory_MemTotal_bytes')
        mem_avail = metrics.get('node_memory_MemAvailable_bytes')
        if mem_total and mem_avail:
            mem_util = ((mem_total - mem_avail) / mem_total) * 100
            print(f"    Memory: {mem_util:.2f}% used")

        # Load
        load1 = metrics.get('node_load1')
        if load1:
            print(f"    Load (1m): {load1:.2f}")

        # Go
        goroutines = metrics.get('go_goroutines')
        if goroutines:
            print(f"    Goroutines: {goroutines:.0f}")

    else:
        print("  ✗ Failed to collect metrics")

    print()
    print("=" * 70)
    print("✅ Prometheus Client Test Complete")
    print()

    if not metrics or len(metrics) < 10:
        print("⚠ Warning: Some metrics are missing")
        print("This could mean:")
        print("  1. Prometheus is not scraping node_exporter")
        print("  2. Prometheus is not configured with Go application metrics")
        print("  3. Metric names have changed")
        print()
        print("For anomaly detection, we need at least:")
        print("  - node_cpu_seconds_total (user, system, idle)")
        print("  - node_memory_* (MemTotal, MemAvailable, MemFree)")
        print("  - node_load* (load1, load5, load15)")
        print("  - go_* (goroutines, memstats_alloc_bytes, gc_duration)")


if __name__ == "__main__":
    main()
