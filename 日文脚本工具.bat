@echo off
setlocal enabledelayedexpansion
set "PYTHONUTF8=1"
cd /d "%~dp0"

set "MES_TOOL=_tools\mes_tool.py"
set "FILES=music map_battle btl_tutorial"
set "OUT_DIR=work\mes_jp_json"

:MENU
cls
echo ============================================================
echo    日文残留脚本 一键导出与回封 (music / map_battle / btl_tutorial)
echo ============================================================
echo  [1] 导出这 3 个脚本 (CP932) -^> %OUT_DIR%\
echo  [2] 回封这 3 个脚本 (GBK)   ^<- %OUT_DIR%\ (写回 AdvData\MES\)
echo  [3] 备份这 3 个原始脚本     -^> backup\AdvData\MES\
echo  [0] 退出
echo ============================================================
set /p "CHOICE=请选择操作 [0-3]: "

if "%CHOICE%"=="1" goto EXPORT
if "%CHOICE%"=="2" goto IMPORT
if "%CHOICE%"=="3" goto BACKUP
if "%CHOICE%"=="0" exit /b 0
goto MENU

:EXPORT
echo.
if not exist "%OUT_DIR%" mkdir "%OUT_DIR%"
for %%N in (%FILES%) do (
    if exist "AdvData\MES\%%N.mes" (
        python "%MES_TOOL%" export "AdvData\MES\%%N.mes" "%OUT_DIR%\%%N.json" --encoding cp932
    ) else (
        echo [跳过] 未找到 AdvData\MES\%%N.mes
    )
)
echo.
echo 导出完成！输出目录：%OUT_DIR%\
pause
goto MENU

:IMPORT
echo.
echo [提示] 即将把 %OUT_DIR%\*.json 回封并覆盖 AdvData\MES\*.mes (输出编码: gbk)
set /p "CONFIRM=确认继续？[y/N]: "
if /i not "%CONFIRM%"=="y" goto MENU
echo.
for %%N in (%FILES%) do (
    if exist "%OUT_DIR%\%%N.json" (
        python "%MES_TOOL%" import "AdvData\MES\%%N.mes" "%OUT_DIR%\%%N.json" "AdvData\MES\%%N.mes" --out-encoding gbk
    ) else (
        echo [跳过] 未找到 %OUT_DIR%\%%N.json
    )
)
echo.
echo 回封完成！
pause
goto MENU

:BACKUP
echo.
if not exist "backup\AdvData\MES" mkdir "backup\AdvData\MES"
for %%N in (%FILES%) do (
    if exist "AdvData\MES\%%N.mes" (
        copy /Y "AdvData\MES\%%N.mes" "backup\AdvData\MES\%%N.mes" >nul
        echo [已备份] %%N.mes
    )
)
echo 备份完成：backup\AdvData\MES\
pause
goto MENU