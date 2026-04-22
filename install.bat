@echo off
REM install.bat — Install wifimcu-genproject dependencies and CLI tools.
REM
REM Cross-platform: Windows (WSL / Ubuntu 24.04), macOS, Linux.
REM Usage:
REM   install.bat              Install everything
REM   install.bat python       Install Python dependencies only
REM   install.bat cli          Install Python deps + CLI tool
REM   install.bat gui          Install Python deps + CLI + GUI tools
REM   install.bat arduino      Install arduino-cli only
REM   install.bat clean        Uninstall all Python dependencies
REM   install.bat reinstall    Full clean + reinstall
REM
REM Note: Requires WSL for full functionality.
REM       Run: wsl install.bat [command]

setlocal enabledelayedexpansion

REM Detect WSL or native Windows
set IS_WSL=0
where wsl >nul 2>&1 && set IS_WSL=1

if !IS_WSL! equ 1 (
    echo Running in WSL — delegating to install.sh
    bash "%~dp0install.sh" %*
    exit /b !errorlevel!
)

REM Native Windows path
echo Running on native Windows (WSL required for arduino-cli)
echo.
echo wifimcu-genproject requires WSL for full functionality.
echo.
echo To install in WSL, run from PowerShell or CMD:
echo   wsl bash "%~dp0install.sh" %*
echo.
echo Or run this batch file with WSL:
echo   wsl install.bat
echo.

REM If called directly without WSL, try to detect and use WSL
if !IS_WSL! equ 0 (
    echo Error: WSL is not available.
    echo Please install WSL and try again.
    echo https://learn.microsoft.com/en-us/windows/wsl/install
    exit /b 1
)

bash "%~dp0install.sh" %*
exit /b !errorlevel!
