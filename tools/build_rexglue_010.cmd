@echo off
setlocal
set "TOOLS=%~dp0"
set "SOURCE=%TOOLS%sdk-source\rexglue-sdk-0.10.0"
set "BUILD=%TOOLS%rex10-build"
set "INSTALL=%TOOLS%sdk-0.10.0-local"
set "VS=%ProgramFiles%\Microsoft Visual Studio\2022\Community"
set "VSCMAKE=%VS%\Common7\IDE\CommonExtensions\Microsoft\CMake"
set "GIT_CONFIG_COUNT=1"
set "GIT_CONFIG_KEY_0=safe.directory"
set "GIT_CONFIG_VALUE_0=%SOURCE:\=/%"

call "%VS%\VC\Auxiliary\Build\vcvars64.bat" >nul
if errorlevel 1 exit /b 1
set "PATH=%TOOLS%llvm-20.1.8\bin;%VSCMAKE%\CMake\bin;%VSCMAKE%\Ninja;%PATH%"

cmake -S "%SOURCE%" -B "%BUILD%" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ -DCMAKE_C_FLAGS=-march=x86-64-v2 -DCMAKE_CXX_FLAGS=-march=x86-64-v2 "-DCMAKE_INSTALL_PREFIX=%INSTALL%"
if errorlevel 1 exit /b 1
if /I "%~1"=="gpu-probe" goto gpu_probe
cmake --build "%BUILD%" --parallel 8
if errorlevel 1 exit /b 1
cmake --install "%BUILD%"
exit /b %ERRORLEVEL%

:gpu_probe
cmake --build "%BUILD%" --target rexgpu-xenos --parallel 8
exit /b %ERRORLEVEL%
