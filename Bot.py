import os
import time
import telebot
from telebot import types

# ==== НАСТРОЙКИ ====
TOKEN = os.environ["8807088459:AAHXxXHDhQMfj7jPglmT9Ffm41Noc1g1MTM"]
ADMIN_ID = int(os.environ["8772793970"])

bot = telebot.TeleBot(TOKEN)

# Храним, чего мы ждём от пользователя (текст для "Другое" / "Написать сообщение")
waiting_for = {}   # {user_id: "other" | "message"}
# Храним тему последнего запроса юзера, чтобы знать, что показать при Принять/Отклонить
last_topic = {}    # {user_id: "Предложить что-то" | "Купить что-то" | "Попросить что-то"}

TOPICS = {
    "topic_suggest": "Предложить что-то",
    "topic_buy": "Купить что-то",
    "topic_ask": "Попросить что-то",
}


def main_menu():
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("📞 Связаться", callback_data="contact"))
    kb.add(types.InlineKeyboardButton("✉️ Написать сообщение", callback_data="write_message"))
    return kb


def topics_menu():
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("Предложить что-то", callback_data="topic_suggest"))
    kb.add(types.InlineKeyboardButton("Купить что-то", callback_data="topic_buy"))
    kb.add(types.InlineKeyboardButton("Попросить что-то", callback_data="topic_ask"))
    kb.add(types.InlineKeyboardButton("Другое", callback_data="topic_other"))
    return kb


def decision_menu(user_id):
    kb = types.InlineKeyboardMarkup()
    kb.add(
        types.InlineKeyboardButton("✅ Принять", callback_data=f"accept_{user_id}"),
        types.InlineKeyboardButton("❌ Отклонить", callback_data=f"decline_{user_id}"),
    )
    return kb


@bot.message_handler(commands=["start"])
def start(message):
    bot.send_message(
        message.chat.id,
        "Привет! Выберите действие:",
        reply_markup=main_menu(),
    )


@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    user_id = call.from_user.id
    username = call.from_user.username
    user_tag = f"@{username}" if username else f"id{user_id}"

    # --- Главное меню ---
    if call.data == "contact":
        bot.edit_message_text(
            "По какому вопросу вы хотите связаться со мной?",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=topics_menu(),
        )

    elif call.data == "write_message":
        waiting_for[user_id] = "message"
        bot.edit_message_text(
            "Напишите сообщение, которое хотите мне передать:",
            call.message.chat.id,
            call.message.message_id,
        )

    # --- Темы (кроме "Другое") ---
    elif call.data in TOPICS:
        topic_text = TOPICS[call.data]
        last_topic[user_id] = topic_text

        bot.edit_message_text(
            "Ждите ответа.",
            call.message.chat.id,
            call.message.message_id,
        )

        bot.send_message(
            ADMIN_ID,
            f"📩 Новый запрос!\nОт: {user_tag} (id: {user_id})\nТема: {topic_text}",
            reply_markup=decision_menu(user_id),
        )

    elif call.data == "topic_other":
        waiting_for[user_id] = "other"
        bot.edit_message_text(
            "Напишите, по какой причине вы хотите со мной связаться:",
            call.message.chat.id,
            call.message.message_id,
        )

    # --- Решение админа ---
    elif call.data.startswith("accept_"):
        target_id = int(call.data.split("_")[1])
        bot.send_message(target_id, "✅ Ваш запрос принят, ожидайте ответа от @WexBob.")
        bot.answer_callback_query(call.id, "Вы приняли запрос.")
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)

    elif call.data.startswith("decline_"):
        target_id = int(call.data.split("_")[1])
        bot.send_message(target_id, "❌ К сожалению, ваш запрос отклонён.")
        bot.answer_callback_query(call.id, "Вы отклонили запрос.")
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)


@bot.message_handler(func=lambda message: message.from_user.id in waiting_for)
def handle_text_input(message):
    user_id = message.from_user.id
    username = message.from_user.username
    user_tag = f"@{username}" if username else f"id{user_id}"
    mode = waiting_for.pop(user_id)

    if mode == "other":
        bot.send_message(
            ADMIN_ID,
            f"📩 Новый запрос (Другое)!\nОт: {user_tag} (id: {user_id})\nПричина: {message.text}",
        )
        bot.send_message(message.chat.id, "Ждите ответа.")

    elif mode == "message":
        bot.send_message(
            ADMIN_ID,
            f"✉️ Новое сообщение!\nОт: {user_tag} (id: {user_id})\nТекст: {message.text}",
        )
        bot.send_message(message.chat.id, "Сообщение отправлено.")


import time

print("Бот запущен...")

while True:
    try:
        bot.infinity_polling(timeout=30, long_polling_timeout=30)
    except Exception as e:
        print(f"Соединение оборвалось: {e}.")
    print("Переподключение через 5 секунд...")
    time.sleep(5)
