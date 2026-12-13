@echo off
setlocal
set "TOOLS=%~dp0"
set "VS=%ProgramFiles%\Microsoft Visual Studio\2022\Community"
set "VSCMAKE=%VS%\Common7\IDE\CommonExtensions\Microsoft\CMake"
set "SDK=%TOOLS%sdk-0.10.0-local"
call "%VS%\VC\Auxiliary\Build\vcvars64.bat" >nul
if errorlevel 1 exit /b 1
set "PATH=%TOOLS%llvm-20.1.8\bin;%VSCMAKE%\CMake\bin;%VSCMAKE%\Ninja;%SDK%\bin;%PATH%"
pushd "%TOOLS%..\empires-clean"
"%SDK%\bin\rexglue.exe" codegen samurai_warriors_2_empires_clean_manifest.toml
if errorlevel 1 exit /b 1
cmake --preset win-amd64-release "-DCMAKE_PREFIX_PATH=%SDK%"
if errorlevel 1 exit /b 1
cmake --build --preset win-amd64-release --parallel 8
set "RESULT=%ERRORLEVEL%"
popd
exit /b %RESULT%
