import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import sqlite3
from datetime import datetime
import time
import os

TOKEN = "8767564876:AAFR64adQEhmVnVkNfDYvz01ElhXOfY1HC8"
ADMIN_ID = "8225243898"

CHANNELS = [
    {"name": "CHANNEL 1", "username": "@wsaddmwork", "link": "https://t.me/wsaddmwork"},
    {"name": "CHANNEL 2", "username": "@normadahs", "link": "https://t.me/normadahs"},
    {"name": "CHANNEL 3", "username": "@jssbsjggh", "link": "https://t.me/jssbsjggh"},
    {"name": "CHANNEL 4", "username": "@civicduggu", "link": "https://t.me/civicduggu"},
    {"name": "CHANNEL 5", "username": "@highhighlo", "link": "https://t.me/highhighlo"}
]

# Render ke liye PORT setting
PORT = int(os.environ.get('PORT', 8080))

def get_db():
    return sqlite3.connect('refer.db', check_same_thread=False)

# Create tables
db = get_db()
c = db.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS users
             (user_id TEXT PRIMARY KEY,
              coins INTEGER DEFAULT 10,
              usdt REAL DEFAULT 0,
              usdt_address TEXT,
              upi_id TEXT,
              join_date TEXT)''')
c.execute('''CREATE TABLE IF NOT EXISTS referrals
             (user_id TEXT, referred_id TEXT, date TEXT)''')
db.commit()
db.close()

bot = telebot.TeleBot(TOKEN)

def check_channels(user_id):
    for ch in CHANNELS:
        try:
            m = bot.get_chat_member(ch["username"], user_id)
            if m.status not in ['member', 'administrator', 'creator']:
                return False
        except:
            return False
    return True

def channels_kb():
    kb = InlineKeyboardMarkup(row_width=1)
    for ch in CHANNELS:
        kb.add(InlineKeyboardButton(f"📢 Join {ch['name']}", url=ch["link"]))
    kb.add(InlineKeyboardButton("✅ Verify", callback_data="verify"))
    return kb

def main_kb():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("💰 Balance", callback_data="bal"),
        InlineKeyboardButton("👥 Refer", callback_data="ref"),
        InlineKeyboardButton("🎁 Daily", callback_data="daily"),
        InlineKeyboardButton("💸 Withdraw", callback_data="withdraw_menu"),
        InlineKeyboardButton("⚙️ Settings", callback_data="settings"),
        InlineKeyboardButton("📊 Stats", callback_data="stats")
    )
    return kb

def settings_kb():
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(
        InlineKeyboardButton("🏦 Set UPI ID", callback_data="set_upi"),
        InlineKeyboardButton("💎 Set USDT Address", callback_data="set_usdt"),
        InlineKeyboardButton("👁️ View Details", callback_data="view_details"),
        InlineKeyboardButton("🔙 Back", callback_data="back_menu")
    )
    return kb

def withdraw_kb():
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(
        InlineKeyboardButton("🏦 UPI (Min 50 coins)", callback_data="wd_upi"),
        InlineKeyboardButton("💎 USDT (Min 0.25 USDT)", callback_data="wd_usdt"),
        InlineKeyboardButton("🔙 Back", callback_data="back_menu")
    )
    return kb

@bot.message_handler(commands=['start'])
def start(msg):
    uid = str(msg.chat.id)
    
    if not check_channels(uid):
        bot.reply_to(msg, "❌ Please join all channels first!", reply_markup=channels_kb())
        return
    
    db = get_db()
    c = db.cursor()
    c.execute("SELECT * FROM users WHERE user_id=?", (uid,))
    if not c.fetchone():
        c.execute("INSERT INTO users (user_id, join_date) VALUES (?, ?)", (uid, str(datetime.now())))
        db.commit()
    
    c.execute("SELECT coins, usdt FROM users WHERE user_id=?", (uid,))
    row = c.fetchone()
    coins = row[0] if row else 10
    usdt = row[1] if row else 0
    db.close()
    
    link = f"https://t.me/{bot.get_me().username}?start={uid}"
    bot.reply_to(msg,
        f"🎉 WELCOME!\n\n"
        f"💰 Coins: {coins}\n"
        f"💎 USDT: {usdt}\n\n"
        f"🔗 {link}\n\n"
        f"📌 Per Refer: +10 Coins + 0.05 USDT\n"
        f"📌 Daily: +5 Coins + 0.02 USDT",
        reply_markup=main_kb())

@bot.callback_query_handler(func=lambda call: True)
def handle(call):
    uid = str(call.from_user.id)
    
    try:
        if call.data == "verify":
            if check_channels(uid):
                bot.edit_message_text("✅ Verified! Send /start again", call.message.chat.id, call.message.message_id)
            else:
                bot.answer_callback_query(call.id, "❌ Join all channels!", True)
        
        elif call.data == "bal":
            db = get_db()
            c = db.cursor()
            c.execute("SELECT coins, usdt FROM users WHERE user_id=?", (uid,))
            coins, usdt = c.fetchone()
            db.close()
            bot.answer_callback_query(call.id, f"💰 Coins: {coins}\n💎 USDT: {usdt}", True)
        
        elif call.data == "ref":
            link = f"https://t.me/{bot.get_me().username}?start={uid}"
            bot.answer_callback_query(call.id, f"🔗 {link}\n\n+10 Coins + 0.05 USDT per refer!", True)
        
        elif call.data == "daily":
            db = get_db()
            c = db.cursor()
            c.execute("UPDATE users SET coins = coins + 5, usdt = usdt + 0.02 WHERE user_id=?", (uid,))
            db.commit()
            c.execute("SELECT coins, usdt FROM users WHERE user_id=?", (uid,))
            coins, usdt = c.fetchone()
            db.close()
            bot.answer_callback_query(call.id, f"🎁 +5 Coins + 0.02 USDT!\nNow: {coins} coins, {usdt} USDT", True)
        
        elif call.data == "settings":
            bot.edit_message_text("⚙️ SETTINGS", call.message.chat.id, call.message.message_id, reply_markup=settings_kb())
        
        elif call.data == "set_upi":
            msg = bot.send_message(call.message.chat.id, "🏦 Send your UPI ID:")
            bot.register_next_step_handler(msg, save_upi)
        
        elif call.data == "set_usdt":
            msg = bot.send_message(call.message.chat.id, "💎 Send your USDT BEP20 Address:")
            bot.register_next_step_handler(msg, save_usdt)
        
        elif call.data == "view_details":
            db = get_db()
            c = db.cursor()
            c.execute("SELECT upi_id, usdt_address FROM users WHERE user_id=?", (uid,))
            row = c.fetchone()
            db.close()
            upi = row[0] if row and row[0] else "Not set"
            usdt_addr = row[1] if row and row[1] else "Not set"
            bot.answer_callback_query(call.id, f"🏦 UPI: {upi}\n💎 USDT: {usdt_addr}", True)
        
        elif call.data == "withdraw_menu":
            bot.edit_message_text("💸 WITHDRAW\n\nUPI: Min 50 coins\nUSDT: Min 0.25 USDT", call.message.chat.id, call.message.message_id, reply_markup=withdraw_kb())
        
        elif call.data == "wd_upi":
            db = get_db()
            c = db.cursor()
            c.execute("SELECT coins, upi_id FROM users WHERE user_id=?", (uid,))
            coins, upi = c.fetchone()
            db.close()
            
            if not upi:
                bot.answer_callback_query(call.id, "❌ Set UPI ID first!", True)
            elif coins < 50:
                bot.answer_callback_query(call.id, f"❌ Need 50 coins! You have {coins}", True)
            else:
                bot.answer_callback_query(call.id, f"✅ Withdrawal request sent!\nAmount: {coins} coins", True)
                bot.send_message(ADMIN_ID, f"💰 Withdrawal!\nUser: {uid}\nCoins: {coins}\nUPI: {upi}")
        
        elif call.data == "wd_usdt":
            db = get_db()
            c = db.cursor()
            c.execute("SELECT usdt, usdt_address FROM users WHERE user_id=?", (uid,))
            usdt, addr = c.fetchone()
            db.close()
            
            if not addr:
                bot.answer_callback_query(call.id, "❌ Set USDT Address first!", True)
            elif usdt < 0.25:
                bot.answer_callback_query(call.id, f"❌ Need 0.25 USDT! You have {usdt}", True)
            else:
                bot.answer_callback_query(call.id, f"✅ USDT withdrawal sent!\nAmount: {usdt} USDT", True)
                bot.send_message(ADMIN_ID, f"💎 USDT Withdrawal!\nUser: {uid}\nUSDT: {usdt}\nAddress: {addr}")
        
        elif call.data == "stats":
            db = get_db()
            c = db.cursor()
            c.execute("SELECT coins, usdt FROM users WHERE user_id=?", (uid,))
            coins, usdt = c.fetchone()
            c.execute("SELECT COUNT(*) FROM referrals WHERE user_id=?", (uid,))
            refs = c.fetchone()[0]
            db.close()
            bot.answer_callback_query(call.id, f"📊 YOUR STATS\n💰 Coins: {coins}\n💎 USDT: {usdt}\n👥 Referrals: {refs}", True)
        
        elif call.data == "back_menu":
            db = get_db()
            c = db.cursor()
            c.execute("SELECT coins, usdt FROM users WHERE user_id=?", (uid,))
            coins, usdt = c.fetchone()
            db.close()
            bot.edit_message_text(f"🎉 MAIN MENU\n💰 Coins: {coins}\n💎 USDT: {usdt}", call.message.chat.id, call.message.message_id, reply_markup=main_kb())
    
    except Exception as e:
        print(f"Error: {e}")
        bot.answer_callback_query(call.id, "Error! Try again.", True)

def save_upi(msg):
    uid = str(msg.from_user.id)
    upi = msg.text.strip()
    db = get_db()
    c = db.cursor()
    c.execute("UPDATE users SET upi_id = ? WHERE user_id=?", (upi, uid))
    db.commit()
    db.close()
    bot.reply_to(msg, f"✅ UPI Saved: {upi}")
    start(msg)

def save_usdt(msg):
    uid = str(msg.from_user.id)
    addr = msg.text.strip()
    db = get_db()
    c = db.cursor()
    c.execute("UPDATE users SET usdt_address = ? WHERE user_id=?", (addr, uid))
    db.commit()
    db.close()
    bot.reply_to(msg, f"✅ USDT Address Saved!")
    start(msg)

if __name__ == "__main__":
    print("🤖 Bot is running on Render!")
    while True:
        try:
            bot.infinity_polling(timeout=60, skip_pending=True)
        except Exception as e:
            print(f"Error: {e}, restarting...")
            time.sleep(10)

