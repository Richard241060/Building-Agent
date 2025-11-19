#!/bin/bash

# GitHub Repository Setup Script

echo "============================================================"
echo "GitHub Repository Setup for Building Agent"
echo "============================================================"

# Repository Verzeichnis
cd E:/Building_Agent

# Git initialisieren
git init

# .gitignore erstellen
cat > .gitignore << EOL
# Environments
.env
*.env
venv/
env/

# Logs
logs/
*.log

# Python cache
__pycache__/
*.pyc

# Backup files
*_backup.py

# IDE settings
.vscode/
.idea/

# Temporary files
*.tmp
*.bak

# MacOS system files
.DS_Store
EOL

# Alle Dateien stagen
git add .

# Initialer Commit
git commit -m "Initial commit: Building Agent BA1.0"

# Branch zu main umbenennen
git branch -M main

# Remote Repository URL (bitte vor dem Push anpassen)
REPO_URL="https://github.com/Richard241060/Building-Agent.git"

# Remote hinzufügen
git remote add origin "$REPO_URL"

echo "============================================================"
echo "Repository ist bereit zum Pushen!"
echo "Führe den folgenden Befehl aus:"
echo "git push -u origin main"
echo "============================================================"
