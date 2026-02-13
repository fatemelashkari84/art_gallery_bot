import telebot
from telebot import types
import psycopg2
from psycopg2 import Error
from datetime import datetime
import os
from functools import wraps
# from dotenv import load_dotenv

# load_dotenv()

BOT_TOKEN = os.environ.get("BOT_TOKEN")
DB_URI = os.environ.get("DB_URI")
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")

bot = telebot.TeleBot(BOT_TOKEN)

@bot.message_handler(commands=['start'])
def start(message):
    bot.send_message(message.chat.id, "سلام، خوش آمدید🎨\nلطفا اول وارد بشید✨", reply_markup=main_menu())
user_sessions = {}
 
# -------------------------
# LOGIN SYSTEM
# -------------------------

def check_login(chat_id):
    return user_sessions.get(chat_id, False)

def login_required(func):
    @wraps(func)
    def wrapper(message, *args, **kwargs):
        if not check_login(message.chat.id):
            bot.send_message(message.chat.id, "ابتدا وارد سیستم شوید.")
            ask_for_username(message)
            return
        return func(message, *args, **kwargs)
    return wrapper

# -------------------------
# DATABASE
# -------------------------

def get_db_connection():
    try:
        return psycopg2.connect(DB_URI)
    except Error as e:
        print(e)
        return None

def create_tables():
    conn = get_db_connection()
    if conn is None:
        return
    
    cur = conn.cursor()

    # هنرمندان
    cur.execute("""
        CREATE TABLE IF NOT EXISTS artists (
            id SERIAL PRIMARY KEY,
            name VARCHAR NOT NULL,
            bio TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # آثار هنری
    cur.execute("""
        CREATE TABLE IF NOT EXISTS artworks (
            id SERIAL PRIMARY KEY,
            title VARCHAR NOT NULL,
            artist_id INTEGER REFERENCES artists(id) ON DELETE CASCADE,
            price NUMERIC,
            status VARCHAR DEFAULT 'available',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # مشتریان
    cur.execute("""
        CREATE TABLE IF NOT EXISTS clients (
            id SERIAL PRIMARY KEY,
            full_name VARCHAR NOT NULL,
            phone VARCHAR,
            email VARCHAR,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # فروش
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id SERIAL PRIMARY KEY,
            artwork_id INTEGER REFERENCES artworks(id),
            client_id INTEGER REFERENCES clients(id),
            sale_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    conn.commit()
    cur.close()
    conn.close()

# -------------------------
# MENUS
# -------------------------

def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    buttons = [
        'ورود',
        'نمایش آثار',
        'افزودن اثر',
        'نمایش هنرمندان',
        'افزودن هنرمند',
        'نمایش مشتریان',
        "افزودن مشتری",
        'ثبت فروش',
        'آثار فروخته شده',
        'خروج'
    ]
    markup.add(*buttons)
    return markup

@bot.message_handler(func=lambda m: m.text == 'ورود')
def ask_for_username(message):
    msg = bot.send_message(message.chat.id, "نام کاربری را وارد کنید:")
    bot.register_next_step_handler(msg, process_username)

def process_username(message):
    username = message.text.strip()
    
    if username != ADMIN_USERNAME:
        bot.send_message(message.chat.id, "نام کاربری اشتباه است.")
        return
    
    msg = bot.send_message(message.chat.id, "رمز عبور را وارد کنید:")
    bot.register_next_step_handler(msg, process_password)

def process_password(message):
    password = message.text.strip()
    
    if password != ADMIN_PASSWORD:
        bot.send_message(message.chat.id, "رمز عبور اشتباه است.")
        return
    
    # کاربر با موفقیت وارد شد
    user_sessions[message.chat.id] = True
    bot.send_message(message.chat.id, "ورود با موفقیت انجام شد.", reply_markup=main_menu())

# -------------------------
# SHOW ARTWORKS
# -------------------------

@bot.message_handler(func=lambda m: m.text == 'نمایش آثار')
@login_required
def show_artworks(message):
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT a.id, a.title, ar.name, a.price, a.status
        FROM artworks a
        JOIN artists ar ON a.artist_id = ar.id
        ORDER BY a.title
    """)

    rows = cur.fetchall()
    if not rows:
        bot.send_message(message.chat.id, "اثری ثبت نشده است.")
        return

    response = "لیست آثار:\n\n"
    for row in rows:
        response += f"{row[1]}\n"
        response += f"هنرمند: {row[2]}\n"
        response += f"قیمت: {row[3]}\n"
        response += f"وضعیت: {row[4]}\n"
        response += f"کد اثر: {row[0]}\n"
        response += "-"*30 + "\n"

    bot.send_message(message.chat.id, response)
    cur.close()
    conn.close()

# -------------------------
# ADD ARTIST
# -------------------------

@bot.message_handler(func=lambda m: m.text == 'افزودن هنرمند')
@login_required
def add_artist_start(message):
    msg = bot.send_message(message.chat.id, "نام هنرمند را وارد کنید:")
    bot.register_next_step_handler(msg, process_artist_name)

def process_artist_name(message):
    name = message.text.strip()
    msg = bot.send_message(message.chat.id, "بیوگرافی هنرمند را وارد کنید (اختیاری):")
    bot.register_next_step_handler(msg, process_artist_bio, name)

def process_artist_bio(message, name):
    bio = message.text.strip()
    
    conn = get_db_connection()
    cur = conn.cursor()
    
    cur.execute("""
        INSERT INTO artists (name, bio)
        VALUES (%s, %s)
        RETURNING id
    """, (name, bio if bio else None))
    
    artist_id = cur.fetchone()[0]
    conn.commit()
    
    bot.send_message(message.chat.id, f"هنرمند با موفقیت اضافه شد. کد هنرمند: {artist_id}")
    
    cur.close()
    conn.close()

# -------------------------
# ADD ARTWORK
# -------------------------

@bot.message_handler(func=lambda m: m.text == 'افزودن اثر')
@login_required
def add_artwork_start(message):
    msg = bot.send_message(message.chat.id, "عنوان اثر را وارد کنید:")
    bot.register_next_step_handler(msg, process_artwork_title)

def process_artwork_title(message):
    title = message.text.strip()
    msg = bot.send_message(message.chat.id, "کد هنرمند را وارد کنید:")
    bot.register_next_step_handler(msg, process_artwork_artist, title)

def process_artwork_artist(message, title):
    artist_id = int(message.text.strip())
    
    conn = get_db_connection()
    cur = conn.cursor()
    
    # چک کن هنرمند موجود هست
    cur.execute("SELECT id FROM artists WHERE id=%s", (artist_id,))
    if cur.fetchone() is None:
        bot.send_message(message.chat.id, "این کد هنرمند وجود ندارد. ابتدا هنرمند را اضافه کنید.")
        cur.close()
        conn.close()
        return
    
    msg = bot.send_message(message.chat.id, "قیمت اثر را وارد کنید:")
    bot.register_next_step_handler(msg, process_artwork_price, title, artist_id)
    
    cur.close()
    conn.close()

def process_artwork_artist(message, title):
    artist_id = int(message.text.strip())
    
    conn = get_db_connection()
    cur = conn.cursor()
    
    # بررسی وجود هنرمند
    cur.execute("SELECT id FROM artists WHERE id = %s", (artist_id,))
    if cur.fetchone() is None:
        bot.send_message(message.chat.id, "این کد هنرمند وجود ندارد. ابتدا هنرمند را اضافه کنید.")
        cur.close()
        conn.close()
        return
    
    msg = bot.send_message(message.chat.id, "قیمت اثر را وارد کنید:")
    bot.register_next_step_handler(msg, process_artwork_price, title, artist_id)
    
    cur.close()
    conn.close()

def process_artwork_price(message, title, artist_id):
    price = float(message.text.strip())
    
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO artworks (title, artist_id, price)
        VALUES (%s, %s, %s)
        RETURNING id
    """, (title, artist_id, price))

    art_id = cur.fetchone()[0]
    conn.commit()

    bot.send_message(message.chat.id, f"اثر با موفقیت ثبت شد. کد اثر: {art_id}")

    cur.close()
    conn.close()

# -------------------------
# SHOW ARTISTS
# -------------------------

@bot.message_handler(func=lambda m: m.text == 'نمایش هنرمندان')
@login_required
def show_artists(message):
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT id, name, bio, created_at
        FROM artists
        ORDER BY name
    """)

    rows = cur.fetchall()
    if not rows:
        bot.send_message(message.chat.id, "هیچ هنرمندی ثبت نشده است.")
        cur.close()
        conn.close()
        return

    response = "لیست هنرمندان:\n\n"
    for row in rows:
        response += f"کد هنرمند: {row[0]}\n"
        response += f"نام: {row[1]}\n"
        response += f"بیوگرافی: {row[2] if row[2] else 'ندارد'}\n"
        response += f"تاریخ ثبت: {row[3].strftime('%Y-%m-%d %H:%M')}\n"
        response += "-"*30 + "\n"

    bot.send_message(message.chat.id, response)
    cur.close()
    conn.close()

# -------------------------
# REGISTER SALE
# -------------------------

@bot.message_handler(func=lambda m: m.text == 'ثبت فروش')
@login_required
def sale_start(message):
    msg = bot.send_message(message.chat.id, "کد اثر را وارد کنید:")
    bot.register_next_step_handler(msg, process_sale_artwork)

def process_sale_artwork(message):
    artwork_id = int(message.text.strip())
    msg = bot.send_message(message.chat.id, "کد مشتری را وارد کنید:")
    bot.register_next_step_handler(msg, process_sale_client, artwork_id)

def process_sale_client(message, artwork_id):
    client_id = int(message.text.strip())

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO sales (artwork_id, client_id)
        VALUES (%s, %s)
    """, (artwork_id, client_id))

    cur.execute("""
        UPDATE artworks
        SET status = 'sold'
        WHERE id = %s
    """, (artwork_id,))

    conn.commit()

    bot.send_message(message.chat.id, "فروش با موفقیت ثبت شد.")

    cur.close()
    conn.close()

# -------------------------
# SHOW SOLD ARTWORKS
# -------------------------

@bot.message_handler(func=lambda m: m.text == 'آثار فروخته شده')
@login_required
def show_sold_artworks(message):
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT a.id, a.title, ar.name, a.price, s.sale_date, c.full_name
        FROM artworks a
        JOIN artists ar ON a.artist_id = ar.id
        JOIN sales s ON a.id = s.artwork_id
        JOIN clients c ON s.client_id = c.id
        WHERE a.status = 'sold'
        ORDER BY s.sale_date DESC
    """)

    rows = cur.fetchall()
    if not rows:
        bot.send_message(message.chat.id, "هنوز هیچ اثری فروخته نشده است.")
        cur.close()
        conn.close()
        return

    response = "لیست آثار فروخته شده:\n\n"
    for row in rows:
        response += f"کد اثر: {row[0]}\n"
        response += f"عنوان: {row[1]}\n"
        response += f"هنرمند: {row[2]}\n"
        response += f"قیمت: {row[3]}\n"
        response += f"تاریخ فروش: {row[4].strftime('%Y-%m-%d %H:%M')}\n"
        response += f"مشتری: {row[5]}\n"
        response += "-"*30 + "\n"

    bot.send_message(message.chat.id, response)
    cur.close()
    conn.close()

# -------------------------
# SHOW CLIENTS
# -------------------------

@bot.message_handler(func=lambda m: m.text == 'نمایش مشتریان')
@login_required
def show_clients(message):
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT id, full_name, phone, email, created_at
        FROM clients
        ORDER BY full_name
    """)

    rows = cur.fetchall()
    if not rows:
        bot.send_message(message.chat.id, "هیچ مشتری ثبت نشده است.")
        cur.close()
        conn.close()
        return

    response = "لیست مشتریان:\n\n"
    for row in rows:
        response += f"کد مشتری: {row[0]}\n"
        response += f"نام و نام خانوادگی: {row[1]}\n"
        response += f"شماره تماس: {row[2] if row[2] else 'ندارد'}\n"
        response += f"ایمیل: {row[3] if row[3] else 'ندارد'}\n"
        response += f"تاریخ ثبت: {row[4].strftime('%Y-%m-%d %H:%M')}\n"
        response += "-"*30 + "\n"

    bot.send_message(message.chat.id, response)
    cur.close()
    conn.close()

def process_sale_artwork(message):
    artwork_id = int(message.text.strip())
    
    conn = get_db_connection()
    cur = conn.cursor()

    # بررسی وجود اثر و وضعیت موجود بودن
    cur.execute("SELECT status FROM artworks WHERE id = %s", (artwork_id,))
    result = cur.fetchone()
    if result is None:
        bot.send_message(message.chat.id, "این کد اثر وجود ندارد. ابتدا اثر را اضافه کنید.")
        cur.close()
        conn.close()
        return
    elif result[0] != 'available':
        bot.send_message(message.chat.id, "این اثر قبلاً فروخته شده است.")
        cur.close()
        conn.close()
        return

    msg = bot.send_message(message.chat.id, "کد مشتری را وارد کنید:")
    bot.register_next_step_handler(msg, process_sale_client, artwork_id)
    
    cur.close()
    conn.close()

def process_sale_client(message, artwork_id):
    client_id = int(message.text.strip())

    conn = get_db_connection()
    cur = conn.cursor()

    # بررسی وجود مشتری
    cur.execute("SELECT id FROM clients WHERE id = %s", (client_id,))
    if cur.fetchone() is None:
        bot.send_message(message.chat.id, "این کد مشتری وجود ندارد. ابتدا مشتری را اضافه کنید.")
        cur.close()
        conn.close()
        return

    # ثبت فروش
    cur.execute("""
        INSERT INTO sales (artwork_id, client_id)
        VALUES (%s, %s)
    """, (artwork_id, client_id))

    # تغییر وضعیت اثر
    cur.execute("""
        UPDATE artworks
        SET status = 'sold'
        WHERE id = %s
    """, (artwork_id,))

    conn.commit()

    bot.send_message(message.chat.id, "فروش با موفقیت ثبت شد.")

    cur.close()
    conn.close()

# -------------------------
# ADD CLIENT
# -------------------------

@bot.message_handler(func=lambda m: m.text == 'افزودن مشتری')
@login_required
def add_client_start(message):
    msg = bot.send_message(message.chat.id, "نام و نام خانوادگی مشتری را وارد کنید:")
    bot.register_next_step_handler(msg, process_client_name)

def process_client_name(message):
    full_name = message.text.strip()
    msg = bot.send_message(message.chat.id, "شماره تماس مشتری را وارد کنید (اختیاری):")
    bot.register_next_step_handler(msg, process_client_phone, full_name)

def process_client_phone(message, full_name):
    phone = message.text.strip() if message.text.strip() else None
    msg = bot.send_message(message.chat.id, "ایمیل مشتری را وارد کنید (اختیاری):")
    bot.register_next_step_handler(msg, process_client_email, full_name, phone)

def process_client_email(message, full_name, phone):
    email = message.text.strip() if message.text.strip() else None

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO clients (full_name, phone, email)
        VALUES (%s, %s, %s)
        RETURNING id
    """, (full_name, phone, email))

    client_id = cur.fetchone()[0]
    conn.commit()

    bot.send_message(message.chat.id, f"مشتری با موفقیت اضافه شد. کد مشتری: {client_id}")

    cur.close()
    conn.close()

# -------------------------
# LOGOUT
# -------------------------

@bot.message_handler(func=lambda m: m.text == 'خروج')
@login_required
def logout_user(message):
    chat_id = message.chat.id
    # حذف وضعیت ورود
    if chat_id in user_sessions:
        user_sessions.pop(chat_id)
    
    # پیام تایید
    bot.send_message(chat_id, "به امید دیدار مجدد✨", reply_markup=types.ReplyKeyboardRemove())

# -------------------------

if __name__ == "__main__":
    create_tables()
    print("Art Gallery Bot Running...")
    bot.delete_webhook(drop_pending_updates=True)
    bot.polling(none_stop=True, skip_pending=True, allowed_updates=None)

