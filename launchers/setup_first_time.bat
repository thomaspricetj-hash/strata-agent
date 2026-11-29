@echo off
REM First time setup for non-technical users
echo Setting up Strata Agent for first time...
if not exist "%USERPROFILE%\Desktop\StrataProjects" mkdir "%USERPROFILE%\Desktop\StrataProjects"
echo Workspace created at %USERPROFILE%\Desktop\StrataProjects
echo.
echo Creating config with default workspace...
echo {\"workspace\":\"%USERPROFILE%\\Desktop\\StrataProjects\",\"provider\":\"openai\",\"model\":\"gpt-4o-mini\",\"theme\":\"Dark Futuristic\",\"simple_mode\":true} > D:\agent\gui_config.json
echo Config created.
echo.
echo You can now double-click launch.bat
pause
