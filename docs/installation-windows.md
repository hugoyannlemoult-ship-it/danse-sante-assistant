# Installer sur Windows, et débloquer l'installation

## 1. Débloquer le ZIP avant de l'extraire

Windows 11 marque les fichiers venus d'Internet. Le **Contrôle intelligent des applications**
bloque alors `installer-windows.bat`, sans proposer « Exécuter quand même ». Si vous faites
confiance au ZIP, téléchargé depuis le dépôt du projet :

1. Clic droit sur le ZIP → **Propriétés**.
2. En bas de l'onglet **Général**, cocher **Débloquer**, puis **OK**.
3. Clic droit sur le ZIP → **Extraire tout…**.
4. Double-cliquer sur `installer-windows.bat` dans le dossier extrait.

Si le dossier a déjà été extrait, le supprimer et recommencer : débloquer le ZIP ne change
rien aux fichiers déjà sortis. Garder de côté `secrets`, `medias` et `generations` s'ils existent.

La case n'apparaît pas ? Le ZIP n'est pas marqué, il n'y a rien à débloquer.

## 2. Ce qui peut encore être bloqué ensuite

Pour chaque programme, Windows demande à Microsoft s'il est connu et sûr. Sans réponse claire,
il laisse passer ce qui est **signé** et bloque le reste. Signatures relevées le 23 décembre 2026
sur les fichiers Windows officiels :

| Élément | Signé ? | S'il est bloqué |
|---|---|---|
| Python | Oui | Peu probable |
| Node.js | Oui | Peu probable |
| Ollama (IA locale, facultative) | Oui, l'installateur | L'appli marche sans |
| Navigateur qui dessine les pubs | Edge : signé par Microsoft. Le Chromium de Playwright ne l'est **pas** | L'appli utilise Edge en premier |
| numpy (musiques sur mesure) | **Non** | Les musiques enregistrées prennent le relais |
| FFmpeg | **Non** | Aucune vidéo, montée ou générée, ne peut être fabriquée |

« Non signé » ne veut pas dire bloqué : FFmpeg et numpy sont très répandus, et Microsoft les
connaît peut-être. Seul un essai sur l'ordinateur le dit. À la fin, `installer-windows.bat`
vérifie chaque élément et affiche **OK** ou **ECHEC**.

## 3. Si FFmpeg est bloqué

Windows ne permet pas d'autoriser un seul programme. Il reste deux choix :

- utiliser l'appli sur un ordinateur où ce contrôle est désactivé (le calendrier et les textes
  marchent partout) ;
- désactiver le contrôle : **Sécurité Windows → Contrôle des applications et du navigateur →
  Contrôle intelligent des applications**. Cela réduit la protection de **tout** l'ordinateur :
  c'est à son propriétaire d'en décider. Les versions récentes de Windows 11 permettent de le
  réactiver ensuite, mais sur les plus anciennes il faut réinstaller Windows. La version 24H2 a
  aussi un défaut connu qui peut empêcher de le réactiver.

Les scripts du projet ne contournent jamais cette protection.

## Sources

- [Microsoft : le contrôle a bloqué un fichier à l'extension dangereuse](https://support.microsoft.com/en-us/topic/smart-app-control-has-blocked-an-app-with-a-dangerous-file-extension-60343058-66f2-4548-b978-e484e13abe89)
- [Microsoft : questions fréquentes](https://support.microsoft.com/en-us/topic/what-is-smart-app-control-285ea03d-fa88-4d56-882e-6698afdb7003)
- [Text/Plain : Smart App Control (avril 2026)](https://textslashplain.com/2026/04/28/smart-app-control/)
- [ghacks : réactivation impossible après une mise à jour (octobre 2026)](https://www.ghacks.net/2026/10/17/microsoft-confirms-windows-11-kb5127648-update-can-block-users-from-turning-on-smart-app-control/)
