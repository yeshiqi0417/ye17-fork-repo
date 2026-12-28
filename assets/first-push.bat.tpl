@echo off
chcp 65001 >nul
rem ============================================================
rem  ye17-fork-repo / first-push.bat template
rem  Use ONLY when the non-interactive push failed (no stored
rem  GitHub credential yet). Replace <REPO_DIR> / <BRAND_BRANCH>.
rem ============================================================
setlocal
cd /d "%~dp0<REPO_DIR>"

git remote -v
echo.
echo Pushing <BRAND_BRANCH> to your fork.
echo A GitHub sign-in window may pop up - finish it in the browser.
git push -u origin <BRAND_BRANCH>
if errorlevel 1 (
  echo.
  echo Push failed. Make sure your proxy client is running, then run this file again.
  pause
  exit /b 1
)
git push origin --tags
echo.
echo Done. Next: open your repo Settings and set Default branch to <BRAND_BRANCH>.
pause
