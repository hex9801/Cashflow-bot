import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import sqlite3
from datetime import datetime, timedelta
import threading
import time

# ========== APNA TOKEN YAHAN DAALO ==========
TOKEN = "8369630531:AAHOrn2NYAIz3KjOHuCpWqJSt5mvanVZtbM"
# ===========================================

# ========== ADMIN ID (APNA TELEGRAM ID DALO) ==========
ADMIN_ID = "8225243898 "  # Apna Telegram ID yahan daalo!
# ======================================================

# ========== 5 CHANNELS LIST (Yahan apne channels daalo) ==========
CHANNELS = [
    {"name": "MAIN CHANNEL", "username": "@wsaddmwork", "link": "https://t.me/+rhNMZAW_fvo2MmM1"},
    {"name": "SUPPORT", "username": "@normadahs", "link": "https://t.me/+1QEWJS6lgr9mM2E1"},
    {"name": "PAYMENT", "username": "@civicduggu", "link": "https://t.me/+SYXFSkUxr35hMWRl"},
    {"name": "OFFERS", "username": "@jssbsjggh", "link": "https://t.me/+GlV8Ao9bYxc1OTM1"},
    {"name": "UPDATE", "username": "@highhighlo", "link": "https://t.me/+JlQ323gOd0ZiZDg1"}
]
# ================================================================

# ========== REWARDS & WITHDRAW SETTINGS ==========
REFERRAL_REWARD_COINS = 10
REFERRAL_REWARD_USDT = 0.05
DAILY_BONUS_COINS = 5
DAILY_BONUS_USDT = 0.02
MIN_WITHDRAW_COINS = 50
MIN_WITHDRAW_USDT = 0.25
COIN_INR_VALUE = 0.40
# =================================================

bot = telebot.TeleBot(TOKEN)

# Database
conn = sqlite3.connect('refer.db', check_same_thread=False, isolation_level=None)
conn.execute("PRAGMA journal_mode=WAL")
c = conn.cursor()

# Users table
c.execute('''CREATE TABLE IF NOT EXISTS users
             (user_id TEXT PRIMARY KEY,
              referrer_id TEXT,
              coins INTEGER DEFAULT 0,              usdt REAL DEFAULT 0,
              upi_id TEXT DEFAULT NULL,
              usdt_address TEXT DEFAULT NULL,
              joined_channels TEXT DEFAULT '',
              last_daily TEXT DEFAULT NULL,
              is_banned INTEGER DEFAULT 0,
              join_date TEXT)''')

# Referrals table
c.execute('''CREATE TABLE IF NOT EXISTS referrals
             (user_id TEXT, referred_id TEXT, reward_given INTEGER DEFAULT 0, date TEXT)''')

# Withdraw requests table
c.execute('''CREATE TABLE IF NOT EXISTS withdraw_requests
             (id INTEGER PRIMARY KEY AUTOINCREMENT,
              user_id TEXT,
              coins INTEGER DEFAULT 0,
              usdt REAL DEFAULT 0,
              method TEXT,
              address TEXT,
              inr_value REAL DEFAULT 0,
              status TEXT DEFAULT 'pending',
              date TEXT)''')

# Broadcast table
c.execute('''CREATE TABLE IF NOT EXISTS broadcast
             (id INTEGER PRIMARY KEY AUTOINCREMENT,
              message TEXT,
              date TEXT,
              status TEXT)''')
conn.commit()

# ========== CHECK IF USER JOINED ALL CHANNELS ==========
def check_all_channels(user_id):
    try:
        for channel in CHANNELS:
            member = bot.get_chat_member(channel["username"], user_id)
            if member.status not in ['member', 'administrator', 'creator']:
                return False, channel["name"]
        return True, None
    except:
        return False, "Unknown"

# ========== CHECK IF ADMIN ==========
def is_admin(user_id):
    return str(user_id) == str(ADMIN_ID)

# ========== CHANNELS JOIN KEYBOARD ==========
def channels_keyboard():
    keyboard = InlineKeyboardMarkup(row_width=1)
    for channel in CHANNELS:
        keyboard.add(InlineKeyboardButton(f"📢 Join {channel['name']}", url=channel["link"]))
    keyboard.add(InlineKeyboardButton("✅ Joined (Verify)", callback_data="verify_joined"))
    return keyboard

# ========== MAIN MENU ==========
def main_menu():
    keyboard = InlineKeyboardMarkup(row_width=2)
    buttons = [
        InlineKeyboardButton("💰 Balance", callback_data="balance"),
        InlineKeyboardButton("👥 Invite", callback_data="refer"),
        InlineKeyboardButton("🎁 Daily Bonus", callback_data="daily"),
        InlineKeyboardButton("💸 Withdraw", callback_data="withdraw_menu"),
        InlineKeyboardButton("⚙️ Payment Settings", callback_data="payment_settings"),
        InlineKeyboardButton("📊 My Stats", callback_data="stats")
    ]
    keyboard.add(*buttons)
    return keyboard

# ========== ADMIN PANEL MENU ==========
def admin_panel():
    keyboard = InlineKeyboardMarkup(row_width=2)
    buttons = [
        InlineKeyboardButton("📢 Broadcast", callback_data="admin_broadcast"),
        InlineKeyboardButton("👥 Users List", callback_data="admin_users"),
        InlineKeyboardButton("💰 Withdraw Requests", callback_data="admin_withdrawals"),
        InlineKeyboardButton("➕ Add Coins", callback_data="admin_add_coins"),
        InlineKeyboardButton("🚫 Ban User", callback_data="admin_ban"),
        InlineKeyboardButton("📊 Bot Stats", callback_data="admin_stats"),
        InlineKeyboardButton("❌ Close", callback_data="main_menu")
    ]
    keyboard.add(*buttons)
    return keyboard

# ========== PAYMENT SETTINGS MENU ==========
def payment_settings_menu():
    keyboard = InlineKeyboardMarkup(row_width=1)
    buttons = [
        InlineKeyboardButton("🏦 Set UPI ID", callback_data="set_upi"),
        InlineKeyboardButton("💎 Set USDT Address", callback_data="set_usdt"),
        InlineKeyboardButton("👁️ View Details", callback_data="view_payment"),
        InlineKeyboardButton("🔙 Back", callback_data="main_menu")
    ]
    keyboard.add(*buttons)
    return keyboard

# ========== WITHDRAW MENU ==========
def withdraw_menu():
    keyboard = InlineKeyboardMarkup(row_width=1)
    buttons = [
        InlineKeyboardButton(f"🏦 UPI (Min: {MIN_WITHDRAW_COINS} coins)", callback_data="withdraw_upi"),
        InlineKeyboardButton(f"💎 USDT (Min: {MIN_WITHDRAW_USDT} USDT)", callback_data="withdraw_usdt"),
        InlineKeyboardButton("🔙 Back", callback_data="main_menu")
    ]
    keyboard.add(*buttons)
    return keyboard

# ========== START COMMAND ==========
@bot.message_handler(commands=['start'])
def start(message):
    user_id = str(message.chat.id)
    referrer_id = message.text.replace('/start', '').strip()
    
    # Check if banned
    c.execute("SELECT is_banned FROM users WHERE user_id=?", (user_id,))
    banned = c.fetchone()
    if banned and banned[0] == 1:
        bot.reply_to(message, "🚫 **You are banned from using this bot!**", parse_mode='Markdown')
        return
    
    # Check channels
    all_joined, _ = check_all_channels(user_id)
    if not all_joined:
        bot.reply_to(message, 
                     "📢 **Please join all channels first!**\n\nAfter joining, click **✅ Joined (Verify)**",
                     reply_markup=channels_keyboard(), parse_mode='Markdown')
        return
    
    # Register user
    c.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    if not c.fetchone():
        if referrer_id and referrer_id != user_id and referrer_id != 'none':
            # Give reward to referrer
            c.execute("UPDATE users SET coins = coins + ? WHERE user_id=?", (REFERRAL_REWARD_COINS, referrer_id))
            c.execute("INSERT INTO referrals VALUES (?, ?, 1, ?)", (referrer_id, user_id, str(datetime.now())))
            try:
                bot.send_message(referrer_id, f"🎉 **New Referral!**\n💰 +{REFERRAL_REWARD_COINS} coins")
            except:
                pass
            total_coins = 10
            total_usdt = 0.02
        else:
            total_coins = 10
            total_usdt = 0
        
        c.execute("INSERT INTO users VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", 
                  (user_id, referrer_id if referrer_id else 'none', total_coins, total_usdt, None, None, '', None, 0, str(datetime.now())))
        conn.commit()
    
    c.execute("SELECT coins, usdt FROM users WHERE user_id=?", (user_id,))
    coins, usdt = c.fetchone()
    
    bot.reply_to(message, 
                 f"🎉 **Welcome to Refer & Earn Bot!**\n\n"
                 f"💰 Coins: `{coins}` (₹{coins * COIN_INR_VALUE})\n"
                 f"💎 USDT: `{usdt}`\n\n"
                 f"🔗 **Your Referral Link:**\n"
                 f"`https://t.me/{bot.get_me().username}?start={user_id}`\n\n"
                 f"🎁 Per Refer: {REFERRAL_REWARD_COINS} coins + {REFERRAL_REWARD_USDT} USDT",
                 reply_markup=main_menu(), parse_mode='Markdown')

# ========== VERIFY CHANNELS ==========
@bot.callback_query_handler(func=lambda call: call.data == "verify_joined")
def verify_joined(call):
    user_id = str(call.from_user.id)
    all_joined, _ = check_all_channels(user_id)
    
    if all_joined:
        bot.edit_message_text("✅ **Verification Successful!**\nUse /start to continue", 
                              call.message.chat.id, call.message.message_id, parse_mode='Markdown')
    else:
        bot.answer_callback_query(call.id, "❌ Please join all channels first!", show_alert=True)

# ========== BALANCE ==========
@bot.callback_query_handler(func=lambda call: call.data == "balance")
def balance(call):
    user_id = str(call.from_user.id)
    c.execute("SELECT coins, usdt FROM users WHERE user_id=?", (user_id,))
    coins, usdt = c.fetchone()
    
    bot.edit_message_text(
        f"💰 **Your Balance**\n\n"
        f"🪙 Coins: `{coins}` (₹{coins * COIN_INR_VALUE})\n"
        f"💎 USDT: `{usdt}`\n\n"
        f"💸 Min Withdrawal: {MIN_WITHDRAW_COINS} coins (₹{MIN_WITHDRAW_COINS * COIN_INR_VALUE})",
        call.message.chat.id, call.message.message_id,
        reply_markup=main_menu(), parse_mode='Markdown')

# ========== REFERRAL LINK ==========
@bot.callback_query_handler(func=lambda call: call.data == "refer")
def refer(call):
    user_id = str(call.from_user.id)
    link = f"https://t.me/{bot.get_me().username}?start={user_id}"
    
    bot.edit_message_text(
        f"👥 **Invite & Earn**\n\n"
        f"🔗 `{link}`\n\n"
        f"🎁 Per Refer: {REFERRAL_REWARD_COINS} coins (₹{REFERRAL_REWARD_COINS * COIN_INR_VALUE}) + {REFERRAL_REWARD_USDT} USDT",
        call.message.chat.id, call.message.message_id,
        reply_markup=main_menu(), parse_mode='Markdown')

# ========== DAILY BONUS ==========
@bot.callback_query_handler(func=lambda call: call.data == "daily")
def daily_bonus(call):
    user_id = str(call.from_user.id)
    today = datetime.now().date()
    
    c.execute("SELECT last_daily FROM users WHERE user_id=?", (user_id,))
    last = c.fetchone()[0]
    
    if last:
        last_date = datetime.strptime(last, '%Y-%m-%d').date()
        if last_date == today:
            bot.answer_callback_query(call.id, "❌ Already claimed today!", show_alert=True)
            return
    
    c.execute("UPDATE users SET coins = coins + ?, usdt = usdt + ?, last_daily = ? WHERE user_id=?", 
              (DAILY_BONUS_COINS, DAILY_BONUS_USDT, str(today), user_id))
    conn.commit()
    
    bot.edit_message_text(
        f"🎁 **Daily Bonus Claimed!**\n\n"
        f"✅ +{DAILY_BONUS_COINS} coins (₹{DAILY_BONUS_COINS * COIN_INR_VALUE})\n"
        f"✅ +{DAILY_BONUS_USDT} USDT",
        call.message.chat.id, call.message.message_id,
        reply_markup=main_menu(), parse_mode='Markdown')

# ========== PAYMENT SETTINGS ==========
@bot.callback_query_handler(func=lambda call: call.data == "payment_settings")
def payment_settings(call):
    bot.edit_message_text(
        f"⚙️ **Payment Settings**\n\n"
        f"Set UPI ID or USDT address for withdrawal",
        call.message.chat.id, call.message.message_id,
        reply_markup=payment_settings_menu(), parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == "set_upi")
def set_upi_prompt(call):
    msg = bot.send_message(call.message.chat.id, "🏦 **Send your UPI ID:**\nExample: `user@ybl`", parse_mode='Markdown')
    bot.register_next_step_handler(msg, save_upi)

def save_upi(message):
    user_id = str(message.from_user.id)
    upi = message.text.strip()
    c.execute("UPDATE users SET upi_id = ? WHERE user_id=?", (upi, user_id))
    conn.commit()
    bot.reply_to(message, f"✅ UPI Saved: `{upi}`", reply_markup=main_menu(), parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == "set_usdt")
def set_usdt_prompt(call):
    msg = bot.send_message(call.message.chat.id, "💎 **Send your USDT BEP20 address:**", parse_mode='Markdown')
    bot.register_next_step_handler(msg, save_usdt)

def save_usdt(message):
    user_id = str(message.from_user.id)
    address = message.text.strip()
    c.execute("UPDATE users SET usdt_address = ? WHERE user_id=?", (address, user_id))
    conn.commit()
    bot.reply_to(message, f"✅ USDT Address Saved!", reply_markup=main_menu(), parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == "view_payment")
def view_payment(call):
    user_id = str(call.from_user.id)
    c.execute("SELECT upi_id, usdt_address FROM users WHERE user_id=?", (user_id,))
    upi, usdt_addr = c.fetchone()
    
    bot.edit_message_text(
        f"👁️ **Your Payment Details**\n\n"
        f"🏦 UPI: `{upi if upi else 'Not set'}`\n"
        f"💎 USDT: `{usdt_addr if usdt_addr else 'Not set'}`",
        call.message.chat.id, call.message.message_id,
        reply_markup=payment_settings_menu(), parse_mode='Markdown')

# ========== WITHDRAW ==========
@bot.callback_query_handler(func=lambda call: call.data == "withdraw_menu")
def withdraw_menu_handler(call):
    bot.edit_message_text(
        f"💸 **Withdraw Options**\n\n"
        f"Minimum: {MIN_WITHDRAW_COINS} coins (₹{MIN_WITHDRAW_COINS * COIN_INR_VALUE})",
        call.message.chat.id, call.message.message_id,
        reply_markup=withdraw_menu(), parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == "withdraw_upi")
def withdraw_upi(call):
    user_id = str(call.from_user.id)
    c.execute("SELECT coins, upi_id FROM users WHERE user_id=?", (user_id,))
    coins, upi = c.fetchone()
    
    if not upi:
        bot.answer_callback_query(call.id, "❌ Set UPI ID first!", show_alert=True)
        return
    if coins < MIN_WITHDRAW_COINS:
        bot.answer_callback_query(call.id, f"❌ Need {MIN_WITHDRAW_COINS} coins!", show_alert=True)
        return
    
    inr_value = coins * COIN_INR_VALUE
    c.execute("INSERT INTO withdraw_requests (user_id, coins, method, address, inr_value, date) VALUES (?, ?, ?, ?, ?, ?)",
              (user_id, coins, 'UPI', upi, inr_value, str(datetime.now())))
    c.execute("UPDATE users SET coins = 0 WHERE user_id=?", (user_id,))
    conn.commit()
    
    # Notify admin
    if ADMIN_ID: 8225243898
        bot.send_message(ADMIN_ID, f"💰 **New Withdrawal Request!**\nUser: {user_id}\nAmount: {coins} coins (₹{inr_value})\nUPI: {upi}")
    
    bot.edit_message_text("✅ Withdrawal request submitted!", call.message.chat.id, call.message.message_id, reply_markup=main_menu(), parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == "withdraw_usdt")
def withdraw_usdt(call):
    user_id = str(call.from_user.id)
    c.execute("SELECT usdt, usdt_address FROM users WHERE user_id=?", (user_id,))
    usdt, address = c.fetchone()
    
    if not address:
        bot.answer_callback_query(call.id, "❌ Set USDT address first!", show_alert=True)
        return
    if usdt < MIN_WITHDRAW_USDT:
        bot.answer_callback_query(call.id, f"❌ Need {MIN_WITHDRAW_USDT} USDT!", show_alert=True)
        return
    
    c.execute("INSERT INTO withdraw_requests (user_id, usdt, method, address, date) VALUES (?, ?, ?, ?, ?)",
              (user_id, usdt, 'USDT BEP20', address, str(datetime.now())))
    c.execute("UPDATE users SET usdt = usdt - ? WHERE user_id=?", (usdt, user_id))
    conn.commit()
    
    if ADMIN_ID:
        bot.send_message(ADMIN_ID, f"💎 **New USDT Withdrawal!**\nUser: {user_id}\nAmount: {usdt} USDT\nAddress: {address}")
    
    bot.edit_message_text("✅ USDT withdrawal request submitted!", call.message.chat.id, call.message.message_id, reply_markup=main_menu(), parse_mode='Markdown')

# ========== STATS ==========
@bot.callback_query_handler(func=lambda call: call.data == "stats")
def stats(call):
    user_id = str(call.from_user.id)
    c.execute("SELECT COUNT(*) FROM referrals WHERE user_id=?", (user_id,))
    count = c.fetchone()[0]
    c.execute("SELECT coins, usdt FROM users WHERE user_id=?", (user_id,))
    coins, usdt = c.fetchone()
    
    bot.edit_message_text(
        f"📊 **Your Statistics**\n\n"
        f"👥 Referrals: {count}\n"
        f"💰 Coins: {coins}\n"
        f"💎 USDT: {usdt}\n"
        f"🎁 Total Earned: {count * REFERRAL_REWARD_COINS} coins",
        call.message.chat.id, call.message.message_id,
        reply_markup=main_menu(), parse_mode='Markdown')

# ==================== ADMIN COMMANDS ====================

@bot.message_handler(commands=['admin'])
def admin_cmd(message):
    if not is_admin(message.chat.id):
        bot.reply_to(message, "❌ You are not admin!")
        return
    
    bot.reply_to(message, "🔧 **Admin Panel**", reply_markup=admin_panel())

# ========== ADMIN: BROADCAST ==========
@bot.callback_query_handler(func=lambda call: call.data == "admin_broadcast")
def admin_broadcast_prompt(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "❌ Admin only!", show_alert=True)
        return
    
    msg = bot.send_message(call.message.chat.id, "📢 **Send message to broadcast:**\n\nType your message:")
    bot.register_next_step_handler(msg, send_broadcast)

def send_broadcast(message):
    if not is_admin(message.chat.id):
        return
    
    broadcast_msg = message.text
    c.execute("SELECT user_id FROM users")
    users = c.fetchall()
    
    success = 0
    fail = 0
    
    for user in users:
        try:
            bot.send_message(user[0], f"📢 **Broadcast Message**\n\n{broadcast_msg}", parse_mode='Markdown')
            success += 1
        except:
            fail += 1
        time.sleep(0.1)
    
    bot.reply_to(message, f"✅ Broadcast sent!\n📨 Success: {success}\n❌ Failed: {fail}")

# ========== ADMIN: USER LIST ==========
@bot.callback_query_handler(func=lambda call: call.data == "admin_users")
def admin_users(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "❌ Admin only!", show_alert=True)
        return
    
    c.execute("SELECT COUNT(*) FROM users")
    total = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM users WHERE join_date > datetime('now', '-7 days')")
    new = c.fetchone()[0]
    
    bot.edit_message_text(
        f"👥 **User Statistics**\n\n"
        f"Total Users: {total}\n"
        f"New (7 days): {new}\n\n"
        f"Use /users to get full list",
        call.message.chat.id, call.message.message_id,
        reply_markup=admin_panel(), parse_mode='Markdown')

# ========== ADMIN: WITHDRAWAL REQUESTS ==========
@bot.callback_query_handler(func=lambda call: call.data == "admin_withdrawals")
def admin_withdrawals(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "❌ Admin only!", show_alert=True)
        return
    
    c.execute("SELECT id, user_id, coins, usdt, method, address, inr_value, status, date FROM withdraw_requests WHERE status='pending' ORDER BY date DESC")
    requests = c.fetchall()
    
    if not requests:
        bot.edit_message_text("💰 No pending withdrawal requests!", call.message.chat.id, call.message.message_id, reply_markup=admin_panel(), parse_mode='Markdown')
        return
    
    text = "💰 **Pending Withdrawals**\n\n"
    for req in requests[:10]:
        text += f"ID: {req[0]}\nUser: {req[1]}\n"
        if req[2] > 0:
            text += f"Amount: {req[2]} coins (₹{req[6]})\n"
        else:
            text += f"Amount: {req[3]} USDT\n"
        text += f"Method: {req[4]}\nAddress: {req[5]}\n"
        text += f"Date: {req[8]}\n\n"
    
    text += "\nUse: /approve [ID] /reject [ID]"
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=admin_panel(), parse_mode='Markdown')

@bot.message_handler(commands=['approve'])
def approve_withdrawal(message):
    if not is_admin(message.chat.id):
        return
    
    try:
        req_id = message.text.split()[1]
        c.execute("UPDATE withdraw_requests SET status='approved' WHERE id=?", (req_id,))
        c.execute("SELECT user_id, coins, usdt, method FROM withdraw_requests WHERE id=?", (req_id,))
        user_id, coins, usdt, method = c.fetchone()
        conn.commit()
        
        bot.reply_to(message, f"✅ Withdrawal #{req_id} approved!")
        bot.send_message(user_id, f"✅ Your withdrawal request of {coins if coins>0 else usdt} {method} has been approved and processed!")
    except:
        bot.reply_to(message, "❌ Usage: /approve [request_id]")

@bot.message_handler(commands=['reject'])
def reject_withdrawal(message):
    if not is_admin(message.chat.id):
        return
    
    try:
        req_id = message.text.split()[1]
        c.execute("UPDATE withdraw_requests SET status='rejected' WHERE id=?", (req_id,))
        c.execute("SELECT user_id, coins, usdt, method FROM withdraw_requests WHERE id=?", (req_id,))
        user_id, coins, usdt, method = c.fetchone()
        
        # Refund coins
        if coins > 0:
            c.execute("UPDATE users SET coins = coins + ? WHERE user_id=?", (coins, user_id))
        else:
            c.execute("UPDATE users SET usdt = usdt + ? WHERE user_id=?", (usdt, user_id))
        conn.commit()
        
        bot.reply_to(message, f"❌ Withdrawal #{req_id} rejected and refunded!")
        bot.send_message(user_id, f"❌ Your withdrawal request was rejected. Amount refunded.")
    except:
        bot.reply_to(message, "❌ Usage: /reject [request_id]")

# ========== ADMIN: ADD COINS ==========
@bot.callback_query_handler(func=lambda call: call.data == "admin_add_coins")
def admin_add_coins_prompt(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "❌ Admin only!", show_alert=True)
        return
    
    msg = bot.send_message(call.message.chat.id, "💰 **Add Coins**\n\nSend: `user_id amount`\nExample: `123456789 100`", parse_mode='Markdown')
    bot.register_next_step_handler(msg, add_coins)

def add_coins(message):
    if not is_admin(message.chat.id):
        return
    
    try:
        parts = message.text.split()
        user_id = parts[0]
        amount = int(parts[1])
        
        c.execute("UPDATE users SET coins = coins + ? WHERE user_id=?", (amount, user_id))
        conn.commit()
        
        bot.reply_to(message, f"✅ Added {amount} coins to user {user_id}!")
        bot.send_message(user_id, f"🎉 Admin added {amount} coins to your account!")
    except:
        bot.reply_to(message, "❌ Usage: `user_id amount`")

# ========== ADMIN: BAN USER ==========
@bot.callback_query_handler(func=lambda call: call.data == "admin_ban")
def admin_ban_prompt(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "❌ Admin only!", show_alert=True)
        return
    
    msg = bot.send_message(call.message.chat.id, "🚫 **Ban User**\n\nSend: `user_id`\nExample: `123456789`", parse_mode='Markdown')
    bot.register_next_step_handler(msg, ban_user)

def ban_user(message):
    if not is_admin(message.chat.id):
        return
    
    try:
        user_id = message.text.strip()
        c.execute("UPDATE users SET is_banned = 1 WHERE user_id=?", (user_id,))
        conn.commit()
        
        bot.reply_to(message, f"✅ User {user_id} banned!")
        bot.send_message(user_id, "🚫 You have been banned from this bot!")
    except:
        bot.reply_to(message, "❌ Invalid user ID!")

# ========== ADMIN: BOT STATS ==========
@bot.callback_query_handler(func=lambda call: call.data == "admin_stats")
def admin_stats(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "❌ Admin only!", show_alert=True)
        return
    
    c.execute("SELECT COUNT(*) FROM users")
    total_users = c.fetchone()[0]
    c.execute("SELECT SUM(coins) FROM users")
    total_coins = c.fetchone()[0] or 0
    c.execute("SELECT COUNT(*) FROM withdraw_requests WHERE status='pending'")
    pending_withdrawals = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM referrals")
    total_referrals = c.fetchone()[0]
    
    bot.edit_message_text(
        f"📊 **Bot Statistics**\n\n"
        f"👥 Total Users: {total_users}\n"
        f"💰 Total Coins: {total_coins}\n"
        f"👥 Total Referrals: {total_referrals}\n"
        f"💸 Pending Withdrawals: {pending_withdrawals}\n"
        f"🎁 Daily Bonus: {DAILY_BONUS_COINS} coins\n"
        f"📈 Per Refer: {REFERRAL_REWARD_COINS} coins",
        call.message.chat.id, call.message.message_id,
        reply_markup=admin_panel(), parse_mode='Markdown')

@bot.message_handler(commands=['users'])
def list_users(message):
    if not is_admin(message.chat.id):
        return
    
    c.execute("SELECT user_id, coins, join_date FROM users ORDER BY join_date DESC LIMIT 50")
    users = c.fetchall()
    
    text = "👥 **Last 50 Users**\n\n"
    for user in users:
        text += f"ID: {user[0]}\n💰 {user[1]} coins\n📅 {user[2]}\n\n"
    
    bot.reply_to(message, text, parse_mode='Markdown')

# ========== BACK TO MAIN ==========
@bot.callback_query_handler(func=lambda call: call.data == "main_menu")
def back_to_main(call):
    user_id = str(call.from_user.id)
    c.execute("SELECT coins, usdt FROM users WHERE user_id=?", (user_id,))
    coins, usdt = c.fetchone()
    
    bot.edit_message_text(
        f"🎉 **Main Menu**\n\n💰 Coins: {coins}\n💎 USDT: {usdt}",
        call.message.chat.id, call.message.message_id,
        reply_markup=main_menu(), parse_mode='Markdown')

print("✅ Bot is running with Admin Panel!")
print(f"👑 Admin ID: {ADMIN_ID}")
print(f"📢 Channels: {len(CHANNELS)}")
bot.polling()
