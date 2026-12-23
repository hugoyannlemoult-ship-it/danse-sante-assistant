@echo off
rem Installation de l'Assistant Danse Santé sur Windows 10 ou 11 (double-clic).
rem Installe ce qui manque avec winget (fourni avec Windows), puis prépare l'appli.
rem Si Windows bloque ce fichier ou un programme : docs\installation-windows.md
chcp 65001 >nul
cd /d "%~dp0"
if not exist "%~dp0assistant\__main__.py" (
  echo Ce fichier doit être lancé depuis le dossier dézippé, pas depuis l'intérieur du ZIP.
  echo Clic droit sur le ZIP, « Extraire tout... », puis relancez ce fichier dans le dossier extrait.
  pause
  exit /b 1
)
echo.
echo  === Installation de l'Assistant Danse Santé ===
echo.

where winget >nul 2>nul || (
  echo winget est introuvable. Installez « Programme d'installation d'application »
  echo depuis le Microsoft Store, puis relancez ce fichier.
  pause
  exit /b 1
)

set RELANCER=0
rem Python 3.11 ou plus est nécessaire (le lanceur « py » choisit la version la plus récente).
py -3 -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>nul || (
  echo Installation de Python...
  winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
  set RELANCER=1
)
rem FFmpeg sert à la page « Montage ». Tout le reste de l'appli marche sans lui.
where ffmpeg >nul 2>nul || (
  echo Installation de FFmpeg...
  rem S'il ne s'installe pas, on continue : seul le montage en a besoin.
  winget install -e --id Gyan.FFmpeg --accept-package-agreements --accept-source-agreements && set RELANCER=1
)
if "%RELANCER%"=="1" (
  echo.
  echo Des programmes viennent d'être installés. Fermez cette fenêtre,
  echo puis double-cliquez à nouveau sur installer-windows.bat pour terminer.
  pause
  exit /b 0
)

if not exist secrets\acces.json (
  echo.
  echo Choisissez le mot de passe de l'appli : 8 caractères au moins. Tapez-le deux fois.
  py -3 -m assistant mot-de-passe || goto erreur
)

echo.
echo  === Vérification ===
py -3 -c "import assistant.web" && (echo   OK      Calendrier, agenda, conseils et vidéos prêtes) || goto erreur
ffmpeg -version >nul 2>nul && (echo   OK      Montage de vos propres vidéos) || (
  echo   ECHEC   Montage de vos propres vidéos : FFmpeg ne démarre pas. Le reste de l'appli fonctionne.
  echo           Si Windows a affiché « une partie de cette application a été bloquée », lisez docs\installation-windows.md
)

echo.
echo Installation terminée. Double-cliquez sur lancer-windows.bat pour ouvrir l'appli.
pause
exit /b 0

:erreur
echo.
echo Une étape a échoué : copiez le message ci-dessus et envoyez-le à Hugo.
pause
exit /b 1
