@echo off
REM PlantUML Diagram Generator for Windows
REM Generates PNG and SVG files from all .puml files

echo ========================================
echo PlantUML Diagram Generator
echo ========================================
echo.

REM Check if Java is installed
java -version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Java is not installed or not in PATH
    echo Please install Java from https://www.java.com/
    pause
    exit /b 1
)

echo Java found: OK
echo.

REM Set PlantUML JAR path (adjust if needed)
set PLANTUML_JAR=c:\tools\plantuml.jar

REM Check if PlantUML JAR exists
if not exist "%PLANTUML_JAR%" (
    echo ERROR: PlantUML JAR not found at %PLANTUML_JAR%
    echo.
    echo Please download PlantUML from https://plantuml.com/download
    echo and save it to c:\tools\plantuml.jar
    echo.
    echo Or update the PLANTUML_JAR path in this script.
    pause
    exit /b 1
)

echo PlantUML JAR found: OK
echo.

REM Generate PNG files
echo Generating PNG files...
java -jar "%PLANTUML_JAR%" -tpng *.puml
if %errorlevel% equ 0 (
    echo PNG files generated successfully!
) else (
    echo ERROR: Failed to generate PNG files
)
echo.

REM Generate SVG files
echo Generating SVG files...
java -jar "%PLANTUML_JAR%" -tsvg *.puml
if %errorlevel% equ 0 (
    echo SVG files generated successfully!
) else (
    echo ERROR: Failed to generate SVG files
)
echo.

echo ========================================
echo Generation Complete!
echo ========================================
echo.
echo Output files:
dir /b *.png 2>nul
dir /b *.svg 2>nul
echo.

pause
