@echo off
setlocal enabledelayedexpansion
set "PYTHONUTF8=1"
cd /d "%~dp0"

set "MES_TOOL=_tools\mes_tool.py"
set "DAT_TOOL=_tools\battle_dat_tool.py"
set "MSG_TOOL=_tools\msg_tool\msg_tool.exe"

:MENU
cls
echo ============================================================
echo        Eternal Fantasy 汉化工具链 (一键批处理菜单)
echo ============================================================
echo  [1] 导出全部 .mes 脚本    -^> work\mes_json\
echo  [2] 回封全部 .mes 脚本    ^<- work\mes_json\ (写回 AdvData\MES\)
echo  [3] 解码 BattleSetting    -^> work\battle_txt\
echo  [4] 回封 BattleSetting    ^<- work\battle_txt\ (写回 AdvData\battle\BattleSetting\)
echo  [5] 导出 .CRX 图片        -^> work\img_png\
echo  [6] 回封 .CRX 图片        ^<- work\img_png\ (写回 AdvData\GRP\)
echo  [7] 解包单个 .PCK 封包    -^> work\pck_unpacked\
echo  [8] 重打包单个 .PCK 封包  ^<- work\pck_unpacked\
echo  [9] 备份原始资源          -^> backup\AdvData\
echo  [0] 退出
echo ============================================================
set /p "CHOICE=请选择操作 [0-9]: "

if "%CHOICE%"=="1" goto EXPORT_MES
if "%CHOICE%"=="2" goto IMPORT_MES
if "%CHOICE%"=="3" goto DECODE_DAT
if "%CHOICE%"=="4" goto ENCODE_DAT
if "%CHOICE%"=="5" goto EXPORT_CRX
if "%CHOICE%"=="6" goto IMPORT_CRX
if "%CHOICE%"=="7" goto UNPACK_PCK
if "%CHOICE%"=="8" goto PACK_PCK
if "%CHOICE%"=="9" goto BACKUP
if "%CHOICE%"=="0" exit /b 0
goto MENU

:EXPORT_MES
echo.
set /p "ENC=请输入源编码 [auto/gbk/cp932，默认 auto]: "
if "\%ENC\%"=="" set "ENC=auto"
if not exist "work\mes_json" mkdir "work\mes_json"
set "OK=0"
set "ERR=0"
for %%F in ("AdvData\MES\*.mes") do (
    python "%MES_TOOL%" export "%%~fF" "work\mes_json\%%~nF.json" --encoding %ENC% >nul 2>&1
    if errorlevel 1 (
        echo [失败] %%~nxF
        set /a ERR+=1
    ) else (
        set /a OK+=1
    )
)
echo 完成：成功 !OK! 个，失败 !ERR! 个。输出目录：work\mes_json\
pause
goto MENU

:IMPORT_MES
echo.
echo [提示] 即将把 work\mes_json\*.json 回封并覆盖 AdvData\MES\*.mes (输出编码: gbk)
set /p "CONFIRM=确认继续？[y/N]: "
if /i not "%CONFIRM%"=="y" goto MENU
set "OK=0"
set "ERR=0"
for %%F in ("work\mes_json\*.json") do (
    if exist "AdvData\MES\%%~nF.mes" (
        python "%MES_TOOL%" import "AdvData\MES\%%~nF.mes" "%%~fF" "AdvData\MES\%%~nF.mes" --out-encoding gbk >nul 2>&1
        if errorlevel 1 (
            echo [失败] %%~nF.mes
            set /a ERR+=1
        ) else (
            set /a OK+=1
        )
    )
)
echo 完成：成功 !OK! 个，失败 !ERR! 个。
pause
goto MENU

:DECODE_DAT
echo.
set /p "ENC=请输入源编码 [auto/gbk/cp932，默认 auto]: "
if "\%ENC\%"=="" set "ENC=auto"
if not exist "work\battle_txt" mkdir "work\battle_txt"
python "%DAT_TOOL%" decode-dir "AdvData\battle\BattleSetting" "work\battle_txt" --encoding %ENC%
echo 完成。输出目录：work\battle_txt\
pause
goto MENU

:ENCODE_DAT
echo.
echo [提示] 即将把 work\battle_txt\*.txt 回封并覆盖 AdvData\battle\BattleSetting\*.dat (输出编码: gbk)
set /p "CONFIRM=确认继续？[y/N]: "
if /i not "%CONFIRM%"=="y" goto MENU
python "%DAT_TOOL%" encode-dir "work\battle_txt" "AdvData\battle\BattleSetting" --encoding gbk
echo 完成。
pause
goto MENU

:EXPORT_CRX
echo.
echo 请输入相对路径或文件（留空则导出 AdvData\GRP\SYSTEM\*.CRX）：
set /p "TARGET=CRX 路径: "
if "%TARGET%"=="" set "TARGET=AdvData\GRP\SYSTEM"
if not exist "work\img_png" mkdir "work\img_png"
"%MSG_TOOL%" export -t circus-crx -r "%TARGET%" "work\img_png"
pause
goto MENU

:IMPORT_CRX
echo.
echo 请输入单个 CRX 路径（例如 AdvData\GRP\SYSTEM\title_chip.CRX）：
set /p "CRX_PATH=CRX 路径: "
if "%CRX_PATH%"=="" goto MENU
set /p "PNG_PATH=PNG 路径 (例如 work\img_png\title_chip.png): "
if "%PNG_PATH%"=="" goto MENU
"%MSG_TOOL%" import -t circus-crx "%CRX_PATH%" "%PNG_PATH%" "%CRX_PATH%"
pause
goto MENU

:UNPACK_PCK
echo.
echo 请输入 PCK 路径 (例如 AdvData\GRP\TITLE_SD_1.PCK):
set /p "PCK_PATH=PCK 路径: "
if "%PCK_PATH%"=="" goto MENU
for %%F in ("%PCK_PATH%") do set "PCK_NAME=%%~nF"
if not exist "work\pck_unpacked\%PCK_NAME%" mkdir "work\pck_unpacked\%PCK_NAME%"
"%MSG_TOOL%" unpack -t circus-pck "%PCK_PATH%" "work\pck_unpacked\%PCK_NAME%"
echo 解包完成：work\pck_unpacked\%PCK_NAME%\
pause
goto MENU

:PACK_PCK
echo.
set /p "IN_DIR=输入目录 (例如 work\pck_unpacked\TITLE_SD_1\MKPCK): "
if "%IN_DIR%"=="" goto MENU
set /p "OUT_PCK=输出 PCK 路径 (例如 AdvData\GRP\TITLE_SD_1.PCK): "
if "%OUT_PCK%"=="" goto MENU
"%MSG_TOOL%" pack -t circus-pck "%IN_DIR%" "%OUT_PCK%"
pause
goto MENU

:BACKUP
echo.
echo 正在备份 AdvData\MES 与 AdvData\battle\BattleSetting 到 backup\AdvData\ ...
if not exist "backup\AdvData\MES" mkdir "backup\AdvData\MES"
if not exist "backup\AdvData\battle\BattleSetting" mkdir "backup\AdvData\battle\BattleSetting"
xcopy /E /I /Y "AdvData\MES" "backup\AdvData\MES" >nul
xcopy /E /I /Y "AdvData\battle\BattleSetting" "backup\AdvData\battle\BattleSetting" >nul
echo 备份完成！
pause
goto MENU