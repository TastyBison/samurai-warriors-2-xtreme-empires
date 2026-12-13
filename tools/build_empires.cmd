@echo off
setlocal
set "VS=%ProgramFiles%\Microsoft Visual Studio\2022\Community"
set "VSCMAKE=%VS%\Common7\IDE\CommonExtensions\Microsoft\CMake"
set "TOOLS=%~dp0"
set "PRESET=win-amd64-release"
if /I "%~1"=="debug" set "PRESET=win-amd64-debug"
call "%VS%\VC\Auxiliary\Build\vcvars64.bat" >nul
if errorlevel 1 exit /b 1
set "PATH=%TOOLS%llvm-20.1.8\bin;%VSCMAKE%\CMake\bin;%VSCMAKE%\Ninja;%PATH%"
pushd "%TOOLS%..\samurai_warriors_2_empires_recomp-main"
cmake --preset %PRESET% "-DCMAKE_PREFIX_PATH=%TOOLS%sdk-0.8.0\win-amd64"
if errorlevel 1 exit /b 1
cmake --build --preset %PRESET% --parallel 6
set "RESULT=%ERRORLEVEL%"
popd
exit /b %RESULT%
