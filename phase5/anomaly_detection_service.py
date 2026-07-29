"""
Real-Time Anomaly Detection Service
====================================

This service continuously monitors Prometheus metrics and detects anomalies
using the trained Isolation Forest model from Phase 3.

Author: Research Student (BITS Pilani)
Date: December 2, 2025
Phase: 5 - Real-Time Integration
"""

import os
import sys
import time
import joblib
import yaml
import logging
import numpy as np
import requests
import subprocess
import json
from pathlib import Path
from typing import Dict, Optional, Tuple
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from phase5.prometheus_client import PrometheusClient
from phase5.feature_engineer import FeatureEngineer
# Note: RAG now called via subprocess to avoid Windows DLL loading issues

logger = logging.getLogger(__name__)


class AnomalyDetectionService:
    """
    Real-time anomaly detection service

    Continuously polls Prometheus, engineers features, and detects anomalies.
    """

    def __init__(self, config_path: str = "phase5/config.yaml"):
        """
        Initialize anomaly detection service

        Args:
            config_path: Path to configuration file
        """
        self.config = self.load_config(config_path)

        # Initialize components
        self.prometheus_client = None
        self.feature_engineer = None
        self.model = None
        self.scaler = None
        self.rag_client = None

        # Low and medium events remain available for analysis, but only material
        # incidents should consume an LLM call and create a Grafana annotation.
        self.rca_min_severity = self.config.get('rag', {}).get('min_severity', 'high').lower()

        # RCA API configuration
        self.rca_api_url = os.getenv("RCA_API_URL", "http://localhost:8002")
        self.db_storage_enabled = True  # Enable database storage

        # Statistics
        self.stats = {
            'total_checks': 0,
            'anomalies_detected': 0,
            'rcas_generated': 0,
            'rcas_saved_to_db': 0,
            'db_save_failures': 0,
            'start_time': datetime.now(),
            'last_check': None,
        }

        logger.info("AnomalyDetectionService initialized")

    def load_config(self, config_path: str) -> Dict:
        """Load configuration from YAML file"""
        config_file = Path(config_path)

        if not config_file.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")

        with open(config_file, 'r') as f:
            config = yaml.safe_load(f)

        logger.info(f"Loaded configuration from {config_path}")
        return config

    def initialize(self):
        """Initialize all components"""
        print("\n" + "=" * 70)
        print("Initializing Anomaly Detection Service")
        print("=" * 70)
        print()

        # 1. Initialize Prometheus client
        print("1. Initializing Prometheus client...")
        prom_config = self.config['prometheus']
        self.prometheus_client = PrometheusClient(
            url=prom_config['url'],
            timeout=prom_config['timeout']
        )

        # Health check
        if not self.prometheus_client.health_check():
            raise ConnectionError(f"Prometheus not reachable at {prom_config['url']}")

        print(f"   ✓ Connected to Prometheus: {prom_config['url']}")

        # 2. Initialize feature engineer
        print("2. Initializing feature engineer...")
        self.feature_engineer = FeatureEngineer()
        print(f"   ✓ Feature engineer ready ({len(self.feature_engineer.get_feature_names())} features)")

        # 3. Load model and scaler
        print("3. Loading anomaly detection model...")
        model_config = self.config['anomaly_detection']['model']

        model_path = Path(model_config['path'])
        scaler_path = Path(model_config['scaler_path'])

        if not model_path.exists():
            raise FileNotFoundError(f"Model not found: {model_path}")

        if not scaler_path.exists():
            raise FileNotFoundError(f"Scaler not found: {scaler_path}")

        self.model = joblib.load(model_path)
        self.scaler = joblib.load(scaler_path)

        print(f"   ✓ Loaded model: {model_config['type']}")
        print(f"   ✓ Loaded scaler: {self.scaler.__class__.__name__}")

        # 4. Initialize RAG client (optional - only if enabled)
        rag_enabled = self.config['anomaly_detection'].get('rag_enabled', False)

        if rag_enabled:
            print("4. Initializing RAG client for automatic RCA...")
            # Check if subprocess RCA generator exists
            rca_script = Path(__file__).parent / 'generate_rca_subprocess.py'
            if rca_script.exists():
                self.rag_client = "subprocess"  # Flag to use subprocess mode
                print(f"   ✓ RAG client ready (subprocess mode, auto-RCA enabled)")
            else:
                logger.warning(f"RCA subprocess script not found: {rca_script}")
                print(f"   ⚠ RAG client unavailable (auto-RCA disabled)")
                self.rag_client = None
        else:
            print("4. RAG client disabled (set rag_enabled: true to enable auto-RCA)")

        print()
        print("=" * 70)
        print("✅ Anomaly Detection Service Ready!")
        print("=" * 70)
        print()

    def collect_metrics(self) -> Optional[Dict]:
        """
        Collect current metrics from Prometheus

        Returns:
            Dictionary of metrics or None if error
        """
        try:
            raw_metrics = self.prometheus_client.get_current_metrics()

            if not raw_metrics or len(raw_metrics) < 10:
                logger.warning(f"Incomplete metrics collected: {len(raw_metrics)}")
                return None

            # Calculate derived metrics (CPU/Memory utilization)
            metrics = self.feature_engineer.calculate_derived_metrics(raw_metrics)

            return metrics

        except Exception as e:
            logger.error(f"Error collecting metrics: {e}")
            return None

    def detect_anomaly(self, metrics: Dict) -> Tuple[bool, float, np.ndarray]:
        """
        Detect if metrics indicate an anomaly using BOTH threshold-based and ML-based detection

        Detection Strategy:
        1. Threshold-based: CPU >35% (high), >45% (critical) - aligns with Grafana
        2. ML-based: Isolation Forest model detects unusual patterns

        Args:
            metrics: Dictionary of metric values

        Returns:
            Tuple of (is_anomaly, anomaly_score, features)
        """
        # Transform to features
        features = self.feature_engineer.transform(metrics)

        # Validate features
        if not self.feature_engineer.validate_features(features):
            logger.warning("Invalid features, skipping detection")
            return False, 0.0, features

        # Extract CPU/Memory utilization for threshold-based detection
        cpu_util = features[12]  # CPU utilization percentage
        mem_util = features[13]  # Memory utilization percentage

        # Always log CPU/Memory for visibility during demo
        logger.info(f"📊 CPU={cpu_util:.1f}%, Memory={mem_util:.1f}%")

        # 1. THRESHOLD-BASED DETECTION (aligns with Grafana thresholds)
        threshold_anomaly = False
        threshold_reason = ""

        if cpu_util > 45:  # Critical threshold
            threshold_anomaly = True
            threshold_reason = f"CRITICAL: CPU at {cpu_util:.1f}% (threshold: 45%)"
        elif cpu_util > 35:  # High threshold
            threshold_anomaly = True
            threshold_reason = f"HIGH: CPU at {cpu_util:.1f}% (threshold: 35%)"
        elif mem_util > 90:  # Critical memory
            threshold_anomaly = True
            threshold_reason = f"CRITICAL: Memory at {mem_util:.1f}% (threshold: 90%)"
        elif mem_util > 75:  # High memory
            threshold_anomaly = True
            threshold_reason = f"HIGH: Memory at {mem_util:.1f}% (threshold: 75%)"

        # 2. ML-BASED DETECTION (Isolation Forest)
        features_scaled = self.scaler.transform(features.reshape(1, -1))
        prediction = self.model.predict(features_scaled)[0]
        score = self.model.decision_function(features_scaled)[0]
        ml_anomaly = (prediction == -1)

        # COMBINE BOTH: Anomaly if EITHER threshold OR ML model detects it
        is_anomaly = threshold_anomaly or ml_anomaly

        # Log detection details
        if is_anomaly:
            if threshold_anomaly and ml_anomaly:
                logger.info(f"🔴 DUAL DETECTION: {threshold_reason} + ML anomaly (score: {score:.3f})")
            elif threshold_anomaly:
                logger.info(f"🟡 THRESHOLD DETECTION: {threshold_reason}")
            else:
                logger.info(f"🤖 ML DETECTION: Anomaly score {score:.3f}")

        return is_anomaly, score, features

    def build_anomaly_context(
        self,
        metrics: Dict,
        features: np.ndarray,
        anomaly_score: float
    ) -> Dict:
        """
        Build anomaly context for RAG pipeline with service detection

        Args:
            metrics: Raw metrics
            features: Feature vector
            anomaly_score: Anomaly score from model

        Returns:
            Anomaly context dictionary with service information
        """
        # Generate ID
        timestamp = datetime.now()
        anomaly_id = f"realtime_{timestamp.strftime('%Y%m%d_%H%M%S')}"

        # Detect service from metrics (for service-aware RCA)
        # In a real deployment, service would come from Prometheus labels
        # For now, we infer from metric patterns
        service_name = self._detect_service_from_metrics(metrics)

        # Calculate severity
        # NOTE: Adjusted thresholds for 12-core system (1200% total capacity)
        # Current load generation achieves ~37% (440% out of 1200%)
        cpu_util = features[12]
        mem_util = features[13]
        load1 = features[6]

        if cpu_util > 45 or mem_util > 90:  # 45% = ~540% on 12 cores (critical)
            severity = 'critical'
        elif cpu_util > 35 or mem_util > 75 or load1 > 6:  # 35% = ~420% (high)
            severity = 'high'
        elif cpu_util > 25 or mem_util > 60:  # 25% = ~300% (medium)
            severity = 'medium'
        else:
            severity = 'low'

        # Generate description
        desc_parts = []

        if cpu_util > 30:  # Adjusted from 70%
            desc_parts.append(f"High CPU usage ({cpu_util:.1f}%)")
        elif cpu_util < 10:
            desc_parts.append(f"Low CPU usage ({cpu_util:.1f}%)")

        if mem_util > 70:
            desc_parts.append(f"High memory usage ({mem_util:.1f}%)")

        if load1 > 8:
            desc_parts.append(f"High system load ({load1:.2f})")

        description = " | ".join(desc_parts) if desc_parts else "Anomalous pattern detected"

        # Build context with service information
        context = {
            'id': anomaly_id,
            'model': 'isolation_forest',
            'timestamp': timestamp.isoformat(),
            'anomaly_score': float(anomaly_score),
            'service': service_name,  # For service-aware RCA
            'features': {
                name: float(features[i])
                for i, name in enumerate(self.feature_engineer.get_feature_names())
            },
            'description': description,
            'metadata': {
                'detection_method': 'isolation_forest',
                'confidence': abs(float(anomaly_score)),
                'severity': severity,
                'service': service_name,  # Also in metadata for compatibility
                'cpu_utilization': float(cpu_util),
                'memory_utilization': float(mem_util),
                'system_load': float(load1),
            }
        }

        return context

    def _detect_service_from_metrics(self, metrics: Dict) -> str:
        """
        Detect service name from metrics patterns

        In production, this would come from Prometheus labels.
        For demo, we detect based on metric patterns.

        Args:
            metrics: Raw metrics dictionary

        Returns:
            Service name (default: 'node-exporter')
        """
        # Check for Go runtime metrics (indicates Go service)
        if 'go_goroutines' in metrics and metrics.get('go_goroutines', 0) > 0:
            # Could be prometheus, node-exporter, or other Go service
            # In real deployment, use Prometheus job label
            return 'node-exporter'

        # Check for Flask/Python specific metrics
        if 'flask_http_request_total' in metrics:
            return 'flask-app'

        # Check for FastAPI specific metrics
        if 'fastapi_requests_total' in metrics:
            return 'fastapi-backend'

        # Default to node-exporter (system metrics)
        return 'node-exporter'

    def _generate_rca_subprocess(self, context: Dict) -> Optional[Dict]:
        """
        Generate RCA by calling subprocess (avoids Windows DLL loading issues)

        Args:
            context: Anomaly context dictionary

        Returns:
            RCA result dictionary or None if failed
        """
        try:
            # Path to subprocess script
            rca_script = Path(__file__).parent / 'generate_rca_subprocess.py'

            # Prepare input JSON (ensure ASCII-safe encoding for subprocess communication)
            input_json = json.dumps(context, ensure_ascii=True)

            # Call subprocess with explicit encoding
            result = subprocess.run(
                [sys.executable, str(rca_script)],
                input=input_json.encode('utf-8'),
                capture_output=True,
                timeout=60,  # 60 second timeout
                env=os.environ.copy()  # Pass environment variables including PYTHONIOENCODING
            )

            # Decode output
            stdout = result.stdout.decode('utf-8', errors='replace').strip()
            stderr = result.stderr.decode('utf-8', errors='replace')

            # Debug logging
            if not stdout:
                logger.error(f"Subprocess returned no output")
                logger.error(f"Return code: {result.returncode}")
                logger.error(f"Stderr (first 1000 chars): {stderr[:1000]}")
                return {"error": "No output from subprocess", "rca_text": None, "similar_cases_count": 0}

            # Parse JSON output
            try:
                rca_result = json.loads(stdout)
                logger.info(f"Subprocess RCA generated successfully ({rca_result.get('metadata', {}).get('num_similar_cases', 0)} similar cases)")
                return rca_result
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse subprocess JSON output: {e}")
                logger.error(f"Stdout (first 500 chars): {stdout[:500]}")
                logger.error(f"Stderr (first 500 chars): {stderr[:500]}")
                return {"error": f"JSON parse error: {e}", "rca_text": None, "similar_cases_count": 0}

        except subprocess.TimeoutExpired:
            logger.error("RCA generation timed out after 60 seconds")
            return {"error": "Timeout", "rca_text": None, "similar_cases_count": 0}
        except Exception as e:
            logger.error(f"Subprocess RCA generation failed: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return {"error": str(e), "rca_text": None, "similar_cases_count": 0}

    def save_anomaly_to_db(self, context: Dict, features: np.ndarray) -> Optional[str]:
        """
        Save anomaly to PostgreSQL via RCA API

        Args:
            context: Anomaly context dictionary
            features: Feature vector

        Returns:
            Anomaly ID if successful, None if failed
        """
        if not self.db_storage_enabled:
            return None

        try:
            # Determine detection type
            detection_type = "dual"  # We use both threshold and ML
            if context['metadata'].get('detection_method') == 'isolation_forest':
                detection_type = "ml"

            # Prepare anomaly data
            anomaly_data = {
                "anomaly_id": context['id'],
                "service_name": context.get('service', 'node-exporter'),
                "severity": context['metadata']['severity'],
                "detection_type": detection_type,
                "cpu_utilization": float(features[12]),
                "memory_utilization": float(features[13]),
                "system_load_1m": float(features[6]),
                "system_load_5m": float(features[7]),
                "system_load_15m": float(features[8]),
                "ml_anomaly_score": context['anomaly_score'],
                "ml_model_used": context.get('model', 'isolation_forest'),
                "features_json": context.get('features', {})
            }

            # POST to RCA API
            response = requests.post(
                f"{self.rca_api_url}/api/anomalies",
                json=anomaly_data,
                timeout=5
            )

            if response.status_code == 200 or response.status_code == 201:
                logger.info(f"✓ Saved anomaly {context['id']} to database")
                return context['id']
            elif response.status_code == 409:
                logger.warning(f"Anomaly {context['id']} already exists in database")
                return context['id']
            else:
                logger.error(f"Failed to save anomaly: HTTP {response.status_code}")
                self.stats['db_save_failures'] += 1
                return None

        except requests.exceptions.Timeout:
            logger.error("Timeout saving anomaly to database (RCA API not responding)")
            self.stats['db_save_failures'] += 1
            return None
        except requests.exceptions.ConnectionError:
            logger.error(f"Cannot connect to RCA API at {self.rca_api_url}")
            self.stats['db_save_failures'] += 1
            return None
        except Exception as e:
            logger.error(f"Error saving anomaly to database: {e}")
            self.stats['db_save_failures'] += 1
            return None

    def save_rca_to_db(self, context: Dict, rca_result: Dict) -> bool:
        """
        Save RCA analysis to PostgreSQL via RCA API

        Args:
            context: Anomaly context
            rca_result: RCA result from RAG client

        Returns:
            True if successful, False otherwise
        """
        if not self.db_storage_enabled:
            return False

        try:
            # Extract RCA text and metadata
            rca_text = rca_result.get('rca_text', '')
            metadata = rca_result.get('metadata', {})

            # Generate summary (first 200 chars or first paragraph)
            rca_lines = rca_text.split('\n')
            rca_summary = None
            for line in rca_lines:
                if line.strip() and not line.startswith('#'):
                    rca_summary = line.strip()[:200]
                    break

            # Fix: Handle similar_cases - convert empty list to None or dict
            similar_cases = rca_result.get('similar_cases', None)
            if isinstance(similar_cases, list):
                if len(similar_cases) == 0:
                    similar_cases = None  # Empty list -> None
                else:
                    # Convert list to dict format
                    similar_cases = {"cases": similar_cases}

            # Prepare RCA data
            rca_data = {
                "anomaly_id": context['id'],
                "rca_text": rca_text,
                "rca_summary": rca_summary,
                "generated_by": "perplexity",  # Or extract from metadata
                "model_used": metadata.get('model', 'sonar'),
                "generation_time_seconds": metadata.get('generation_time', None),
                "tokens_used": metadata.get('tokens_used', None),
                "similar_cases_count": metadata.get('num_similar_cases', 0),
                "similar_cases_json": similar_cases,
                "confidence_score": metadata.get('confidence', None)
            }

            # POST to RCA API
            response = requests.post(
                f"{self.rca_api_url}/api/rca",
                json=rca_data,
                timeout=10
            )

            if response.status_code == 200 or response.status_code == 201:
                self.stats['rcas_saved_to_db'] += 1
                logger.info(f"✓ Saved RCA for {context['id']} to database (Grafana annotation created)")
                return True
            else:
                logger.error(f"Failed to save RCA: HTTP {response.status_code} - {response.text}")
                self.stats['db_save_failures'] += 1
                return False

        except requests.exceptions.Timeout:
            logger.error("Timeout saving RCA to database")
            self.stats['db_save_failures'] += 1
            return False
        except requests.exceptions.ConnectionError:
            logger.error(f"Cannot connect to RCA API at {self.rca_api_url}")
            self.stats['db_save_failures'] += 1
            return False
        except Exception as e:
            logger.error(f"Error saving RCA to database: {e}")
            self.stats['db_save_failures'] += 1
            return False

    def _display_rca(self, rca: Dict):
        """
        Display RCA in a formatted way

        Args:
            rca: RCA result from RAG client
        """
        print()
        print("  " + "=" * 66)
        print("  🧠 ROOT CAUSE ANALYSIS (Auto-Generated)")
        print("  " + "=" * 66)
        print()

        # Display similar cases
        metadata = rca.get('metadata', {})
        similar_count = metadata.get('num_similar_cases', 0)
        if similar_count > 0:
            print(f"  📚 Based on {similar_count} similar historical cases")
            print()

        # Display RCA text with formatting
        rca_text = rca.get('rca_text', '')
        if rca_text:
            # Split into lines and format
            lines = rca_text.split('\n')
            for line in lines:
                if line.strip():
                    # Indent each line
                    print(f"  {line}")
        else:
            print("  (No RCA text generated)")

        print()
        print(f"  🔢 Model: {metadata.get('model', 'N/A')}")
        print("  " + "=" * 66)

    def run_single_check(self) -> Optional[Dict]:
        """
        Run a single anomaly detection check

        Returns:
            Anomaly context if anomaly detected, None otherwise
        """
        self.stats['total_checks'] += 1
        self.stats['last_check'] = datetime.now()

        # Collect metrics
        metrics = self.collect_metrics()

        if not metrics:
            logger.warning("Failed to collect metrics, skipping check")
            return None

        # Detect anomaly
        is_anomaly, score, features = self.detect_anomaly(metrics)

        if is_anomaly:
            self.stats['anomalies_detected'] += 1
            logger.info(f"🔴 ANOMALY DETECTED! Score: {score:.4f}")

            # Build context
            context = self.build_anomaly_context(metrics, features, score)

            # Save anomaly to database IMMEDIATELY (before RCA generation)
            # This ensures anomaly is recorded even if RCA generation fails
            self.save_anomaly_to_db(context, features)

            severity = context['metadata']['severity']
            severity_rank = {'low': 0, 'medium': 1, 'high': 2, 'critical': 3}
            minimum_rank = severity_rank.get(self.rca_min_severity, severity_rank['high'])

            # Low/medium anomalies are retained in PostgreSQL for review, but do
            # not consume an LLM call or create a Grafana RCA annotation.
            if self.rag_client and severity_rank.get(severity, 0) >= minimum_rank:
                try:
                    # Generate RCA via subprocess (avoids DLL loading issues)
                    rca_result = self._generate_rca_subprocess(context)

                    if rca_result and not rca_result.get('error'):
                        context['rca'] = rca_result
                        self.stats['rcas_generated'] += 1
                        logger.info(f"✓ RCA generated ({rca_result.get('similar_cases_count', 0)} similar cases)")

                        # Save RCA to database (creates Grafana annotation)
                        self.save_rca_to_db(context, rca_result)
                    else:
                        error_msg = rca_result.get('error', 'Unknown error') if rca_result else 'Subprocess failed'
                        logger.error(f"Failed to generate RCA: {error_msg}")
                        context['rca'] = None

                except Exception as e:
                    logger.error(f"Failed to generate RCA: {e}")
                    context['rca'] = None
            elif self.rag_client:
                logger.info(
                    "Skipping RCA for %s-severity anomaly (minimum severity: %s)",
                    severity,
                    self.rca_min_severity,
                )
                context['rca'] = None

            return context

        else:
            logger.debug(f"✓ Normal (score: {score:.4f})")
            return None

    def run_continuous(self, max_iterations: Optional[int] = None):
        """
        Run continuous monitoring loop

        Args:
            max_iterations: Maximum iterations (None = infinite)
        """
        print("\n" + "=" * 70)
        print("Starting Continuous Monitoring")
        print("=" * 70)
        print()

        config = self.config['anomaly_detection']
        polling_interval = config['polling_interval']

        print(f"Polling interval: {polling_interval} seconds")
        print(f"Model: {config['model']['type']}")
        print(f"Max iterations: {max_iterations or 'infinite'}")
        print()
        print("Press Ctrl+C to stop...")
        print()

        iteration = 0

        try:
            while True:
                iteration += 1

                if max_iterations and iteration > max_iterations:
                    print(f"\nReached max iterations ({max_iterations})")
                    break

                # Run check
                print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Check #{iteration}...", end=' ')

                anomaly_context = self.run_single_check()

                if anomaly_context:
                    print(f"🔴 ANOMALY DETECTED!")
                    print(f"  ID: {anomaly_context['id']}")
                    print(f"  Service: {anomaly_context['service']}")
                    print(f"  Severity: {anomaly_context['metadata']['severity']}")
                    print(f"  Description: {anomaly_context['description']}")

                    # Display RCA if available
                    if 'rca' in anomaly_context and anomaly_context['rca']:
                        self._display_rca(anomaly_context['rca'])

                    print()

                    # TODO: Send alerts (Slack/Email)
                    # TODO: Add to knowledge base

                else:
                    print("✓ Normal")

                # Wait for next poll
                time.sleep(polling_interval)

        except KeyboardInterrupt:
            print("\n\n⏸ Monitoring stopped by user")

        finally:
            self.print_statistics()

    def print_statistics(self):
        """Print detection statistics"""
        print("\n" + "=" * 70)
        print("Detection Statistics")
        print("=" * 70)
        print()

        runtime = (datetime.now() - self.stats['start_time']).total_seconds()

        print(f"Runtime: {runtime:.0f} seconds ({runtime/60:.1f} minutes)")
        print(f"Total checks: {self.stats['total_checks']}")
        print(f"Anomalies detected: {self.stats['anomalies_detected']}")
        print(f"RCAs generated: {self.stats['rcas_generated']}")
        print(f"RCAs saved to database: {self.stats['rcas_saved_to_db']}")
        print(f"Database save failures: {self.stats['db_save_failures']}")

        if self.stats['total_checks'] > 0:
            anomaly_rate = self.stats['anomalies_detected'] / self.stats['total_checks'] * 100
            print(f"Anomaly rate: {anomaly_rate:.2f}%")

        if self.stats['rcas_generated'] > 0 and self.stats['anomalies_detected'] > 0:
            rca_rate = self.stats['rcas_generated'] / self.stats['anomalies_detected'] * 100
            print(f"RCA success rate: {rca_rate:.1f}%")

        if self.stats['rcas_saved_to_db'] > 0 and self.stats['rcas_generated'] > 0:
            db_save_rate = self.stats['rcas_saved_to_db'] / self.stats['rcas_generated'] * 100
            print(f"Database save rate: {db_save_rate:.1f}%")

        if self.stats['last_check']:
            print(f"Last check: {self.stats['last_check'].strftime('%Y-%m-%d %H:%M:%S')}")


def main():
    """Main execution"""
    # Configure logging with DEBUG level to see CPU/Memory metrics on every check
    logging.basicConfig(
        level=logging.DEBUG,
        format='[%(asctime)s] %(levelname)s - %(message)s',
        datefmt='%H:%M:%S'
    )

    print("\n" + "=" * 70)
    print("Phase 5: Real-Time Anomaly Detection Service")
    print("=" * 70)

    try:
        # Initialize service
        service = AnomalyDetectionService()
        service.initialize()

        # Run continuous monitoring
        service.run_continuous(max_iterations=15)  # Run 15 checks (~7.5 minutes)

    except FileNotFoundError as e:
        print(f"\n❌ Error: {e}")
        print("\nMake sure:")
        print("  1. Configuration file exists: phase5/config.yaml")
        print("  2. Model files exist: models/isolation_forest/")

    except ConnectionError as e:
        print(f"\n❌ Error: {e}")
        print("\nMake sure Prometheus is running:")
        print("  - Docker: docker ps (check prometheus container)")
        print("  - Access: http://localhost:9090")

    except KeyboardInterrupt:
        print("\n\n⏸ Service stopped by user")

    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
