"""
Generate PlantUML rendering URLs for all .puml files in the diagrams directory.
These URLs can be used to view diagrams online or embed them in documentation.
"""

import zlib
import base64
import string
from pathlib import Path


def plantuml_encode(plantuml_text):
    """
    Encode PlantUML text to URL-safe format using the PlantUML encoding scheme.

    Args:
        plantuml_text: String containing PlantUML diagram source

    Returns:
        Encoded string suitable for PlantUML URL
    """
    # Compress using zlib
    compressed = zlib.compress(plantuml_text.encode('utf-8'))[2:-4]

    # PlantUML uses a custom base64 encoding
    plantuml_alphabet = string.digits + string.ascii_uppercase + string.ascii_lowercase + '-_'
    base64_alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'

    # Standard base64 encoding
    b64 = base64.b64encode(compressed).decode('ascii')

    # Translate to PlantUML alphabet
    trans = str.maketrans(base64_alphabet, plantuml_alphabet)

    return b64.translate(trans)


def generate_urls(diagrams_dir='.'):
    """
    Generate PlantUML URLs for all .puml files in the directory.

    Args:
        diagrams_dir: Path to directory containing .puml files
    """
    diagrams_path = Path(diagrams_dir)
    puml_files = sorted(diagrams_path.glob('*.puml'))

    if not puml_files:
        print("No .puml files found in the directory")
        return

    print("=" * 80)
    print("PlantUML Diagram URLs")
    print("=" * 80)
    print()

    # Different server options
    servers = {
        'PlantUML.com (PNG)': 'https://www.plantuml.com/plantuml/png/',
        'PlantUML.com (SVG)': 'https://www.plantuml.com/plantuml/svg/',
        'PlantUML.com (TXT)': 'https://www.plantuml.com/plantuml/txt/',
    }

    for puml_file in puml_files:
        print(f"📄 {puml_file.name}")
        print("-" * 80)

        # Read the file
        with open(puml_file, 'r', encoding='utf-8') as f:
            content = f.read()

        # Encode the content
        encoded = plantuml_encode(content)

        # Generate URLs for different formats
        for server_name, server_url in servers.items():
            url = f"{server_url}{encoded}"
            print(f"  {server_name:25} {url}")

        print()

    print("=" * 80)
    print("How to use these URLs:")
    print("  1. Copy any URL and paste it in your browser to view the diagram")
    print("  2. Use PNG URLs in Word documents (Insert > Pictures > From Online)")
    print("  3. Use SVG URLs for high-quality vector graphics")
    print("  4. Use TXT URLs to see the rendered ASCII art version")
    print("=" * 80)


if __name__ == '__main__':
    # Run from the diagrams directory
    generate_urls('.')
