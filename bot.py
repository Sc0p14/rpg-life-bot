"""
RPG Life Bot - Главный файл
Telegram бот для геймификации жизни
"""

import os
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from database import Database
from dotenv import load_dotenv

# Загрузить переменные из .env файла
load_dotenv()

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Инициализация базы данных
db = Database()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /start - регистрация пользователя"""
    user = update.effective_user
    user_id = user.id
    username = user.username or user.first_name

    # Создать пользователя в БД
    db.create_user(user_id, username)
    user_data = db.get_user(user_id)

    welcome_message = f"""
🎮 <b>Добро пожаловать в RPG Life, {username}!</b>

Прокачивай своего персонажа, выполняя реальные задачи:
💪 Тренировки → STR
🧠 Программирование → INT
❤️ Отдых → VIT

<b>Доступные команды:</b>

🏋️ <code>/gym брусья +30 4x8</code> - записать тренировку
🧩 <code>/cf 900 2</code> - решил 2 задачи сложности 900
🛡️ <code>/cyber bandit</code> - прошёл уровень Bandit
😴 <code>/rest</code> - день отдыха
📊 <code>/profile</code> - посмотреть статы

Начинай прокачку! 🔥
"""

    await update.message.reply_text(welcome_message, parse_mode='HTML')


async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /profile - показать статы"""
    user_id = update.effective_user.id
    user_data = db.get_user(user_id)

    if not user_data:
        await update.message.reply_text("❌ Сначала используй /start")
        return

    level = user_data['level']
    exp = user_data['exp']
    exp_needed = db.exp_for_next_level(level)

    profile_message = f"""
📊 <b>{user_data['username']}</b> | Уровень {level}
━━━━━━━━━━━━━━━━━━━━
🎯 EXP: {exp}/{exp_needed}
━━━━━━━━━━━━━━━━━━━━
💪 STR: {user_data['str']} (Сила)
🧠 INT: {user_data['int']} (Интеллект)
❤️ VIT: {user_data['vit']} (Живучесть)
━━━━━━━━━━━━━━━━━━━━
"""

    # Показать последние активности
    activities = db.get_user_activities(user_id, limit=3)
    if activities:
        profile_message += "\n<b>📜 Последние действия:</b>\n"
        for act in activities:
            profile_message += f"• {act['description']} (+{act['exp']} EXP)\n"

    await update.message.reply_text(profile_message, parse_mode='HTML')


async def gym(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /gym - записать тренировку"""
    user_id = update.effective_user.id
    user_data = db.get_user(user_id)

    if not user_data:
        await update.message.reply_text("❌ Сначала используй /start")
        return

    # Парсинг аргументов (упрощённо)
    args = context.args
    if not args:
        description = "Тренировка"
    else:
        description = " ".join(args)

    # Начисление EXP
    exp_gained = 35

    # Обновить статы
    result = db.update_user(user_id, exp_delta=exp_gained, str_delta=1)
    db.add_activity(user_id, "gym", f"🏋️ {description}", exp_gained, "STR +1")

    response = f"""
💪 <b>Тренировка записана!</b>

{description}
+{exp_gained} EXP | STR +1
"""

    if result['leveled_up']:
        response += f"\n🎉 <b>LEVEL UP! Ты достиг уровня {result['level']}!</b>"

    await update.message.reply_text(response, parse_mode='HTML')


async def cf(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /cf - записать решённые задачи Codeforces"""
    user_id = update.effective_user.id
    user_data = db.get_user(user_id)

    if not user_data:
        await update.message.reply_text("❌ Сначала используй /start")
        return

    args = context.args

    # Парсинг: /cf 900 2 (сложность, количество)
    if len(args) >= 2:
        difficulty = args[0]
        count = int(args[1])
    elif len(args) == 1:
        difficulty = args[0]
        count = 1
    else:
        difficulty = "800"
        count = 1

    # Начисление EXP в зависимости от сложности
    exp_per_task = {
        "800": 20,
        "900": 30,
        "1000": 40,
        "1100": 50,
        "1200": 60,
        "1300": 70,
    }

    exp_gained = exp_per_task.get(difficulty, 25) * count

    # Обновить статы
    result = db.update_user(user_id, exp_delta=exp_gained, int_delta=1)
    db.add_activity(user_id, "codeforces", f"🧩 CF {difficulty} × {count}", exp_gained, "INT +1")

    response = f"""
🧠 <b>Задачи решены!</b>

Codeforces {difficulty} × {count}
+{exp_gained} EXP | INT +1
"""

    if result['leveled_up']:
        response += f"\n🎉 <b>LEVEL UP! Ты достиг уровня {result['level']}!</b>"
    else:
        exp_needed = db.exp_for_next_level(result['level'])
        response += f"\nОсталось {exp_needed - result['exp']} EXP до уровня {result['level'] + 1}"

    await update.message.reply_text(response, parse_mode='HTML')


async def cyber(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /cyber - записать кибербез активность"""
    user_id = update.effective_user.id
    user_data = db.get_user(user_id)

    if not user_data:
        await update.message.reply_text("❌ Сначала используй /start")
        return

    args = context.args
    description = " ".join(args) if args else "Кибербез практика"

    # Начисление EXP
    exp_gained = 25

    # Обновить статы
    result = db.update_user(user_id, exp_delta=exp_gained, int_delta=1)
    db.add_activity(user_id, "cyber", f"🛡️ {description}", exp_gained, "INT +1")

    response = f"""
🛡️ <b>Кибербез активность записана!</b>

{description}
+{exp_gained} EXP | INT +1
"""

    if result['leveled_up']:
        response += f"\n🎉 <b>LEVEL UP! Ты достиг уровня {result['level']}!</b>"

    await update.message.reply_text(response, parse_mode='HTML')


async def rest(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /rest - записать день отдыха"""
    user_id = update.effective_user.id
    user_data = db.get_user(user_id)

    if not user_data:
        await update.message.reply_text("❌ Сначала используй /start")
        return

    # Начисление EXP
    exp_gained = 15

    # Обновить статы
    result = db.update_user(user_id, exp_delta=exp_gained, vit_delta=1)
    db.add_activity(user_id, "rest", "😴 День отдыха", exp_gained, "VIT +1")

    response = f"""
😴 <b>День отдыха записан!</b>

Восстановление важно для прогресса!
+{exp_gained} EXP | VIT +1
"""

    if result['leveled_up']:
        response += f"\n🎉 <b>LEVEL UP! Ты достиг уровня {result['level']}!</b>"

    await update.message.reply_text(response, parse_mode='HTML')


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /help - показать помощь"""
    help_text = """
🎮 <b>RPG Life Bot - Команды</b>

<b>Основные:</b>
/start - Начать
/profile - Твои статы
/help - Помощь

<b>Активности:</b>
🏋️ /gym [описание] - Тренировка (+35 EXP, STR +1)
   Пример: <code>/gym брусья +30 4x8</code>

🧩 /cf [сложность] [количество] - Codeforces
   Пример: <code>/cf 900 2</code>

🛡️ /cyber [описание] - Кибербез (+25 EXP, INT +1)
   Пример: <code>/cyber bandit level 5</code>

😴 /rest - День отдыха (+15 EXP, VIT +1)

<b>Статы:</b>
💪 STR - Сила (тренировки)
🧠 INT - Интеллект (CF, кибербез)
❤️ VIT - Живучесть (отдых)

<b>Система уровней:</b>
• Выполняй задачи → получай EXP
• Набираешь нужное количество EXP → LEVEL UP!
• Чем выше уровень, тем больше EXP нужно

Удачи в прокачке! 🔥
"""
    await update.message.reply_text(help_text, parse_mode='HTML')


def main():
    """Запуск бота"""
    # Получить токен из переменных окружения
    token = os.getenv("TELEGRAM_BOT_TOKEN")

    if not token:
        logger.error("TELEGRAM_BOT_TOKEN не найден! Создай .env файл с токеном.")
        return

    # Создать приложение
    application = Application.builder().token(token).build()

    # Регистрация команд
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("profile", profile))
    application.add_handler(CommandHandler("gym", gym))
    application.add_handler(CommandHandler("cf", cf))
    application.add_handler(CommandHandler("cyber", cyber))
    application.add_handler(CommandHandler("rest", rest))
    application.add_handler(CommandHandler("help", help_command))

    # Запуск
    logger.info("🎮 RPG Life Bot запущен!")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()
