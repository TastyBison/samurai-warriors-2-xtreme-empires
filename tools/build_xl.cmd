@echo off
setlocal
set "TOOLS=%~dp0"
set "VS=%ProgramFiles%\Microsoft Visual Studio\2022\Community"
set "VSCMAKE=%VS%\Common7\IDE\CommonExtensions\Microsoft\CMake"
set "SDK=%TOOLS%sdk-0.10.0-local"
set "TU=%TOOLS%..\xl-inputs\title-update\TU_15KU1UL_000000C000000.00000000000O3"
if "%~1"=="" (
    echo Usage: build_xl.cmd "path to full Xbox 360 Xtreme Legends packages"
    exit /b 1
)
if not exist "%~f1\." exit /b 1
set "DLC_ROOT=%~f1"

call "%VS%\VC\Auxiliary\Build\vcvars64.bat" >nul
if errorlevel 1 exit /b 1
set "PATH=%TOOLS%llvm-20.1.8\bin;%VSCMAKE%\CMake\bin;%VSCMAKE%\Ninja;%SDK%\bin;%PATH%"
pushd "%TOOLS%..\sw2xl-recomp-main"
cmake --preset win-amd64-release "-DCMAKE_PREFIX_PATH=%SDK%" "-DSW2_TU_PACKAGE=%TU%" "-DSW2_DLC_ROOT=%DLC_ROOT%"
if errorlevel 1 exit /b 1
if not "%~2"=="" (
    cmake --build --preset win-amd64-release --target %~2 --parallel 6
) else (
    cmake --build --preset win-amd64-release --target samurai_warriors_2_codegen --parallel 6
    if errorlevel 1 exit /b 1
    cmake --preset win-amd64-release
    if errorlevel 1 exit /b 1
    cmake --build --preset win-amd64-release --parallel 6
)
set "RESULT=%ERRORLEVEL%"
popd
exit /b %RESULT%
