@echo off
echo ====================================
echo    RPG Life Bot - Launcher
echo ====================================
echo.

REM Проверка наличия .env файла
if not exist .env (
    echo [ERROR] Файл .env не найден!
    echo.
    echo Создай файл .env и добавь туда:
    echo TELEGRAM_BOT_TOKEN=твой_токен
    echo.
    echo Пример смотри в .env.example
    pause
    exit /b 1
)

echo [OK] .env файл найден
echo.

REM Проверка Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python не установлен!
    pause
    exit /b 1
)

echo [OK] Python установлен
echo.

REM Проверка зависимостей
echo Проверяю зависимости...
pip show python-telegram-bot >nul 2>&1
if errorlevel 1 (
    echo [WARN] Библиотеки не установлены. Устанавливаю...
    pip install -r requirements.txt
)

echo [OK] Зависимости установлены
echo.

echo ====================================
echo Запускаю бота...
echo ====================================
echo.

python bot.py

pause
