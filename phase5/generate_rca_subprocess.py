"""
Standalone RCA Generator for Subprocess Execution
==================================================

This script is called as a subprocess to generate RCA without DLL loading issues.
It reads anomaly context from stdin and writes RCA result to stdout as JSON.

Usage:
    python generate_rca_subprocess.py < anomaly_context.json > rca_result.json
"""

import sys
import json
import os
from pathlib import Path

# Set UTF-8 encoding for stdout/stderr to handle unicode characters
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

# Suppress logging to avoid encoding issues
os.environ['PYTHONIOENCODING'] = 'utf-8'

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# IMPORTANT: Do NOT import RAGClient at module level
# This avoids ChromaDB DLL loading issues on Windows
# Import it inside the main() function instead
import yaml
import logging

# Configure logging to use UTF-8 and suppress noisy output
logging.basicConfig(
    level=logging.WARNING,  # Only show warnings and errors
    format='%(message)s',
    handlers=[logging.StreamHandler(sys.stderr)]
)

def main():
    try:
        # Import RAGClient here to avoid DLL loading issues at module import time
        from phase5.rag_client import RAGClient

        # Read anomaly context from stdin
        anomaly_context = json.load(sys.stdin)

        # Load config
        config_path = project_root / 'phase5' / 'config.yaml'
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        # Suppress stdout during RAG initialization (redirect prints to stderr)
        stdout_backup = sys.stdout
        sys.stdout = sys.stderr

        try:
            # Initialize RAG client (prints will go to stderr)
            rag_client = RAGClient(config=config)
        finally:
            # Restore stdout
            sys.stdout = stdout_backup

        # Generate RCA (also suppress prints)
        sys.stdout = sys.stderr
        try:
            rca_result = rag_client.get_auto_rca(anomaly_context=anomaly_context)
        finally:
            sys.stdout = stdout_backup

        # Output result as JSON to stdout (flush to ensure it's written)
        json.dump(rca_result, sys.stdout, ensure_ascii=False)
        sys.stdout.write('\n')
        sys.stdout.flush()
        sys.exit(0)

    except Exception as e:
        # Output error as JSON to stdout
        error_result = {
            "error": str(e),
            "rca_text": None,
            "similar_cases_count": 0
        }
        json.dump(error_result, sys.stdout, ensure_ascii=False)
        sys.stdout.write('\n')
        sys.stdout.flush()
        sys.exit(1)

if __name__ == "__main__":
    main()
