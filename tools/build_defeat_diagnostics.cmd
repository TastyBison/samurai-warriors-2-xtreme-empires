@echo off
setlocal
set "TASK_ROOT=%~dp0.."
set "TASK_VS=%ProgramFiles%\Microsoft Visual Studio\2022\Community"
call "%TASK_VS%\VC\Auxiliary\Build\vcvars64.bat" >nul
if errorlevel 1 exit /b 1
set "PATH=%TASK_ROOT%\tools\llvm-20.1.8\bin;%TASK_VS%\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin;%TASK_VS%\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja;%PATH%"
cmake --build "%TASK_ROOT%\empires-rex10\out\build\win-amd64-release" --parallel 8
exit /b %ERRORLEVEL%
