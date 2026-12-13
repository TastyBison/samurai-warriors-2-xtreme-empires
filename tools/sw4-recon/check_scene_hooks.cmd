@echo off
setlocal
cd /d "%~dp0..\.."
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
cl /nologo /EHsc /std:c++17 empires-sw4-ujiyasu/captures/crash-2151/scene-load-regression.cpp /Fe:empires-sw4-ujiyasu/captures/crash-2151/scene-load-regression.exe /Fo:empires-sw4-ujiyasu/captures/crash-2151/scene-load-regression.obj
if errorlevel 1 exit /b %errorlevel%
empires-sw4-ujiyasu\captures\crash-2151\scene-load-regression.exe
