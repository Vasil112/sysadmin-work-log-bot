import sqlite3
import os
from datetime import datetime

class Database:
    def __init__(self, db_path="data/database.db"):
        """Ініціалізація підключення до БД"""
        # Створюємо папку data, якщо її немає
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        
        self.db_path = db_path
        self.conn = None
        self.cursor = None
        
    def connect(self):
        """Підключення до бази даних"""
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.cursor = self.conn.cursor()
        
    def close(self):
        """Закриття підключення"""
        if self.conn:
            self.conn.close()
            
    def create_tables(self):
        """Створення всіх таблиць"""
        self.connect()
        
        # Таблиця користувачів
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER UNIQUE NOT NULL,
                username TEXT,
                full_name TEXT,
                phone TEXT,
                email TEXT,
                position TEXT,
                role TEXT DEFAULT 'user',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_activity TIMESTAMP
            )
        ''')
        
        # Таблиця категорій робіт
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS work_categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблиця записів робіт
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS work_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                category_id INTEGER,
                title TEXT NOT NULL,
                description TEXT,
                rating INTEGER DEFAULT 0,
                time_spent INTEGER DEFAULT 0,
                distance_km REAL DEFAULT 0,
                work_date DATE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (category_id) REFERENCES work_categories(id) ON DELETE SET NULL
            )
        ''')
        
        # Таблиця медіафайлів
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS media_files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                work_log_id INTEGER,
                note_id INTEGER,
                file_type TEXT NOT NULL,
                file_path TEXT,
                file_id TEXT,
                caption TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (work_log_id) REFERENCES work_logs(id) ON DELETE CASCADE,
                FOREIGN KEY (note_id) REFERENCES notes(id) ON DELETE CASCADE
            )
        ''')
        
        # Таблиця нотаток
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                work_log_id INTEGER,
                text TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (work_log_id) REFERENCES work_logs(id) ON DELETE CASCADE
            )
        ''')
        
        # Додаємо стандартні категорії
        self._insert_default_categories()
        
        self.conn.commit()
        self.close()
        print("✅ База даних створена успішно")
        
    def _insert_default_categories(self):
        """Додавання стандартних категорій робіт"""
        categories = [
            ('Налаштування', 'Налаштування обладнання та ПЗ'),
            ('Монтаж', 'Монтаж обладнання'),
            ('Ремонт', 'Ремонт техніки'),
            ('Обслуговування', 'Технічне обслуговування'),
            ('Модернізація', 'Модернізація систем'),
            ('Мережеві роботи', 'Робота з мережами'),
            ('Безпека', 'Налаштування безпеки'),
            ('Резервне копіювання', 'Робота з backups'),
            ('Консультація', 'Консультації користувачів'),
            ('Інше', 'Інші роботи')
        ]
        
        for name, description in categories:
            self.cursor.execute(
                "INSERT OR IGNORE INTO work_categories (name, description) VALUES (?, ?)",
                (name, description)
            )
    
    # Методи для роботи з користувачами
    def add_user(self, telegram_id, username=None, full_name=None):
        """Додавання нового користувача"""
        self.connect()
        try:
            self.cursor.execute('''
                INSERT OR IGNORE INTO users (telegram_id, username, full_name)
                VALUES (?, ?, ?)
            ''', (telegram_id, username, full_name))
            self.conn.commit()
            return self.get_user_id(telegram_id)
        except Exception as e:
            print(f"Помилка при додаванні користувача: {e}")
            return None
        finally:
            self.close()
    
    def get_user_id(self, telegram_id):
        """Отримання ID користувача за telegram_id"""
        self.cursor.execute(
            "SELECT id FROM users WHERE telegram_id = ?", 
            (telegram_id,)
        )
        result = self.cursor.fetchone()
        return result['id'] if result else None
    
    def get_user(self, telegram_id):
        """Отримання інформації про користувача"""
        self.cursor.execute('''
            SELECT * FROM users WHERE telegram_id = ?
        ''', (telegram_id,))
        return self.cursor.fetchone()
    
    def update_user_profile(self, telegram_id, full_name=None, phone=None, 
                           email=None, position=None):
        """Оновлення профілю користувача"""
        self.connect()
        try:
            update_fields = []
            values = []
            
            if full_name:
                update_fields.append("full_name = ?")
                values.append(full_name)
            if phone:
                update_fields.append("phone = ?")
                values.append(phone)
            if email:
                update_fields.append("email = ?")
                values.append(email)
            if position:
                update_fields.append("position = ?")
                values.append(position)
            
            if update_fields:
                query = f"UPDATE users SET {', '.join(update_fields)} WHERE telegram_id = ?"
                values.append(telegram_id)
                self.cursor.execute(query, values)
                self.conn.commit()
                return True
            return False
        except Exception as e:
            print(f"Помилка при оновленні профілю: {e}")
            return False
        finally:
            self.close()
    
    # Методи для категорій
    def get_categories(self):
        """Отримання всіх активних категорій"""
        self.cursor.execute('''
            SELECT * FROM work_categories WHERE is_active = TRUE
            ORDER BY name
        ''')
        return self.cursor.fetchall()
    
    def add_category(self, name, description=None):
        """Додавання нової категорії"""
        self.connect()
        try:
            self.cursor.execute('''
                INSERT INTO work_categories (name, description)
                VALUES (?, ?)
            ''', (name, description))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"Помилка при додаванні категорії: {e}")
            return False
        finally:
            self.close()
    
    def delete_category(self, category_id):
        """Видалення категорії (деактивація)"""
        self.connect()
        try:
            self.cursor.execute('''
                UPDATE work_categories SET is_active = FALSE
                WHERE id = ?
            ''', (category_id,))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"Помилка при видаленні категорії: {e}")
            return False
        finally:
            self.close()

# Тестування
if __name__ == "__main__":
    db = Database()
    db.create_tables()
    
    # Перевірка створених таблиць
    db.connect()
    db.cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = db.cursor.fetchall()
    print("\n📋 Створені таблиці:")
    for table in tables:
        print(f"  - {table['name']}")
    
    # Перевірка категорій
    categories = db.get_categories()
    print(f"\n📂 Категорії робіт ({len(categories)}):")
    for cat in categories:
        print(f"  - {cat['name']}: {cat['description']}")
    
    db.close()