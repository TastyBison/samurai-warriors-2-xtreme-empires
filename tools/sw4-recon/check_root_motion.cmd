@echo off
setlocal
cd /d "%~dp0..\.."
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
cl /nologo /EHsc /std:c++20 tools/sw4-recon/root_motion_checks.cpp /Fe:tools/sw4-recon/root_motion_checks.exe /Fo:tools/sw4-recon/root_motion_checks.obj
if errorlevel 1 exit /b %errorlevel%
tools\sw4-recon\root_motion_checks.exe %*
