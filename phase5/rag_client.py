"""
RAG Client for Phase 5 Real-Time Anomaly Detection
===================================================

Integrates anomaly detection with RAG pipeline for automatic RCA generation.

Architecture:
    Anomaly Detected → Query Vector Store → Retrieve Similar Cases →
    Generate RCA via Perplexity → Return Enriched Analysis

Author: Research Student (BITS Pilani)
Date: July 3, 2026
Phase: 5 - Real-Time Integration & Continuous Learning
"""

import sys
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import logging
from datetime import datetime

# Add rag directory to path
rag_path = Path(__file__).parent.parent / 'rag'
sys.path.insert(0, str(rag_path))

# IMPORTANT: Do NOT import RAGPipeline at module level
# This triggers ChromaDB import which causes DLL loading issues on Windows
# Import it inside the __init__ method instead

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class RAGClient:
    """
    Client for integrating anomaly detection with RAG pipeline

    Provides:
    - Query vector store for similar historical anomalies
    - Auto-generate RCA using Perplexity API
    - Format results for alerts and display
    """

    def __init__(
        self,
        config: Dict,
        vector_store_path: str = "rag/vector_store",
        api_key: Optional[str] = None
    ):
        """
        Initialize RAG client

        Args:
            config: Configuration dictionary from config.yaml
            vector_store_path: Path to ChromaDB vector store
            api_key: Perplexity API key (or load from .env)
        """
        # Import RAGPipeline here to avoid ChromaDB DLL loading issues on Windows
        from rag_pipeline import RAGPipeline

        self.config = config
        self.vector_store_path = vector_store_path

        # Load API key from .env if not provided
        if api_key is None:
            api_key = self._load_api_key()

        self.api_key = api_key

        # Initialize RAG pipeline
        try:
            self.rag_pipeline = RAGPipeline(
                perplexity_api_key=self.api_key,
                vector_store_path=self.vector_store_path
            )
            # Initialize the pipeline components
            self.rag_pipeline.initialize()
            logger.info("RAG pipeline initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize RAG pipeline: {e}")
            raise

    def _load_api_key(self) -> str:
        """
        Load Perplexity API key from .env file

        Returns:
            API key string
        """
        env_path = Path(__file__).parent.parent / '.env'

        if not env_path.exists():
            raise FileNotFoundError(
                f".env file not found at {env_path}. "
                "Please create .env with PERPLEXITY_API_KEY"
            )

        with open(env_path, 'r') as f:
            for line in f:
                if line.startswith('PERPLEXITY_API_KEY='):
                    api_key = line.split('=', 1)[1].strip()
                    if api_key:
                        logger.info("API key loaded from .env")
                        return api_key

        raise ValueError("PERPLEXITY_API_KEY not found in .env file")

    def query_similar_anomalies(
        self,
        anomaly_context: Dict,
        top_k: int = 3
    ) -> List[Dict]:
        """
        Query vector store for similar historical anomalies

        Args:
            anomaly_context: Current anomaly context dict
            top_k: Number of similar cases to retrieve

        Returns:
            List of similar anomaly contexts with similarity scores
        """
        try:
            # Extract query text from anomaly context
            query_text = self._build_query_from_context(anomaly_context)

            logger.info(f"Querying vector store for similar anomalies (top_k={top_k})")
            logger.debug(f"Query: {query_text}")

            # Query the vector store using RAGPipeline method
            min_similarity = self.config.get('rag', {}).get('similarity_threshold', 0.5)
            retrieved = self.rag_pipeline.retrieve_similar_anomalies(
                query_text=query_text,
                n_results=top_k,
                min_similarity=min_similarity
            )

            # Convert to list of dicts format
            similar_anomalies = []
            for i in range(len(retrieved['ids'])):
                similar_anomalies.append({
                    'id': retrieved['ids'][i],
                    'description': retrieved['documents'][i],
                    'metadata': retrieved['metadatas'][i],
                    'similarity': retrieved['similarities'][i]
                })

            logger.info(f"Found {len(similar_anomalies)} similar anomalies")
            return similar_anomalies

        except Exception as e:
            logger.error(f"Error querying vector store: {e}")
            return []

    def _build_query_from_context(self, context: Dict) -> str:
        """
        Build search query from anomaly context

        Args:
            context: Anomaly context dictionary

        Returns:
            Query string for vector store
        """
        # Use description as primary query
        query_parts = [context.get('description', '')]

        # Add severity and key metrics
        metadata = context.get('metadata', {})
        severity = metadata.get('severity', '')
        if severity:
            query_parts.append(f"{severity} severity")

        # Add metric values for better matching
        features = context.get('features', {})
        if 'cpu_utilization' in features:
            cpu = features['cpu_utilization']
            if cpu > 70:
                query_parts.append("high CPU usage")
            elif cpu < 10:
                query_parts.append("low CPU usage")

        if 'memory_utilization' in features:
            mem = features['memory_utilization']
            if mem > 70:
                query_parts.append("high memory usage")

        query = " ".join(query_parts)
        return query.strip()

    def generate_rca(
        self,
        anomaly_context: Dict,
        similar_anomalies: Optional[List[Dict]] = None
    ) -> Dict:
        """
        Generate Root Cause Analysis using Perplexity API

        Args:
            anomaly_context: Current anomaly context
            similar_anomalies: List of similar historical anomalies (optional)

        Returns:
            RCA result dict with analysis, remediation, similar_cases
        """
        try:
            # Query similar anomalies if not provided
            if similar_anomalies is None:
                top_k = self.config.get('rag', {}).get('num_similar', 3)
                similar_anomalies = self.query_similar_anomalies(
                    anomaly_context,
                    top_k=top_k
                )

            # Build RCA prompt
            prompt = self._build_rca_prompt(anomaly_context, similar_anomalies)

            logger.info("Generating RCA via Perplexity API...")
            logger.debug(f"Prompt length: {len(prompt)} chars")

            # Call Perplexity API using RAGPipeline method
            model = self.config.get('rag', {}).get('model', 'sonar')
            max_tokens = self.config.get('rag', {}).get('max_tokens', 1000)
            temperature = self.config.get('rag', {}).get('temperature', 0.3)

            rca_response = self.rag_pipeline.generate_rca(
                prompt=prompt,
                model=model,
                max_tokens=max_tokens,
                temperature=temperature
            )

            # Extract RCA text from response
            rca_text = rca_response.get('rca', '')

            # Parse and structure RCA
            rca_result = self._parse_rca_response(
                rca_text,
                anomaly_context,
                similar_anomalies
            )

            logger.info("RCA generated successfully")
            return rca_result

        except Exception as e:
            logger.error(f"Error generating RCA: {e}")
            return {
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }

    def _build_rca_prompt(
        self,
        anomaly_context: Dict,
        similar_anomalies: List[Dict]
    ) -> str:
        """
        Build RCA prompt for LLM with application context

        Args:
            anomaly_context: Current anomaly
            similar_anomalies: Similar historical cases

        Returns:
            Formatted prompt string with tech-stack aware context
        """
        # Extract application context from config
        app_config = self.config.get('application', {})
        app_name = app_config.get('name', 'Unknown Application')
        tech_stack = app_config.get('tech_stack', {})
        all_services = app_config.get('services', [])
        env_config = app_config.get('environment', {})
        ops_context = app_config.get('operational_context', {})

        # SERVICE DISCOVERY: Get service-specific context
        detected_service = anomaly_context.get('service') or anomaly_context.get('metadata', {}).get('service')
        service_context = self._get_service_context(detected_service, all_services) if detected_service else None

        # Build application context section
        prompt = f"""You are an expert Site Reliability Engineer analyzing a system anomaly.

## Application Context

**Application**: {app_name}
**Description**: {app_config.get('description', 'N/A')}
**Environment**: {env_config.get('type', 'unknown').upper()} ({env_config.get('orchestration', 'N/A')})

**Tech Stack**:
- Runtime: {tech_stack.get('runtime', 'N/A')}
- Languages: {', '.join(tech_stack.get('languages', []))}
- Frameworks: {', '.join(tech_stack.get('frameworks', []))}
- Infrastructure: {', '.join(tech_stack.get('infrastructure', []))}

**Monitored Services**:
"""
        # Highlight the affected service first if detected
        if service_context:
            prompt += f"\n**🎯 AFFECTED SERVICE** (focus analysis here):\n"
            prompt += f"- **{service_context['name']}** ({service_context.get('port', 'N/A')}): {service_context.get('description', 'N/A')}\n"
            prompt += f"  Technology: {service_context.get('technology', 'N/A')}\n"
            if service_context.get('common_issues'):
                prompt += f"  Known Issues: {', '.join(service_context['common_issues'])}\n"
            prompt += "\nOther Services:\n"

        # Add other services
        services_to_show = [s for s in all_services if not service_context or s['name'] != service_context['name']]
        for svc in services_to_show:
            prompt += f"- {svc['name']} ({svc.get('port', 'N/A')}): {svc.get('description', 'N/A')}\n"

        # Add operational context
        if ops_context:
            prompt += f"\n**Operational Patterns**:\n"
            if 'typical_load_patterns' in ops_context:
                prompt += f"- Load Patterns: {', '.join(ops_context['typical_load_patterns'])}\n"
            if 'resource_limits' in ops_context:
                limits = ops_context['resource_limits']
                prompt += f"- Resources: {limits.get('cpu_cores', 'N/A')} CPU cores, {limits.get('memory_gb', 'N/A')}GB RAM\n"

        # Current anomaly section
        prompt += f"""
## Current Anomaly

**ID**: {anomaly_context.get('id', 'unknown')}
**Timestamp**: {anomaly_context.get('timestamp', 'unknown')}
**Description**: {anomaly_context.get('description', 'No description')}
**Severity**: {anomaly_context.get('metadata', {}).get('severity', 'unknown')}
**Anomaly Score**: {anomaly_context.get('anomaly_score', 0):.4f}

**Metrics**:
"""

        # Add feature details
        features = anomaly_context.get('features', {})
        if features:
            prompt += f"""
- CPU Utilization: {features.get('cpu_utilization', 'N/A')}%
- Memory Utilization: {features.get('memory_utilization', 'N/A')}%
- System Load (1m): {features.get('load1', 'N/A')}
- Goroutines: {features.get('goroutines', 'N/A')}
- Memory Allocated: {features.get('memstats_alloc_bytes', 'N/A')} bytes
"""

        # Add similar cases if available
        if similar_anomalies:
            prompt += f"\n## Similar Historical Cases\n\n"
            for i, similar in enumerate(similar_anomalies[:3], 1):
                similarity = similar.get('similarity', 0)
                desc = similar.get('description', 'No description')
                prompt += f"{i}. [{similarity:.2%} similar] {desc}\n"

        # Request structured analysis with tech-stack specific guidance
        frameworks_str = ', '.join(tech_stack.get('frameworks', ['the application']))

        prompt += f"""

## Required Analysis

IMPORTANT: Provide analysis specific to {frameworks_str} running in {tech_stack.get('runtime', 'containerized environment')}.
Focus on issues relevant to the technology stack listed above.

Please provide a comprehensive root cause analysis with:

1. **Root Cause**: What is the most likely root cause specific to this tech stack?
2. **Contributing Factors**: What factors in THIS environment may have contributed?
3. **Impact Assessment**: Potential impact on the {', '.join(tech_stack.get('frameworks', ['services']))}
4. **Remediation Steps**: Tech-stack specific steps (e.g., Flask/FastAPI tuning, Docker optimization)
5. **Prevention**: How to prevent recurrence in THIS environment

Keep analysis concise (250-300 words), actionable, and specific to the technology stack.
Avoid generic advice - focus on {', '.join(tech_stack.get('languages', ['Python']))} and Docker containerized deployments.
"""

        return prompt

    def _parse_rca_response(
        self,
        rca_text: str,
        anomaly_context: Dict,
        similar_anomalies: List[Dict]
    ) -> Dict:
        """
        Parse and structure RCA response

        Args:
            rca_text: Raw RCA text from LLM
            anomaly_context: Original anomaly context
            similar_anomalies: Similar cases

        Returns:
            Structured RCA result
        """
        return {
            'success': True,
            'anomaly_id': anomaly_context.get('id'),
            'timestamp': datetime.now().isoformat(),
            'rca_text': rca_text,
            'anomaly_context': {
                'description': anomaly_context.get('description'),
                'severity': anomaly_context.get('metadata', {}).get('severity'),
                'score': anomaly_context.get('anomaly_score')
            },
            'similar_cases': [
                {
                    'description': case.get('description'),
                    'similarity': case.get('similarity', 0)
                }
                for case in similar_anomalies[:3]
            ],
            'metadata': {
                'model': self.config.get('rag', {}).get('model', 'sonar'),
                'num_similar_cases': len(similar_anomalies),
                'vector_store_path': self.vector_store_path
            }
        }

    def get_auto_rca(self, anomaly_context: Dict) -> Dict:
        """
        One-step auto-RCA: query similar + generate analysis

        Args:
            anomaly_context: Detected anomaly context

        Returns:
            Complete RCA result with similar cases and analysis
        """
        logger.info(f"Auto-RCA for anomaly: {anomaly_context.get('id')}")

        # Check if RCA is enabled
        if not self.config.get('rag', {}).get('auto_rca', True):
            logger.info("Auto-RCA is disabled in config")
            return {
                'success': False,
                'error': 'Auto-RCA disabled in configuration'
            }

        # Get similar anomalies
        top_k = self.config.get('rag', {}).get('num_similar', 3)
        similar_anomalies = self.query_similar_anomalies(
            anomaly_context,
            top_k=top_k
        )

        # Generate RCA
        rca_result = self.generate_rca(anomaly_context, similar_anomalies)

        return rca_result

    def format_rca_for_display(self, rca_result: Dict) -> str:
        """
        Format RCA result for console/alert display

        Args:
            rca_result: RCA result dictionary

        Returns:
            Formatted string for display
        """
        if not rca_result.get('success'):
            return f"❌ RCA Generation Failed: {rca_result.get('error', 'Unknown error')}"

        output = []
        output.append("\n" + "=" * 70)
        output.append("🔍 ROOT CAUSE ANALYSIS")
        output.append("=" * 70)

        # Anomaly info
        context = rca_result.get('anomaly_context', {})
        output.append(f"\nAnomaly ID: {rca_result.get('anomaly_id')}")
        output.append(f"Description: {context.get('description')}")
        output.append(f"Severity: {context.get('severity', 'unknown').upper()}")
        output.append(f"Score: {context.get('score', 0):.4f}")

        # Similar cases
        similar = rca_result.get('similar_cases', [])
        if similar:
            output.append(f"\nSimilar Cases Found: {len(similar)}")
            for i, case in enumerate(similar, 1):
                sim_score = case.get('similarity', 0)
                desc = case.get('description', 'N/A')
                output.append(f"  {i}. [{sim_score:.1%}] {desc}")

        # RCA text
        output.append("\n" + "-" * 70)
        output.append("Analysis:")
        output.append("-" * 70)
        output.append(rca_result.get('rca_text', 'No analysis available'))

        output.append("\n" + "=" * 70)
        output.append(f"Generated: {rca_result.get('timestamp')}")
        output.append("=" * 70)

        return "\n".join(output)

    def _get_service_context(self, service_name: str, services_list: List[Dict]) -> Optional[Dict]:
        """
        Get service-specific context for detected service (SERVICE DISCOVERY)

        Args:
            service_name: Detected service name from anomaly
            services_list: List of all configured services

        Returns:
            Service context dict or None if not found
        """
        for svc in services_list:
            if svc.get('name') == service_name:
                logger.info(f"🎯 Service discovered: {service_name}")
                return svc

        logger.warning(f"Service '{service_name}' not found in config, using generic context")
        return None


def main():
    """Test RAG client"""
    import yaml

    # Load config
    config_path = Path(__file__).parent / 'config.yaml'
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    # Initialize client (RAGPipeline will be imported inside __init__)
    print("Initializing RAG Client...")
    client = RAGClient(config=config)

    # Test with sample anomaly context (with service discovery)
    test_context = {
        'id': 'test_anomaly_001',
        'timestamp': datetime.now().isoformat(),
        'description': 'High CPU usage (85%)',
        'anomaly_score': -0.15,
        'service': 'node-exporter',  # SERVICE DISCOVERY: Detected service
        'features': {
            'cpu_utilization': 85.3,
            'memory_utilization': 45.2,
            'load1': 4.5,
            'goroutines': 120
        },
        'metadata': {
            'severity': 'high',
            'confidence': 0.85,
            'service': 'node-exporter'
        }
    }

    print("\nTest Anomaly Context:")
    print(f"  Description: {test_context['description']}")
    print(f"  Severity: {test_context['metadata']['severity']}")
    print(f"  CPU: {test_context['features']['cpu_utilization']}%")

    # Query similar anomalies
    print("\nQuerying for similar anomalies...")
    similar = client.query_similar_anomalies(test_context, top_k=3)
    print(f"Found {len(similar)} similar cases")

    for i, case in enumerate(similar, 1):
        print(f"  {i}. [{case.get('similarity', 0):.2%}] {case.get('description')}")

    # Generate RCA
    print("\nGenerating Root Cause Analysis...")
    rca = client.get_auto_rca(test_context)

    # Display formatted RCA
    formatted = client.format_rca_for_display(rca)
    print(formatted)


if __name__ == "__main__":
    main()
