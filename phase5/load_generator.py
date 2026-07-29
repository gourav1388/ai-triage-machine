"""
Load Generator for Phase 5 Anomaly Detection Testing
=====================================================

Generates various load patterns to trigger anomalies:
1. Normal load (baseline)
2. Traffic spike (sudden increase)
3. Sustained high load (resource exhaustion)
4. Memory leak simulation

Author: Research Student (BITS Pilani)
Date: July 2, 2026
Phase: 5 - Real-Time Integration
"""

import requests
import time
import threading
import logging
from datetime import datetime
from typing import Optional
import sys

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class LoadGenerator:
    """
    Generate various load patterns on Flask app
    """

    def __init__(
        self,
        target_url: str = "http://localhost:8000/ping",
        duration: int = 60
    ):
        """
        Initialize load generator

        Args:
            target_url: Target endpoint URL
            duration: Duration in seconds for each pattern
        """
        self.target_url = target_url
        self.duration = duration
        self.stats = {
            'total_requests': 0,
            'success': 0,
            'errors': 0,
            'start_time': None,
        }
        self.running = False

    def make_request(self) -> bool:
        """
        Make single HTTP request

        Returns:
            True if successful, False otherwise
        """
        try:
            # Increased timeout for CPU-intensive endpoints (cpu-burn takes ~1.5s)
            timeout = 10 if 'cpu-burn' in self.target_url or 'stress' in self.target_url else 5
            response = requests.get(self.target_url, timeout=timeout)
            self.stats['total_requests'] += 1

            if response.status_code == 200:
                self.stats['success'] += 1
                return True
            else:
                self.stats['errors'] += 1
                return False

        except Exception as e:
            self.stats['errors'] += 1
            logger.debug(f"Request error: {e}")
            return False

    def worker(self, requests_per_second: int, stop_event: threading.Event):
        """
        Worker thread that sends requests at specified rate

        Args:
            requests_per_second: Target request rate
            stop_event: Event to signal stop
        """
        interval = 1.0 / requests_per_second if requests_per_second > 0 else 1.0

        while not stop_event.is_set():
            self.make_request()
            time.sleep(interval)

    def run_pattern(
        self,
        name: str,
        requests_per_second: int,
        duration: Optional[int] = None,
        num_threads: int = 1
    ):
        """
        Run load pattern

        Args:
            name: Pattern name
            requests_per_second: Target RPS
            duration: Duration in seconds (default: self.duration)
            num_threads: Number of concurrent threads
        """
        if duration is None:
            duration = self.duration

        print("\n" + "=" * 70)
        print(f"Load Pattern: {name}")
        print("=" * 70)
        print(f"  Target RPS: {requests_per_second}")
        print(f"  Duration: {duration} seconds")
        print(f"  Threads: {num_threads}")
        print(f"  Started: {datetime.now().strftime('%H:%M:%S')}")
        print()

        # Reset stats
        self.stats['total_requests'] = 0
        self.stats['success'] = 0
        self.stats['errors'] = 0
        self.stats['start_time'] = time.time()

        # Create threads
        stop_event = threading.Event()
        threads = []

        for i in range(num_threads):
            rps_per_thread = requests_per_second // num_threads
            t = threading.Thread(
                target=self.worker,
                args=(rps_per_thread, stop_event)
            )
            t.daemon = True
            threads.append(t)
            t.start()

        # Monitor progress
        try:
            start_time = time.time()
            while time.time() - start_time < duration:
                elapsed = time.time() - start_time
                remaining = duration - elapsed

                # Print stats every 5 seconds
                if int(elapsed) % 5 == 0:
                    actual_rps = self.stats['total_requests'] / elapsed if elapsed > 0 else 0
                    print(f"  [{int(elapsed):3d}s] "
                          f"Requests: {self.stats['total_requests']:5d} | "
                          f"RPS: {actual_rps:6.1f} | "
                          f"Success: {self.stats['success']:5d} | "
                          f"Errors: {self.stats['errors']:3d}")

                time.sleep(1)

        except KeyboardInterrupt:
            print("\n\n⏸ Pattern interrupted by user")

        finally:
            # Stop threads
            stop_event.set()
            for t in threads:
                t.join(timeout=2)

        # Final stats
        elapsed = time.time() - self.stats['start_time']
        actual_rps = self.stats['total_requests'] / elapsed if elapsed > 0 else 0
        success_rate = (self.stats['success'] / self.stats['total_requests'] * 100
                       if self.stats['total_requests'] > 0 else 0)

        print()
        print(f"  Completed: {datetime.now().strftime('%H:%M:%S')}")
        print(f"  Total Requests: {self.stats['total_requests']}")
        print(f"  Actual RPS: {actual_rps:.1f}")
        print(f"  Success Rate: {success_rate:.1f}%")
        print(f"  Errors: {self.stats['errors']}")
        print()

    def run_baseline(self):
        """Pattern 1: Normal baseline load"""
        self.run_pattern(
            name="BASELINE (Normal Load)",
            requests_per_second=10,
            duration=60,
            num_threads=2
        )

    def run_spike(self):
        """Pattern 2: Traffic spike - Uses CPU-intensive endpoint"""
        # Update URL to cpu-burn endpoint for spike
        original_url = self.target_url
        self.target_url = "http://localhost:8000/cpu-burn"

        self.run_pattern(
            name="SPIKE (CPU-Intensive Load)",
            requests_per_second=50,  # Lower RPS but each request is CPU-heavy
            duration=60,
            num_threads=50  # High concurrency for maximum CPU load
        )

        # Restore original URL
        self.target_url = original_url

    def run_sustained_high(self):
        """Pattern 3: Sustained high load - Uses combined CPU+Memory stress"""
        # Update URL to combined-stress endpoint
        original_url = self.target_url
        self.target_url = "http://localhost:8000/combined-stress"

        self.run_pattern(
            name="SUSTAINED HIGH (CPU + Memory Stress)",
            requests_per_second=30,  # Lower RPS but very CPU-heavy
            duration=180,  # 3 minutes for sustained load
            num_threads=40  # High concurrency
        )

        # Restore original URL
        self.target_url = original_url

    def run_burst(self):
        """Pattern 4: Burst pattern (on/off)"""
        print("\n" + "=" * 70)
        print("Load Pattern: BURST (On/Off Pattern)")
        print("=" * 70)
        print("  Pattern: 30s high load, 30s idle (repeat 2x)")
        print()

        for i in range(2):
            print(f"\n[Burst {i+1}/2] High load for 30 seconds...")
            self.run_pattern(
                name=f"Burst {i+1} - HIGH",
                requests_per_second=80,
                duration=30,
                num_threads=8
            )

            print(f"[Burst {i+1}/2] Idle for 30 seconds...")
            time.sleep(30)

    def run_demo_extreme(self):
        """
        Pattern 5: DEMO MODE - Extreme CPU load for demos

        Generates 90-95% CPU utilization reliably for demonstrations.
        This mode uses the /cpu-burn endpoint with high concurrency.
        """
        # Use CPU-intensive endpoint
        original_url = self.target_url
        self.target_url = "http://localhost:8000/cpu-burn"

        print("\n" + "=" * 70)
        print("🔥 DEMO MODE - EXTREME CPU LOAD 🔥")
        print("=" * 70)
        print()
        print("  Target: 90-95% CPU utilization in Grafana")
        print("  Endpoint: /cpu-burn (CPU-intensive computation)")
        print("  Strategy: 30 concurrent threads hitting CPU-heavy endpoint")
        print("  Note: Adjusted for Gunicorn's 32 worker capacity (4 workers × 8 threads)")
        print()
        print("  📊 Watch Grafana Dashboard:")
        print("     - CPU Utilization Gauge should reach 90-95%")
        print("     - Anomaly Detection Timeline will show red bars")
        print("     - System Load will spike above 4.0")
        print()
        print("  🤖 Check Anomaly Detection Service:")
        print("     - Terminal output will show anomalies detected")
        print("     - RCA will be generated automatically")
        print()

        self.run_pattern(
            name="DEMO EXTREME - Maximum CPU Load",
            requests_per_second=30,  # 30 RPS with CPU-heavy work
            duration=180,  # 3 minutes - enough for demo
            num_threads=30  # Match Gunicorn capacity better
        )

        # Restore original URL
        self.target_url = original_url

        print()
        print("=" * 70)
        print("✅ DEMO LOAD COMPLETE")
        print("=" * 70)
        print()
        print("Action Items:")
        print("  1. Check Grafana: http://localhost:3000")
        print("  2. Verify CPU gauge shows 90-95%")
        print("  3. Look for red bars in Anomaly Timeline")
        print("  4. Check detection service terminal for RCA output")
        print()
        print("🎯 If anomalies were detected, RCA should have been generated!")
        print()

    def health_check(self) -> bool:
        """
        Check if target is reachable

        Returns:
            True if healthy, False otherwise
        """
        try:
            response = requests.get(self.target_url, timeout=5)
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False


def run_demo_scenario():
    """
    Run complete demo scenario with all patterns
    """
    print("\n" + "=" * 70)
    print("Phase 5: Load Generator - Anomaly Detection Testing")
    print("=" * 70)
    print()
    print("This will generate 4 load patterns to trigger anomalies:")
    print("  1. Baseline (60s) - Normal load")
    print("  2. Spike (30s) - Sudden traffic increase")
    print("  3. Sustained High (120s) - Resource exhaustion")
    print("  4. Burst (120s) - On/off pattern")
    print()
    print("Total duration: ~5-6 minutes")
    print("Press Ctrl+C to stop at any time")
    print()

    generator = LoadGenerator(
        target_url="http://localhost:8000/ping",
        duration=60
    )

    # Health check
    print("Checking Flask app health...")
    if not generator.health_check():
        print("❌ Flask app is not reachable at http://localhost:8000/ping")
        print("\nMake sure Docker containers are running:")
        print("  docker ps | grep flask-app")
        return

    print("✓ Flask app is healthy")

    # Countdown before starting
    print("\nStarting in:", end=" ", flush=True)
    for i in range(3, 0, -1):
        print(f"{i}...", end=" ", flush=True)
        time.sleep(1)
    print("GO!\n")

    try:
        # Pattern 1: Baseline (normal)
        generator.run_baseline()
        time.sleep(10)  # Cooldown

        # Pattern 2: Spike
        generator.run_spike()
        time.sleep(10)

        # Pattern 3: Sustained high
        generator.run_sustained_high()
        time.sleep(10)

        # Pattern 4: Burst
        generator.run_burst()

        print("\n" + "=" * 70)
        print("✅ Load Generation Complete!")
        print("=" * 70)
        print()
        print("Next steps:")
        print("  1. Check Prometheus metrics: http://localhost:9090")
        print("  2. Run anomaly detection service:")
        print("     conda run -n genai-phase4-clean python phase5/anomaly_detection_service.py")
        print()

    except KeyboardInterrupt:
        print("\n\n⏸ Load generation stopped by user")


def run_custom_load(rps: int = 50, duration: int = 60, threads: int = 5):
    """
    Run custom load pattern

    Args:
        rps: Requests per second
        duration: Duration in seconds
        threads: Number of threads
    """
    generator = LoadGenerator()

    if not generator.health_check():
        print("❌ Flask app not reachable")
        return

    generator.run_pattern(
        name="CUSTOM",
        requests_per_second=rps,
        duration=duration,
        num_threads=threads
    )


def main():
    """Main execution"""
    import argparse

    parser = argparse.ArgumentParser(
        description="Load Generator for Phase 5 Anomaly Detection"
    )
    parser.add_argument(
        '--mode',
        choices=['demo', 'demo-extreme', 'baseline', 'spike', 'sustained', 'burst', 'custom'],
        default='demo',
        help='Load pattern to run (use demo-extreme for presentations)'
    )
    parser.add_argument('--rps', type=int, default=50, help='Requests per second (custom mode)')
    parser.add_argument('--duration', type=int, default=60, help='Duration in seconds (custom mode)')
    parser.add_argument('--threads', type=int, default=5, help='Number of threads (custom mode)')

    args = parser.parse_args()

    generator = LoadGenerator()

    if args.mode == 'demo':
        run_demo_scenario()
    elif args.mode == 'demo-extreme':
        generator.run_demo_extreme()
    elif args.mode == 'baseline':
        generator.run_baseline()
    elif args.mode == 'spike':
        generator.run_spike()
    elif args.mode == 'sustained':
        generator.run_sustained_high()
    elif args.mode == 'burst':
        generator.run_burst()
    elif args.mode == 'custom':
        run_custom_load(args.rps, args.duration, args.threads)


if __name__ == "__main__":
    main()
