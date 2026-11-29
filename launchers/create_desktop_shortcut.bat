@echo off
REM Create desktop shortcut for Strata Agent for non-technical users
echo Creating desktop shortcut...
powershell -Command "$WshShell = New-Object -comObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut('%USERPROFILE%\Desktop\Strata Agent.lnk'); $Shortcut.TargetPath = 'D:\agent\launch.bat'; $Shortcut.WorkingDirectory = 'D:\agent'; $Shortcut.Description = 'Strata Agent - AI Coding Assistant'; $Shortcut.Save()"
if %errorlevel% equ 0 (
    echo Shortcut created on Desktop!
) else (
    echo Failed to create shortcut.
)
pause
