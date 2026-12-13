@echo off
setlocal
set "TASK_ROOT=%~dp0.."
set "TASK_VS=%ProgramFiles%\Microsoft Visual Studio\2022\Community"
call "%TASK_VS%\VC\Auxiliary\Build\vcvars64.bat" >nul
if errorlevel 1 exit /b 1
set "TASK_TEST=%TASK_ROOT%\empires-rex10\captures\2026-12-06\dialogue"
"%TASK_ROOT%\tools\llvm-20.1.8\bin\clang++.exe" -std=c++23 -O1 -I"%TASK_ROOT%\empires-rex10\src" "%TASK_TEST%\dialogue-regression.cpp" -o "%TASK_TEST%\dialogue-regression.exe"
if errorlevel 1 exit /b 1
pushd "%TASK_TEST%\routing-fixture"
"%TASK_TEST%\dialogue-regression.exe"
set "TASK_RESULT=%ERRORLEVEL%"
popd
exit /b %TASK_RESULT%
