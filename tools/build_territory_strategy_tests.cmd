@echo off
setlocal
set "TASK_ROOT=%~dp0.."
call "%ProgramFiles%\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
if errorlevel 1 exit /b 1
set "TASK_TEST=%TASK_ROOT%\empires-rex10\captures\2026-12-10\territory-strategy"
"%TASK_ROOT%\tools\llvm-20.1.8\bin\clang++.exe" -std=c++23 -O1 "%TASK_TEST%\territory-strategy-regression.cpp" -o "%TASK_TEST%\territory-strategy-regression.exe"
if errorlevel 1 exit /b 1
pushd "%TASK_TEST%"
territory-strategy-regression.exe
set "TASK_RESULT=%ERRORLEVEL%"
popd
exit /b %TASK_RESULT%
