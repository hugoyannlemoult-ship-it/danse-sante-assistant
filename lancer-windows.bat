@echo off
rem Ouvre l'Assistant Danse Santé (double-clic). Gardez cette fenêtre ouverte pendant l'utilisation.
chcp 65001 >nul
cd /d "%~dp0"
if not exist "%~dp0assistant\__main__.py" (
  echo Ce fichier doit être lancé depuis le dossier dézippé, pas depuis l'intérieur du ZIP.
  echo Clic droit sur le ZIP, « Extraire tout... », puis relancez ce fichier dans le dossier extrait.
  pause
  exit /b 1
)
if not exist secrets\acces.json (
  echo Lancez d'abord installer-windows.bat.
  pause
  exit /b 1
)
rem Le navigateur s'ouvre deux secondes plus tard, le temps que l'appli démarre.
start "" cmd /c "timeout /t 2 >nul & start http://localhost:8000/"
py -3 -m assistant serveur donnees\mars-2027\priorites.toml
pause
