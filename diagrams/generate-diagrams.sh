#!/bin/bash
# PlantUML Diagram Generator for Linux/Mac
# Generates PNG and SVG files from all .puml files

echo "========================================"
echo "PlantUML Diagram Generator"
echo "========================================"
echo

# Check if Java is installed
if ! command -v java &> /dev/null; then
    echo "ERROR: Java is not installed or not in PATH"
    echo "Please install Java from https://www.java.com/"
    exit 1
fi

echo "Java found: OK"
echo

# Set PlantUML JAR path (adjust if needed)
PLANTUML_JAR="/usr/local/bin/plantuml.jar"

# Alternative paths to check
if [ ! -f "$PLANTUML_JAR" ]; then
    if [ -f "$HOME/plantuml.jar" ]; then
        PLANTUML_JAR="$HOME/plantuml.jar"
    elif [ -f "./plantuml.jar" ]; then
        PLANTUML_JAR="./plantuml.jar"
    fi
fi

# Check if PlantUML JAR exists
if [ ! -f "$PLANTUML_JAR" ]; then
    echo "ERROR: PlantUML JAR not found at $PLANTUML_JAR"
    echo
    echo "Please download PlantUML from https://plantuml.com/download"
    echo "and save it to one of these locations:"
    echo "  - /usr/local/bin/plantuml.jar"
    echo "  - $HOME/plantuml.jar"
    echo "  - ./plantuml.jar (current directory)"
    echo
    echo "Or update the PLANTUML_JAR path in this script."
    exit 1
fi

echo "PlantUML JAR found: OK"
echo

# Generate PNG files
echo "Generating PNG files..."
java -jar "$PLANTUML_JAR" -tpng *.puml
if [ $? -eq 0 ]; then
    echo "PNG files generated successfully!"
else
    echo "ERROR: Failed to generate PNG files"
fi
echo

# Generate SVG files
echo "Generating SVG files..."
java -jar "$PLANTUML_JAR" -tsvg *.puml
if [ $? -eq 0 ]; then
    echo "SVG files generated successfully!"
else
    echo "ERROR: Failed to generate SVG files"
fi
echo

echo "========================================"
echo "Generation Complete!"
echo "========================================"
echo
echo "Output files:"
ls -1 *.png 2>/dev/null
ls -1 *.svg 2>/dev/null
echo
