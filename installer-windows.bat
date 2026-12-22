@echo off
rem Installation de l'Assistant Danse Santé sur Windows 10 ou 11 (double-clic).
rem Installe ce qui manque avec winget (fourni avec Windows), puis prépare l'appli.
chcp 65001 >nul
cd /d "%~dp0"
echo.
echo  === Installation de l'Assistant Danse Santé ===
echo.

set RELANCER=0
where py >nul 2>nul || (
  echo Installation de Python...
  winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
  set RELANCER=1
)
where node >nul 2>nul || (
  echo Installation de Node.js...
  winget install -e --id OpenJS.NodeJS.LTS --accept-package-agreements --accept-source-agreements
  set RELANCER=1
)
where ffmpeg >nul 2>nul || (
  echo Installation de FFmpeg...
  winget install -e --id Gyan.FFmpeg --accept-package-agreements --accept-source-agreements
  set RELANCER=1
)
if "%RELANCER%"=="1" (
  echo.
  echo Des programmes viennent d'être installés. Fermez cette fenêtre,
  echo puis double-cliquez à nouveau sur installer-windows.bat pour terminer.
  pause
  exit /b 0
)

echo Modules Python pour la musique des pubs générées...
py -3 -m pip install --user --quiet numpy || goto erreur

if exist videos\styles\package.json (
  echo Styles de pubs vidéo : installation des modules, cela peut prendre quelques minutes...
  pushd videos\styles
  call npm install --no-audit --no-fund || goto erreur
  call npx playwright install chromium || goto erreur
  popd
) else (
  echo Les styles de pubs vidéo ne sont pas encore dans ce dossier : la génération sera indisponible.
)

if not exist secrets\acces.json (
  echo.
  echo Choisissez le mot de passe de l'appli : 8 caractères au moins.
  py -3 -m assistant mot-de-passe || goto erreur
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
