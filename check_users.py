import os
from dotenv import load_dotenv
from database import get_db, User

load_dotenv()


def check_all_users():
    print("=== ПРОВЕРКА БАЗЫ ДАННЫХ ===")

    with next(get_db()) as db:
        users = db.query(User).all()

        print(f"📊 Найдено пользователей: {len(users)}")
        print("=" * 40)

        for user in users:
            print(f"🆔 ID: {user.user_id}")
            print(f"📛 Имя: {user.first_name}")
            print(f"📞 Телефон: {user.phone_number}")
            print(f"👤 Username: {user.username}")
            print(f"📅 Дата: {user.registered_at}")
            print("-" * 30)


if __name__ == "__main__":
    check_all_users()