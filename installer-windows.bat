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

echo Module Python pour composer les musiques...
py -3 -m pip install --user --quiet numpy

if exist videos\styles\package.json (
  echo Styles de pubs vidéo : installation des modules, cela peut prendre quelques minutes...
  pushd videos\styles
  call npm install --no-audit --no-fund || goto erreur
  rem Les images des pubs sont dessinées par Edge, déjà présent. Chromium n'est téléchargé que si Edge ne marche pas.
  echo Essai du moteur vidéo...
  node rendre.mjs --essai >nul 2>nul || call npx playwright install chromium
  popd
) else (
  echo Les styles de pubs vidéo ne sont pas encore dans ce dossier : la génération sera indisponible.
)

rem IA locale, facultative : elle écrit les idées de pub sur cet ordinateur (config\ia.toml).
where ollama >nul 2>nul && ollama show gemma3:4b >nul 2>nul && goto ia_finie
echo.
echo L'IA locale écrit des idées de textes pour les pubs. Elle est gratuite et marche sans Internet,
echo mais demande un téléchargement d'environ 3,3 Go, plus Ollama. L'appli marche aussi sans elle.
choice /c ON /m "Installer l'IA locale (O = oui, N = non)"
if errorlevel 2 goto ia_finie
where ollama >nul 2>nul || winget install -e --id Ollama.Ollama --accept-package-agreements --accept-source-agreements
rem Ollama vient peut-être d'être installé : son dossier n'est pas encore dans le PATH de cette fenêtre.
set "PATH=%PATH%;%LOCALAPPDATA%\Programs\Ollama"
ollama pull gemma3:4b || echo L'IA n'a pas pu être installée. L'appli marche sans elle ; relancez ce fichier pour réessayer.
:ia_finie

if not exist secrets\acces.json (
  echo.
  echo Choisissez le mot de passe de l'appli : 8 caractères au moins. Tapez-le deux fois.
  py -3 -m assistant mot-de-passe || goto erreur
)

echo.
echo  === Vérification ===
set BLOQUE=0
ffmpeg -version >nul 2>nul && (echo   OK      FFmpeg, pour toutes les vidéos) || (echo   ECHEC   FFmpeg : aucune vidéo ne pourra être fabriquée& set BLOQUE=1)
py -3 -c "import numpy" >nul 2>nul && (echo   OK      Musiques sur mesure) || (echo   ECHEC   Musiques sur mesure : les musiques enregistrées seront utilisées& set BLOQUE=1)
if exist videos\styles\rendre.mjs (
  pushd videos\styles
  node rendre.mjs --essai >nul 2>nul && (echo   OK      Pubs animées) || (echo   ECHEC   Pubs animées : le moteur vidéo ne démarre pas& set BLOQUE=1)
  popd
)
if "%BLOQUE%"=="1" (
  echo.
  echo Un élément ne marche pas. Si Windows a affiché « une partie de cette application a été bloquée »,
  echo lisez docs\installation-windows.md. Le reste de l'appli fonctionne.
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
