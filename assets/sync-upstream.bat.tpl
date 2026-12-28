@echo off
chcp 65001 >nul
rem ============================================================
rem  ye17-fork-repo / sync-upstream.bat template
rem  Replace <BRAND_BRANCH> and (if needed) main / upstream/main.
rem  Place this file in the ROOT folder of the git repo as sync-upstream.bat.
rem  Do NOT switch to main in this script: the file only lives on the brand
rem  branch, and switching away makes cmd fail with "The batch file cannot be found."
rem  Update local main in place with `git fetch upstream main:main` instead.
rem ============================================================
setlocal
cd /d "%~dp0"

git switch <BRAND_BRANCH> || goto err
git fetch upstream || goto err
git fetch upstream main:main || goto err
git push origin main || goto err
git rebase main || goto conflict
git push --force-with-lease origin <BRAND_BRANCH> || goto err

echo.
echo Upstream synced. Now on <BRAND_BRANCH> branch.
echo If you edited files, commit and push as usual: git add -A ^&^& git commit -m "..." ^&^& git push
if "%SKILL_SYNC_NO_PAUSE%"=="1" exit /b 0
pause
exit /b 0

:conflict
echo.
echo Rebase hit a conflict. Resolve the files, then run:
echo   git add .
echo   git rebase --continue
echo   git push --force-with-lease origin <BRAND_BRANCH>
echo To abort the sync: git rebase --abort
if "%SKILL_SYNC_NO_PAUSE%"=="1" exit /b 1
pause
exit /b 1

:err
echo.
echo Sync failed. Common causes:
echo   1. FlClash / your proxy client is not running, or the port changed.
echo      Check: git config --global --get http.https://github.com.proxy
echo   2. Remote 'upstream' or branch 'main' does not exist.
echo      Check: git remote -v  and  git branch -a
git switch <BRAND_BRANCH> >nul 2>nul
if "%SKILL_SYNC_NO_PAUSE%"=="1" exit /b 1
pause
exit /b 1
