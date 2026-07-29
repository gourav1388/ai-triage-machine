# PlantUML Diagram URLs

This document explains how to generate shareable URLs for all PlantUML diagrams.

## Quick Method (Recommended)

### For Each Diagram:

1. **Open the PlantUML Online Server**: https://www.plantuml.com/plantuml/uml/
2. **Copy the entire content** from one of these files:
   - `system-architecture.puml`
   - `data-flow.puml`
   - `component-interaction.puml`
   - `tech-stack-layers.puml`
3. **Paste it** into the text box on the website
4. **The URL will automatically update** in your browser's address bar
5. **Copy that URL** - it contains the encoded diagram

### URL Formats:

Once you have the encoded part, you can use these formats:

- **PNG (for Word/PowerPoint)**: `https://www.plantuml.com/plantuml/png/[ENCODED]`
- **SVG (for high quality)**: `https://www.plantuml.com/plantuml/svg/[ENCODED]`
- **ASCII Text**: `https://www.plantuml.com/plantuml/txt/[ENCODED]`

## Using in Your Report

### Option 1: Insert as Online Picture (Word)

1. In Word, go to `Insert` → `Pictures` → `Online Pictures`
2. Paste the PNG URL
3. The diagram will be inserted directly

### Option 2: Download First, Then Insert

1. Open the PNG URL in your browser
2. Right-click on the image → Save Image As
3. Save to your `diagrams/` folder
4. Insert the local file in Word

### Option 3: Use VS Code Extension

If you have the PlantUML extension installed:

1. Open any `.puml` file
2. Press `Ctrl+Shift+P` (Command Palette)
3. Type: `PlantUML: Generate URL`
4. The URL will be copied to your clipboard

## Diagram Files in This Project

| File | Description |
|------|-------------|
| `system-architecture.puml` | Complete 9-container system architecture with all components |
| `data-flow.puml` | End-to-end data flow from metric collection to RCA generation |
| `component-interaction.puml` | Sequence diagram showing component interactions |
| `tech-stack-layers.puml` | Technology stack organized by architectural layers |

## Alternative: Export to PNG Locally

If you prefer to export diagrams locally instead of using URLs:

### Using VS Code PlantUML Extension:

1. Open any `.puml` file
2. Press `Alt+D` to preview
3. In the preview window, click the save icon
4. Choose PNG or SVG format
5. Save to the `diagrams/` folder

### Using Command Line (if you have PlantUML JAR):

```bash
cd diagrams
java -jar plantuml.jar -tpng *.puml
```

This will create PNG files for all diagrams.

## For Your Mid-Semester Report

I recommend:

1. **Generate PNG files** from all 4 diagrams
2. **Save them** in the `diagrams/` folder with names like:
   - `system-architecture.png`
   - `data-flow.png`
   - `component-interaction.png`
   - `tech-stack-layers.png`
3. **Insert these PNG files** directly into your Word document
4. This ensures the diagrams work even offline

## Troubleshooting

**If Alt+D doesn't work:**
- Try `Ctrl+Shift+P` → "PlantUML: Preview Current Diagram"
- Or use the online editor method above

**If diagrams show errors:**
- All syntax errors have been fixed in the latest version
- Make sure you're using the corrected `.puml` files

**File size too large for Word:**
- Use SVG format instead of PNG for smaller file sizes
- Or reduce diagram complexity by splitting into multiple diagrams
