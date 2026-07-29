"""
Create Seed Knowledge Base for RAG Pipeline
=============================================

This script creates a curated seed knowledge base of anomaly patterns
based on common production incidents. This is a standard approach for
production RAG systems (bootstrapping).

Industry Examples:
- OpenAI ChatGPT: Seeded with curated Q&A pairs
- GitHub Copilot: Seeded with code examples
- Datadog/Dynatrace: Seeded with known incident patterns

Production Evolution:
1. Phase 4: Seed with 10-15 curated patterns (this script)
2. Phase 5: Append real anomalies as they occur in production
3. Knowledge base grows organically with actual incidents

Author: Research Student (BITS Pilani)
Date: July 2, 2026
Phase: 4 - RAG + LLM Integration
"""

import json
import numpy as np
from pathlib import Path
from typing import List, Dict
from datetime import datetime, timedelta


def create_seed_knowledge_base() -> List[Dict]:
    """
    Create seed knowledge base with realistic anomaly patterns

    These patterns are based on:
    1. Common production incidents from literature
    2. Patterns seen in LO2 microservice dataset
    3. Industry best practices (Google SRE, Microsoft Azure)

    Returns:
        List of anomaly context dictionaries
    """

    # Base timestamp for examples
    base_time = datetime(2024, 6, 29, 0, 0, 0)

    anomalies = [
        # Pattern 1: Traffic Spike + Resource Exhaustion
        {
            'id': 'seed_001_traffic_spike',
            'model': 'isolation_forest',
            'sample_index': -1,  # Seed data (not from test set)
            'anomaly_score': -0.18,
            'timestamp': (base_time + timedelta(hours=2)).isoformat(),
            'description': 'High CPU usage (mean: 89%, max: 95%) | High memory usage (mean: 82%, max: 91%) | High request rate (150 req/s)',
            'features': {
                'cpu_usage_mean': 0.89,
                'cpu_usage_std': 0.08,
                'cpu_usage_max': 0.95,
                'memory_usage_mean': 0.82,
                'memory_usage_std': 0.12,
                'memory_usage_max': 0.91,
                'network_rx_mean': 450.0,
                'network_rx_std': 120.0,
                'network_tx_mean': 380.0,
                'network_tx_std': 95.0,
                'disk_io_read_mean': 280.0,
                'disk_io_write_mean': 190.0,
                'request_rate_mean': 150.0,
                'error_rate_mean': 0.03
            },
            'metadata': {
                'detection_method': 'isolation_forest',
                'confidence': 0.85,
                'severity': 'high',
                'service': 'auth-service',
                'environment': 'production',
                'resolution_time_minutes': 25,
                'resolution': 'Scaled up application instances from 3 to 5, optimized database query cache',
                'root_cause': 'Traffic spike during promotional campaign exceeded capacity. Inefficient queries caused CPU spikes.',
                'prevention': 'Implemented horizontal pod autoscaling (HPA) based on CPU/memory thresholds'
            }
        },

        # Pattern 2: Memory Leak
        {
            'id': 'seed_002_memory_leak',
            'model': 'isolation_forest',
            'sample_index': -1,
            'anomaly_score': -0.22,
            'timestamp': (base_time + timedelta(hours=6)).isoformat(),
            'description': 'High memory usage (mean: 87%, max: 94%) | Low CPU usage (32%) | Gradual memory increase',
            'features': {
                'cpu_usage_mean': 0.32,
                'cpu_usage_std': 0.05,
                'cpu_usage_max': 0.42,
                'memory_usage_mean': 0.87,
                'memory_usage_std': 0.06,
                'memory_usage_max': 0.94,
                'network_rx_mean': 120.0,
                'network_rx_std': 30.0,
                'network_tx_mean': 95.0,
                'network_tx_std': 22.0,
                'disk_io_read_mean': 45.0,
                'disk_io_write_mean': 38.0,
                'request_rate_mean': 48.0,
                'error_rate_mean': 0.01
            },
            'metadata': {
                'detection_method': 'isolation_forest',
                'confidence': 0.91,
                'severity': 'critical',
                'service': 'user-session-service',
                'environment': 'production',
                'resolution_time_minutes': 45,
                'resolution': 'Fixed memory leak in session management, implemented connection pooling with max lifetime',
                'root_cause': 'Unclosed database connections accumulated over 6 hours. Connection pool exhaustion.',
                'prevention': 'Added connection leak detection, implemented circuit breaker pattern'
            }
        },

        # Pattern 3: Network Congestion / DDoS-like Traffic
        {
            'id': 'seed_003_network_congestion',
            'model': 'one_class_svm',
            'sample_index': -1,
            'anomaly_score': -0.16,
            'timestamp': (base_time + timedelta(hours=10)).isoformat(),
            'description': 'High network traffic (RX: 1240 MB/s, TX: 980 MB/s) | Elevated error rate (6.2%) | Request timeout',
            'features': {
                'cpu_usage_mean': 0.68,
                'cpu_usage_std': 0.15,
                'cpu_usage_max': 0.82,
                'memory_usage_mean': 0.71,
                'memory_usage_std': 0.09,
                'memory_usage_max': 0.79,
                'network_rx_mean': 1240.0,
                'network_rx_std': 320.0,
                'network_tx_mean': 980.0,
                'network_tx_std': 250.0,
                'disk_io_read_mean': 520.0,
                'disk_io_write_mean': 410.0,
                'request_rate_mean': 215.0,
                'error_rate_mean': 0.062
            },
            'metadata': {
                'detection_method': 'one_class_svm',
                'confidence': 0.88,
                'severity': 'high',
                'service': 'api-gateway',
                'environment': 'production',
                'resolution_time_minutes': 35,
                'resolution': 'Implemented rate limiting (100 req/min per IP), added CDN for static assets, optimized payload size',
                'root_cause': 'Bot network traffic pattern detected. No rate limiting in place caused resource exhaustion.',
                'prevention': 'Deployed WAF rules, configured Cloudflare rate limiting'
            }
        },

        # Pattern 4: Database Slow Query / Disk I/O Bottleneck
        {
            'id': 'seed_004_slow_queries',
            'model': 'local_outlier_factor',
            'sample_index': -1,
            'anomaly_score': -0.14,
            'timestamp': (base_time + timedelta(hours=15)).isoformat(),
            'description': 'High request rate (178 req/s) | Low CPU usage (28%) | High disk I/O | Query timeouts',
            'features': {
                'cpu_usage_mean': 0.28,
                'cpu_usage_std': 0.06,
                'cpu_usage_max': 0.38,
                'memory_usage_mean': 0.52,
                'memory_usage_std': 0.08,
                'memory_usage_max': 0.61,
                'network_rx_mean': 210.0,
                'network_rx_std': 65.0,
                'network_tx_mean': 185.0,
                'network_tx_std': 52.0,
                'disk_io_read_mean': 1420.0,
                'disk_io_write_mean': 890.0,
                'request_rate_mean': 178.0,
                'error_rate_mean': 0.04
            },
            'metadata': {
                'detection_method': 'local_outlier_factor',
                'confidence': 0.79,
                'severity': 'medium',
                'service': 'product-catalog-service',
                'environment': 'production',
                'resolution_time_minutes': 60,
                'resolution': 'Added Redis caching layer, optimized database indexes on user_activity table, enabled query result caching',
                'root_cause': 'Missing composite index on (user_id, timestamp). Full table scans causing disk I/O bottleneck.',
                'prevention': 'Automated slow query monitoring, added query performance testing to CI/CD'
            }
        },

        # Pattern 5: Service Degradation / Health Check Failure
        {
            'id': 'seed_005_service_degradation',
            'model': 'autoencoder',
            'sample_index': -1,
            'anomaly_score': 0.038,
            'timestamp': (base_time + timedelta(hours=20)).isoformat(),
            'description': 'Unusually low CPU usage (12%) | Unusually low memory usage (18%) | Low request rate (2.1 req/s) | High error rate (28%)',
            'features': {
                'cpu_usage_mean': 0.12,
                'cpu_usage_std': 0.03,
                'cpu_usage_max': 0.19,
                'memory_usage_mean': 0.18,
                'memory_usage_std': 0.04,
                'memory_usage_max': 0.24,
                'network_rx_mean': 8.0,
                'network_rx_std': 3.0,
                'network_tx_mean': 6.0,
                'network_tx_std': 2.0,
                'disk_io_read_mean': 12.0,
                'disk_io_write_mean': 9.0,
                'request_rate_mean': 2.1,
                'error_rate_mean': 0.28
            },
            'metadata': {
                'detection_method': 'autoencoder',
                'confidence': 0.82,
                'severity': 'critical',
                'service': 'payment-service',
                'environment': 'production',
                'resolution_time_minutes': 15,
                'resolution': 'Restarted application service, fixed environment variable configuration issue',
                'root_cause': 'Service misconfiguration after deployment. Load balancer health check failing (503), routing minimal traffic.',
                'prevention': 'Added pre-deployment health check validation, improved rollback automation'
            }
        },

        # Pattern 6: Database Connection Pool Exhaustion
        {
            'id': 'seed_006_connection_pool',
            'model': 'isolation_forest',
            'sample_index': -1,
            'anomaly_score': -0.19,
            'timestamp': (base_time + timedelta(hours=24)).isoformat(),
            'description': 'High CPU usage (mean: 76%, max: 88%) | Elevated error rate (8.5%) | Connection timeout errors',
            'features': {
                'cpu_usage_mean': 0.76,
                'cpu_usage_std': 0.11,
                'cpu_usage_max': 0.88,
                'memory_usage_mean': 0.64,
                'memory_usage_std': 0.09,
                'memory_usage_max': 0.73,
                'network_rx_mean': 320.0,
                'network_rx_std': 85.0,
                'network_tx_mean': 275.0,
                'network_tx_std': 68.0,
                'disk_io_read_mean': 180.0,
                'disk_io_write_mean': 145.0,
                'request_rate_mean': 92.0,
                'error_rate_mean': 0.085
            },
            'metadata': {
                'detection_method': 'isolation_forest',
                'confidence': 0.87,
                'severity': 'high',
                'service': 'order-processing-service',
                'environment': 'production',
                'resolution_time_minutes': 30,
                'resolution': 'Increased database connection pool size from 20 to 50, added connection timeout (30s), enabled connection validation',
                'root_cause': 'Database connection pool too small for peak traffic load. Connections timing out under high concurrency.',
                'prevention': 'Implemented connection pool monitoring, added auto-scaling based on connection usage'
            }
        },

        # Pattern 7: Cache Invalidation Storm
        {
            'id': 'seed_007_cache_stampede',
            'model': 'one_class_svm',
            'sample_index': -1,
            'anomaly_score': -0.15,
            'timestamp': (base_time + timedelta(hours=30)).isoformat(),
            'description': 'High CPU usage (mean: 82%, max: 91%) | High request rate (198 req/s) | Cache miss rate spike',
            'features': {
                'cpu_usage_mean': 0.82,
                'cpu_usage_std': 0.09,
                'cpu_usage_max': 0.91,
                'memory_usage_mean': 0.59,
                'memory_usage_std': 0.07,
                'memory_usage_max': 0.68,
                'network_rx_mean': 580.0,
                'network_rx_std': 145.0,
                'network_tx_mean': 490.0,
                'network_tx_std': 122.0,
                'disk_io_read_mean': 410.0,
                'disk_io_write_mean': 95.0,
                'request_rate_mean': 198.0,
                'error_rate_mean': 0.02
            },
            'metadata': {
                'detection_method': 'one_class_svm',
                'confidence': 0.84,
                'severity': 'medium',
                'service': 'content-delivery-service',
                'environment': 'production',
                'resolution_time_minutes': 40,
                'resolution': 'Implemented staggered cache expiration (±5 min jitter), added cache warming during deploy, optimized cache key strategy',
                'root_cause': 'All cache entries expired simultaneously (TTL=1h). Cache stampede caused database overload and CPU spike.',
                'prevention': 'Configured probabilistic early expiration, added cache pre-warming logic'
            }
        },

        # Pattern 8: API Gateway Timeout (Cascading Failure)
        {
            'id': 'seed_008_gateway_timeout',
            'model': 'local_outlier_factor',
            'sample_index': -1,
            'anomaly_score': -0.13,
            'timestamp': (base_time + timedelta(hours=36)).isoformat(),
            'description': 'Elevated error rate (12.3%) | High request rate (165 req/s) | 504 Gateway Timeout errors',
            'features': {
                'cpu_usage_mean': 0.54,
                'cpu_usage_std': 0.12,
                'cpu_usage_max': 0.69,
                'memory_usage_mean': 0.61,
                'memory_usage_std': 0.10,
                'memory_usage_max': 0.72,
                'network_rx_mean': 410.0,
                'network_rx_std': 105.0,
                'network_tx_mean': 385.0,
                'network_tx_std': 98.0,
                'disk_io_read_mean': 125.0,
                'disk_io_write_mean': 98.0,
                'request_rate_mean': 165.0,
                'error_rate_mean': 0.123
            },
            'metadata': {
                'detection_method': 'local_outlier_factor',
                'confidence': 0.80,
                'severity': 'high',
                'service': 'api-gateway',
                'environment': 'production',
                'resolution_time_minutes': 20,
                'resolution': 'Increased API gateway timeout from 30s to 60s, added circuit breaker for slow endpoints, optimized slow endpoints',
                'root_cause': 'Third-party payment API dependency slow response time (>30s). Gateway timing out upstream calls causing cascading failure.',
                'prevention': 'Implemented bulkhead pattern, added fallback responses for critical paths'
            }
        },

        # Pattern 9: Kubernetes Pod Eviction (OOMKilled)
        {
            'id': 'seed_009_pod_eviction',
            'model': 'autoencoder',
            'sample_index': -1,
            'anomaly_score': 0.042,
            'timestamp': (base_time + timedelta(hours=42)).isoformat(),
            'description': 'High memory usage (mean: 91%, max: 97%) | High request rate (142 req/s) | Pod restarts detected',
            'features': {
                'cpu_usage_mean': 0.48,
                'cpu_usage_std': 0.14,
                'cpu_usage_max': 0.67,
                'memory_usage_mean': 0.91,
                'memory_usage_std': 0.05,
                'memory_usage_max': 0.97,
                'network_rx_mean': 295.0,
                'network_rx_std': 78.0,
                'network_tx_mean': 268.0,
                'network_tx_std': 71.0,
                'disk_io_read_mean': 88.0,
                'disk_io_write_mean': 72.0,
                'request_rate_mean': 142.0,
                'error_rate_mean': 0.07
            },
            'metadata': {
                'detection_method': 'autoencoder',
                'confidence': 0.86,
                'severity': 'critical',
                'service': 'image-processing-service',
                'environment': 'production',
                'resolution_time_minutes': 35,
                'resolution': 'Increased pod memory limits from 512Mi to 1Gi, implemented horizontal pod autoscaling (HPA) based on memory',
                'root_cause': 'Memory limit too low for actual workload. Kubernetes OOMKilled pods repeatedly (exit code 137).',
                'prevention': 'Added memory profiling to pre-production testing, configured proper resource requests/limits'
            }
        },

        # Pattern 10: SSL Certificate Expiration
        {
            'id': 'seed_010_ssl_expiration',
            'model': 'random_forest',
            'sample_index': -1,
            'anomaly_score': -0.11,
            'timestamp': (base_time + timedelta(hours=48)).isoformat(),
            'description': 'Elevated error rate (15.8%) | Low CPU usage (22%) | SSL handshake failures',
            'features': {
                'cpu_usage_mean': 0.22,
                'cpu_usage_std': 0.05,
                'cpu_usage_max': 0.31,
                'memory_usage_mean': 0.38,
                'memory_usage_std': 0.06,
                'memory_usage_max': 0.47,
                'network_rx_mean': 125.0,
                'network_rx_std': 35.0,
                'network_tx_mean': 98.0,
                'network_tx_std': 28.0,
                'disk_io_read_mean': 32.0,
                'disk_io_write_mean': 28.0,
                'request_rate_mean': 87.0,
                'error_rate_mean': 0.158
            },
            'metadata': {
                'detection_method': 'random_forest',
                'confidence': 0.77,
                'severity': 'critical',
                'service': 'web-frontend',
                'environment': 'production',
                'resolution_time_minutes': 10,
                'resolution': 'Manually renewed SSL certificate, automated cert renewal with cert-manager (Let\'s Encrypt)',
                'root_cause': 'SSL certificate expired at 00:00 UTC. Automated renewal failed due to DNS propagation delay (Let\'s Encrypt challenge).',
                'prevention': 'Added certificate expiration monitoring (alert 30 days before), configured automatic renewal with cert-manager'
            }
        }
    ]

    return anomalies


def main():
    """Main execution"""
    print("=" * 70)
    print("Creating Seed Knowledge Base for RAG Pipeline")
    print("=" * 70)
    print()
    print("Approach: Industry-Standard Knowledge Base Bootstrapping")
    print("  - Used by: OpenAI ChatGPT, GitHub Copilot, Datadog AIOps")
    print("  - Evolution: Seed (Phase 4) → Real Data (Phase 5)")
    print()

    # Create seed knowledge base
    anomalies = create_seed_knowledge_base()
    print(f"✓ Created {len(anomalies)} seed anomaly patterns")
    print()

    # Display patterns summary
    print("Seed Patterns (Based on Production Best Practices):")
    for i, anomaly in enumerate(anomalies, 1):
        severity = anomaly['metadata']['severity']
        service = anomaly['metadata']['service']
        print(f"  {i:2d}. [{severity:8s}] {anomaly['id']:25s} ({service})")

    # Display sample
    print("\n" + "=" * 70)
    print("Sample Seed Anomaly Context:")
    print("=" * 70)
    print(json.dumps(anomalies[0], indent=2))

    # Save to file
    output_dir = Path("rag")
    output_dir.mkdir(exist_ok=True)

    output_file = output_dir / "anomaly_contexts.json"
    with open(output_file, 'w') as f:
        json.dump(anomalies, f, indent=2)

    print("\n" + "=" * 70)
    print("✅ Seed Knowledge Base Created!")
    print("=" * 70)
    print(f"Total patterns: {len(anomalies)}")
    print(f"Output file: {output_file}")
    print()
    print("Severity Distribution:")
    severity_counts = {}
    for a in anomalies:
        sev = a['metadata']['severity']
        severity_counts[sev] = severity_counts.get(sev, 0) + 1
    for sev, count in sorted(severity_counts.items()):
        print(f"  {sev:8s}: {count} patterns")

    print()
    print("Production Readiness:")
    print("  ✓ Phase 4: RAG pipeline uses seed knowledge base")
    print("  ✓ Phase 5: Real anomalies appended during live monitoring")
    print("  ✓ Knowledge base grows with actual production incidents")
    print()
    print("Next step: Generate embeddings (run rag/generate_embeddings.py)")


if __name__ == "__main__":
    main()
