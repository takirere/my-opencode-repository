@echo off
chcp 65001 >nul
echo ========================================================
echo               时空回响 (Echoes of Time)
echo                   一键启动脚本
echo ========================================================

:: 检查目录是否存在
if not exist "02 素材与源码\backend" (
    echo [错误] 找不到 backend 目录，请确保在项目根目录下运行此脚本。
    pause
    exit /b
)

if not exist "02 素材与源码\admin-web" (
    echo [错误] 找不到 admin-web 目录，请确保在项目根目录下运行此脚本。
    pause
    exit /b
)

echo [1/2] 正在启动后端服务 (FastAPI)...
start "时空回响 - Backend" cmd /k "cd 02 素材与源码\backend && python main.py"

echo [2/2] 正在启动前端服务 (Vue3)...
start "时空回响 - Frontend" cmd /k "cd 02 素材与源码\admin-web && npm run dev"

echo.
echo 所有服务已启动！
echo.
echo 后端地址: http://localhost:8000
echo 前端地址: http://localhost:5173
echo.
echo 请不要关闭弹出的两个黑色窗口。
echo 稍后前端编译完成后，你可以按住 Ctrl 并在前端窗口点击 Local 链接打开网页。
pause
