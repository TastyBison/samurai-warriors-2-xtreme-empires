@echo off
setlocal
set "TASK_ROOT=%~dp0.."
call "%ProgramFiles%\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
if errorlevel 1 exit /b 1
set "TASK_TEST=%TASK_ROOT%\empires-rex10\captures\2026-12-11\extra-scene"
"%TASK_ROOT%\tools\llvm-20.1.8\bin\clang++.exe" -std=c++23 -O1 "%TASK_TEST%\extra-scene-regression.cpp" -o "%TASK_TEST%\extra-scene-regression.exe"
if errorlevel 1 exit /b 1
"%TASK_TEST%\extra-scene-regression.exe"
exit /b %ERRORLEVEL%
