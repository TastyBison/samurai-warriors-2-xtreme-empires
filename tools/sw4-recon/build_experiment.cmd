@echo off
setlocal
cd /d "%~dp0..\.."
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
set "CMAKE=C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe"
set "NINJA=C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja\ninja.exe"
"%CMAKE%" -S empires-sw4-ujiyasu -B empires-sw4-ujiyasu/out/build/win-amd64-release -G Ninja "-DCMAKE_MAKE_PROGRAM=%NINJA%" "-DCMAKE_CXX_COMPILER=%CD%/tools/llvm-20.1.8/bin/clang++.exe" "-DCMAKE_PREFIX_PATH=%CD%/tools/sdk-0.10.0-local" -DCMAKE_BUILD_TYPE=Release >tools/sw4-recon/configure.log 2>&1
if errorlevel 1 exit /b %errorlevel%
"%CMAKE%" --build empires-sw4-ujiyasu/out/build/win-amd64-release --parallel 8 >tools/sw4-recon/build.log 2>&1
exit /b %errorlevel%
