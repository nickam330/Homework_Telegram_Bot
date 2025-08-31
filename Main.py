import random

from token_bot import token_bot
from telebot import types, TeleBot, custom_filters
from telebot.storage import StateMemoryStorage
from telebot.handler_backends import State, StatesGroup
from Table_models import take_words, add_users, take_known_users, deleting_word, add_words

print('Start telegram bot...')


state_storage = StateMemoryStorage()
token_bot = token_bot
bot = TeleBot(token_bot, state_storage=state_storage)

known_users = take_known_users()
userStep = {}
buttons = []


def show_hint(*lines):
    return '\n'.join(lines)


def show_target(data):
    return f"{data['target_word']} -> {data['translate_word']}"


class Command:
    ADD_WORD = 'Добавить слово ➕'
    DELETE_WORD = 'Удалить слово🔙'
    NEXT = 'Дальше ⏭'


class MyStates(StatesGroup):
    target_word = State()
    translate_word = State()
    another_words = State()
    target_word_id = State()
    word_in_r = State()
    word_in_n = State()


def get_user_step(uid):
    if uid in userStep:
        return userStep[uid]
    else:
        known_users.append(uid)
        userStep[uid] = 0
        print("New user detected, who hasn't used \"/start\" yet")
        return 0


def process_add_r_word(message):
    try:
        word_in_r = message.text
        if len(word_in_r) <= 50:
            msg = bot.send_message(message.chat.id, f'Теперь введите это слова на английском')
            bot.register_next_step_handler(msg, process_add_n_word)
            bot.set_state(message.from_user.id, MyStates.target_word, message.chat.id)
            with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
                data['word_in_r'] = word_in_r
        else:
            bot.reply_to(message, 'В слове не должно быть больше 50 букв. Попробуйте снова')
            msg_r = bot.send_message(message.chat.id, f'Введите слово, которое хотите добавить на русском') ###
            bot.register_next_step_handler(msg_r, process_add_r_word) ###
    except Exception:
        bot.reply_to(message, 'Что-то пошло не так. Попробуйте снова.')


def process_add_n_word(message):
    try:
        word_in_n = message.text
        if len(word_in_n) <= 50:
            with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
                word_in_r = data['word_in_r']
                cid = message.chat.id
                to_long_word = add_words(cid, word_in_r, word_in_n)
                if to_long_word:
                    bot.send_message(message.chat.id, 'Слово уже есть в словаре!')
                else:
                    bot.send_message(message.chat.id, 'Слово добавлено!')
        else:
            bot.reply_to(message, 'В слове не должно быть больше 50 букв. Попробуйте снова')
            msg = bot.send_message(message.chat.id, f'Теперь введите это слова на английском')  ####
            bot.register_next_step_handler(msg, process_add_n_word)  ####
    except Exception:
        bot.reply_to(message, 'Что-то пошло не так. Попробуйте снова.')



@bot.message_handler(commands=['cards', 'start'])
def create_cards(message):
    cid = message.chat.id
    if cid not in known_users:
        add_users(cid)
        known_users.append(cid)
        userStep[cid] = 0
        bot.send_message(cid, "Hello, stranger, let study English...")
    markup = types.ReplyKeyboardMarkup(row_width=2)

    global buttons
    buttons = []
    selected_words = take_words(cid)
    target_word = selected_words[1]
    translate = selected_words[0]
    target_word_id = selected_words[5]
    target_word_btn = types.KeyboardButton(target_word)
    buttons.append(target_word_btn)
    others = [selected_words[2], selected_words[3], selected_words[4]]
    other_words_btns = [types.KeyboardButton(word) for word in others]
    buttons.extend(other_words_btns)
    random.shuffle(buttons)
    next_btn = types.KeyboardButton(Command.NEXT)
    add_word_btn = types.KeyboardButton(Command.ADD_WORD)
    delete_word_btn = types.KeyboardButton(Command.DELETE_WORD)
    buttons.extend([next_btn, add_word_btn, delete_word_btn])

    markup.add(*buttons)

    greeting = f"Выбери перевод слова:\n🇷🇺 {translate}"
    bot.send_message(message.chat.id, greeting, reply_markup=markup)

    bot.set_state(message.from_user.id, MyStates.target_word, message.chat.id)
    with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
        data['target_word'] = target_word
        data['translate_word'] = translate
        data['other_words'] = others
        data['target_word_id'] = target_word_id


@bot.message_handler(func=lambda message: message.text == Command.NEXT)
def next_cards(message):
    create_cards(message)


@bot.message_handler(func=lambda message: message.text == Command.DELETE_WORD)
def delete_word(message):
    with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
        answer = deleting_word(data['target_word_id'], message.chat.id)
        if answer:
            bot.send_message(message.chat.id, answer)
        else:
            bot.send_message(message.chat.id, f'Слово "{data['translate_word']}" удалено')


@bot.message_handler(func=lambda message: message.text == Command.ADD_WORD)
def add_word(message):
    cid = message.chat.id
    userStep[cid] = 1

    msg_r = bot.send_message(cid, f'Введите слово, которое хотите добавить на русском')
    bot.register_next_step_handler(msg_r, process_add_r_word)


@bot.message_handler(func=lambda message: True, content_types=['text'])
def message_reply(message):
    text = message.text
    markup = types.ReplyKeyboardMarkup(row_width=2)
    with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
        target_word = data['target_word']
        if text == target_word:
            hint = show_target(data)
            hint_text = ["Отлично!❤", hint]
            next_btn = types.KeyboardButton(Command.NEXT)
            add_word_btn = types.KeyboardButton(Command.ADD_WORD)
            delete_word_btn = types.KeyboardButton(Command.DELETE_WORD)
            buttons.extend([next_btn, add_word_btn, delete_word_btn])
            hint = show_hint(*hint_text)
        else:
            for btn in buttons:
                if btn.text == text:
                    btn.text = text + '❌'
                    break
            hint = show_hint("Допущена ошибка!",
                             f"Попробуй ещё раз вспомнить слово 🇷🇺{data['translate_word']}")
    bot.send_message(message.chat.id, hint, reply_markup=markup)


bot.add_custom_filter(custom_filters.StateFilter(bot))

bot.infinity_polling(skip_pending=True)