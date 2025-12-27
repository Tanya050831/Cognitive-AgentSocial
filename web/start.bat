@echo off
echo 正在启动圆桌对话系统前端...

:: 检查后端API是否可用
echo 检查API连接状态...
curl -s -o nul -w "%%{http_code}" http://localhost:8000/api/latest-session > temp.txt
set /p STATUS=<temp.txt
del temp.txt

if "%STATUS%"=="200" (
    echo API连接成功！
    set "HTML_FILE=index.html"
) else (
    echo 警告: API连接失败，将使用演示模式。
    echo 请确保后端服务已启动并监听8000端口。
    set "HTML_FILE=demo.html"
    timeout /t 3 >nul
)

:: 尝试使用默认浏览器打开
echo 正在打开前端界面...
start "" %HTML_FILE%

echo 启动完成！
echo 如果浏览器没有自动打开，请手动打开%HTML_FILE%文件。
echo.
echo 按任意键退出...
pause >nul 