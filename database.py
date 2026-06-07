"""
База данных для RPG Life Bot
Хранит пользователей, их статы, историю активностей
"""

import sqlite3
import os
from datetime import datetime


class Database:
    def __init__(self, db_name="rpg_life.db"):
        """Инициализация базы данных"""
        self.db_name = db_name
        self.init_database()

    def get_connection(self):
        """Получить подключение к БД"""
        return sqlite3.connect(self.db_name)

    def init_database(self):
        """Создать таблицы если их нет"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Таблица пользователей
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                level INTEGER DEFAULT 1,
                exp INTEGER DEFAULT 0,
                str INTEGER DEFAULT 0,
                int INTEGER DEFAULT 0,
                vit INTEGER DEFAULT 0,
                created_at TEXT,
                last_activity TEXT
            )
        """)

        # Таблица активностей (история)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS activities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                activity_type TEXT,
                description TEXT,
                exp_gained INTEGER,
                stat_gained TEXT,
                created_at TEXT,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)

        conn.commit()
        conn.close()

    def create_user(self, user_id, username):
        """Создать нового пользователя"""
        conn = self.get_connection()
        cursor = conn.cursor()

        now = datetime.now().isoformat()

        cursor.execute("""
            INSERT OR IGNORE INTO users (user_id, username, created_at, last_activity)
            VALUES (?, ?, ?, ?)
        """, (user_id, username, now, now))

        conn.commit()
        conn.close()

    def get_user(self, user_id):
        """Получить данные пользователя"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT user_id, username, level, exp, str, int, vit, created_at, last_activity
            FROM users
            WHERE user_id = ?
        """, (user_id,))

        result = cursor.fetchone()
        conn.close()

        if result:
            return {
                'user_id': result[0],
                'username': result[1],
                'level': result[2],
                'exp': result[3],
                'str': result[4],
                'int': result[5],
                'vit': result[6],
                'created_at': result[7],
                'last_activity': result[8]
            }
        return None

    def update_user(self, user_id, exp_delta=0, str_delta=0, int_delta=0, vit_delta=0):
        """Обновить статы пользователя"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Получить текущие данные
        user = self.get_user(user_id)
        if not user:
            conn.close()
            return None

        # Обновить EXP и статы
        new_exp = user['exp'] + exp_delta
        new_str = user['str'] + str_delta
        new_int = user['int'] + int_delta
        new_vit = user['vit'] + vit_delta

        # Рассчитать новый уровень
        new_level = self.calculate_level(new_exp)

        now = datetime.now().isoformat()

        cursor.execute("""
            UPDATE users
            SET exp = ?, str = ?, int = ?, vit = ?, level = ?, last_activity = ?
            WHERE user_id = ?
        """, (new_exp, new_str, new_int, new_vit, new_level, now, user_id))

        conn.commit()
        conn.close()

        # Проверить level up
        leveled_up = new_level > user['level']

        return {
            'exp': new_exp,
            'level': new_level,
            'leveled_up': leveled_up,
            'str': new_str,
            'int': new_int,
            'vit': new_vit
        }

    def add_activity(self, user_id, activity_type, description, exp_gained, stat_gained):
        """Записать активность в историю"""
        conn = self.get_connection()
        cursor = conn.cursor()

        now = datetime.now().isoformat()

        cursor.execute("""
            INSERT INTO activities (user_id, activity_type, description, exp_gained, stat_gained, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (user_id, activity_type, description, exp_gained, stat_gained, now))

        conn.commit()
        conn.close()

    def get_user_activities(self, user_id, limit=10):
        """Получить последние активности пользователя"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT activity_type, description, exp_gained, stat_gained, created_at
            FROM activities
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT ?
        """, (user_id, limit))

        results = cursor.fetchall()
        conn.close()

        return [
            {
                'type': r[0],
                'description': r[1],
                'exp': r[2],
                'stat': r[3],
                'date': r[4]
            }
            for r in results
        ]

    @staticmethod
    def calculate_level(exp):
        """Рассчитать уровень по EXP (прогрессивная формула)"""
        # Уровень 1: 0 EXP
        # Уровень 2: 100 EXP
        # Уровень 3: 250 EXP
        # Уровень 4: 450 EXP
        # И так далее (каждый уровень требует больше EXP)

        level = 1
        exp_needed = 0

        while exp >= exp_needed:
            level += 1
            exp_needed += level * 50

        return level - 1

    @staticmethod
    def exp_for_next_level(current_level):
        """Сколько EXP нужно для следующего уровня"""
        exp_for_current = 0
        for lvl in range(1, current_level + 1):
            exp_for_current += lvl * 50

        exp_for_next = exp_for_current + (current_level + 1) * 50

        return exp_for_next
