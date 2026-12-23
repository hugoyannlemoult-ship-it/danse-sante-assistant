@echo off
rem Relie la Page Facebook et le compte Instagram (double-clic). Guide : docs\publication-reseaux.md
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
py -3 -m assistant relier-reseaux
pause
