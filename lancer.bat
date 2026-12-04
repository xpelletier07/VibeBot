@echo off
REM Lance VibeBot : crée l'environnement Python au premier lancement, installe/maj les dépendances, démarre le bot.
cd /d "%~dp0"

if not exist ".env" (
    copy ".env.example" ".env" >nul
    echo Fichier .env cree. Ouvre-le, colle ton token Discord, puis relance lancer.bat
    notepad ".env"
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo Creation de l'environnement Python...
    python -m venv .venv || (echo Python introuvable : installe-le depuis python.org en cochant "Add Python to PATH" & pause & exit /b 1)
)

".venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r requirements.txt
".venv\Scripts\python.exe" main.py
pause
