@echo off
rem SPDX-License-Identifier: MIT
rem Double-click in Windows after unzipping the entire project.
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
if not defined HFUU_BLENDER set "HFUU_BLENDER=%ProgramFiles%\Blender Foundation\Blender 5.3\blender.exe"
if not exist "%HFUU_BLENDER%" (
    where.exe /q blender.exe
    if errorlevel 1 goto :missing
    set "HFUU_BLENDER=blender.exe"
)
if not defined HFUU_BUILD_DIR set "HFUU_BUILD_DIR=%CD%\build"
for %%G in ("%HFUU_BUILD_DIR%") do set "HFUU_BUILD_DIR=%%~fG"
set "SCENE=%HFUU_BUILD_DIR%\HFUU-Campus.blend"
set "TEMP=%HFUU_BUILD_DIR%\tmp"
set "TMP=%TEMP%"
set "TMPDIR=%TEMP%"
set "BLENDER_TEMP=%TEMP%"
set "BLENDER_USER_CACHE=%HFUU_BUILD_DIR%\cache"
set "PYTHONDONTWRITEBYTECODE=1"
if not exist "%TEMP%" mkdir "%TEMP%"
if not exist "%TEMP%" goto :failed
if not exist "%BLENDER_USER_CACHE%" mkdir "%BLENDER_USER_CACHE%"
if not exist "%BLENDER_USER_CACHE%" goto :failed
echo Checking model input...
"%HFUU_BLENDER%" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "tools\verify_data.py"
if errorlevel 1 goto :failed
if defined HFUU_VERIFY_FILE goto :other
if exist "%SCENE%" (
    echo Found existing campus. Leaving it untouched and verifying it.
    goto :verify
)
echo Building one editable campus...
"%HFUU_BLENDER%" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "src\build.py" -- --out "%SCENE%"
if errorlevel 1 goto :failed
goto :verify
:other
set "SCENE=%HFUU_VERIFY_FILE%"
if not exist "%SCENE%" goto :failed
:verify
"%HFUU_BLENDER%" -b --factory-startup --disable-autoexec "%SCENE%" --python-exit-code 1 -P "tools\verify_scene.py"
if errorlevel 1 goto :failed
echo Ready to open in Blender:
echo "%SCENE%"
set "RC=0"
goto :finish
:missing
echo Blender was not found. Set HFUU_BLENDER to the full path of blender.exe.
goto :failcode
:failed
echo A check failed. Please see the error above and the build guide in README.md.
:failcode
set "RC=1"
:finish
popd
if /i not "%~1"=="--no-pause" pause
exit /b %RC%
