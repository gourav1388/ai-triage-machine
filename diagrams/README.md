# Architecture Diagrams

This directory contains PlantUML diagrams documenting the complete system architecture for the Generative AI Performance Engineering project.

## Diagrams

1. **system-architecture.puml** - Complete system architecture showing all components, containers, ports, and technology stack
2. **data-flow.puml** - Step-by-step data flow from metric collection → anomaly detection → RCA → user query
3. **component-interaction.puml** - Sequence diagram showing API calls and component interactions
4. **tech-stack-layers.puml** - Technology stack organized by architectural layers

## Rendering PlantUML Diagrams

### Option 1: Online Rendering (Easiest)
1. Visit http://www.plantuml.com/plantuml/uml/
2. Copy the contents of any `.puml` file
3. Paste into the online editor
4. Download as PNG or SVG

### Option 2: VS Code Extension (Recommended for Development)
1. Install the "PlantUML" extension by jebbs
2. Install Java (already installed: Java 24.0.1)
3. Open any `.puml` file in VS Code
4. Press `Alt+D` to preview
5. Right-click diagram → Export to PNG/SVG

### Option 3: Command Line (Batch Processing)
1. Download PlantUML JAR from https://plantuml.com/download
2. Save to `c:\tools\plantuml.jar` (or update path in script)
3. Run the export script:

**Windows:**
```batch
cd diagrams
generate-diagrams.bat
```

**Linux/Mac:**
```bash
cd diagrams
chmod +x generate-diagrams.sh
./generate-diagrams.sh
```

### Option 4: Docker (No Installation Required)
```bash
# Export all diagrams to PNG
docker run --rm -v "%cd%:/data" plantuml/plantuml:latest -tpng /data/*.puml

# Export all diagrams to SVG
docker run --rm -v "%cd%:/data" plantuml/plantuml:latest -tsvg /data/*.puml
```

## Output Files

After rendering, you'll have:
- `system-architecture.png` / `system-architecture.svg`
- `data-flow.png` / `data-flow.svg`
- `component-interaction.png` / `component-interaction.svg`
- `tech-stack-layers.png` / `tech-stack-layers.svg`

## Including in Dissertation

### LaTeX
```latex
\begin{figure}[h]
    \centering
    \includegraphics[width=\textwidth]{diagrams/system-architecture.png}
    \caption{System Architecture}
    \label{fig:system-architecture}
\end{figure}
```

### Word/Google Docs
1. Export diagrams as PNG or SVG
2. Insert → Image → Select diagram file
3. Add caption and reference

## Diagram Descriptions

### System Architecture
Shows the complete containerized architecture with:
- 9 Docker services (Prometheus, Grafana, PostgreSQL, RCA Service, Flask, FastAPI, Node Exporter, Loki, Promtail)
- Port mappings and network connections
- Technology stack for each component
- Data flow arrows between services
- Legend with port summary

**Use in Dissertation:** Chapter 3 (Methodology) or Chapter 4 (Implementation)

### Data Flow
Activity diagram showing step-by-step flow:
1. Metric collection (Prometheus scraping)
2. Log collection (Promtail → Loki)
3. Anomaly detection (Isolation Forest)
4. RAG retrieval (ChromaDB)
5. RCA generation (Perplexity API)
6. Storage (PostgreSQL)
7. Natural language query (Chat interface)

**Use in Dissertation:** Chapter 3 (Methodology) - explains the workflow

### Component Interaction
Sequence diagram showing:
- API calls between components
- Request/response formats
- Timing of operations
- Data formats (JSON, PromQL, SQL)
- Five phases: Collection, Detection, RCA, Visualization, Query

**Use in Dissertation:** Chapter 4 (Implementation) - technical details

### Tech Stack Layers
Layered architecture diagram showing:
- Presentation Layer (Grafana, HTML/CSS/JS)
- Application Layer (FastAPI, Flask, Uvicorn)
- AI/ML Layer (Scikit-learn, ChromaDB, Perplexity, Transformers)
- Data Layer (PostgreSQL, Prometheus, Loki)
- Monitoring Layer (Prometheus, Promtail, Node Exporter)
- Infrastructure Layer (Docker, Docker Compose)

**Use in Dissertation:** Chapter 4 (Implementation) - technology choices

## Customization

To modify diagrams:
1. Edit the `.puml` files in any text editor
2. Use PlantUML syntax (see https://plantuml.com/)
3. Re-render using any of the methods above

## Tips for Dissertation

1. **High Resolution:** Export as PNG at 300 DPI for print quality
2. **Vector Format:** Use SVG for scalable diagrams (recommended for digital submission)
3. **Consistency:** All diagrams use the same color scheme and styling
4. **Captions:** Add detailed captions explaining each diagram
5. **References:** Reference specific components in text (e.g., "As shown in Figure 3.2, the RCA Service...")

## Color Scheme

- **Red (#E6522C):** Prometheus/monitoring components
- **Orange (#F46800):** Grafana/visualization
- **Blue (#336791):** PostgreSQL/database
- **Teal (#3776AB):** Python/application services
- **Cyan (#00A3D9):** Loki/logging
- **Green (#10A37F):** AI/ML components

## Troubleshooting

### Error: "Cannot find PlantUML"
- Ensure Java is installed: `java -version`
- Download PlantUML JAR from official website
- Update path in scripts

### Error: "Graphviz not found"
- PlantUML requires Graphviz for some diagrams
- Download from https://graphviz.org/download/
- Add to PATH environment variable

### Diagram too large
- Use `-Xmx2g` flag to increase Java memory
- Example: `java -Xmx2g -jar plantuml.jar diagram.puml`

### Blurry PNG output
- Use `-tsvg` for vector output instead
- Or increase DPI: add `skinparam dpi 300` in .puml file

## Additional Resources

- PlantUML Documentation: https://plantuml.com/
- PlantUML Cheat Sheet: https://ogom.github.io/draw_uml/plantuml/
- Real World PlantUML: https://real-world-plantuml.com/
- PlantUML Forum: https://forum.plantuml.net/
