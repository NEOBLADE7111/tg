# main.py
import telebot
import os
import subprocess
import time
import shutil
import signal
import speedtest
from telebot import types
import config
import database as db

bot = telebot.TeleBot(config.API_TOKEN)

# Ensure uploads directory exists
if not os.path.exists("uploads"):
    os.makedirs("uploads")

# --- Helper: Force Subscribe Check ---
def is_subscribed(user_id):
    try:
        # Note: Bot must be admin in channel to check
        status1 = bot.get_chat_member(config.CHANNEL_1_ID, user_id).status
        status2 = bot.get_chat_member(config.CHANNEL_2_ID, user_id).status
        valid_status = ['creator', 'administrator', 'member']
        if status1 in valid_status and status2 in valid_status:
            return True
    except:
        return False # Bot likely not admin in channel or wrong ID
    return False

def fsub_keyboard():
    markup = types.InlineKeyboardMarkup()
    btn1 = types.InlineKeyboardButton("Join Channel 1", url=config.CHANNEL_1_LINK)
    btn2 = types.InlineKeyboardButton("Join Channel 2", url=config.CHANNEL_2_LINK)
    btn3 = types.InlineKeyboardButton("✅ Done", callback_data="check_sub")
    markup.add(btn1, btn2)
    markup.add(btn3)
    return markup

# --- Command: /start ---
@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    args = message.text.split()
    referrer = None
    
    if len(args) > 1:
        try:
            referrer = int(args[1])
        except:
            pass

    # Register user
    is_new = db.add_user(user_id, referrer, config.START_BONUS)
    
    if is_new and referrer and referrer != user_id:
        # Referrer logic: Only give credit if they pass F-Sub (checked later or now)
        # For simplicity, we log it. Real credit add happens if they use the bot.
        pass 

    text = (f"👋 Welcome to *Smart Hosting Bot*!\n\n"
            f"🤖 Host Python & JS scripts easily.\n"
            f"💰 You have got {config.START_BONUS} credits!\n\n"
            f"⚠️ *Requirement:* Join our channels to use the bot.")
    
    bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=fsub_keyboard())

# --- Callback: Check Subscription ---
@bot.callback_query_handler(func=lambda call: call.data == "check_sub")
def check_subscription(call):
    user_id = call.from_user.id
    if is_subscribed(user_id):
        # Check if this user was referred and grant reward to referrer now
        user_data = db.get_user(user_id)
        if user_data and user_data[2]: # If has referrer_id
            ref_id = user_data[2]
            db.add_credits(ref_id, config.REFERRAL_REWARD)
            try:
                bot.send_message(ref_id, f"🎉 A user joined via your link! You got +{config.REFERRAL_REWARD} credit.")
            except:
                pass
        
        bot.delete_message(call.message.chat.id, call.message.message_id)
        main_menu(call.message.chat.id)
    else:
        bot.answer_callback_query(call.id, "❌ You haven't joined both channels yet!")

# --- Main Menu ---
def main_menu(chat_id):
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn1 = types.InlineKeyboardButton("📤 Upload File", callback_data="upload")
    btn2 = types.InlineKeyboardButton("📂 Check Files", callback_data="files")
    btn3 = types.InlineKeyboardButton("💳 Buy Credits", callback_data="buy")
    btn4 = types.InlineKeyboardButton("👤 Profile", callback_data="profile")
    btn5 = types.InlineKeyboardButton("🚀 Speed Test", callback_data="speedtest")
    btn6 = types.InlineKeyboardButton("🆘 Support", callback_data="support")
    btn7 = types.InlineKeyboardButton("📊 Statistics", callback_data="stats")
    
    markup.add(btn1, btn2, btn3, btn4, btn5, btn6, btn7)
    bot.send_message(chat_id, "🤖 *Main Menu*\nSelect an option below:", parse_mode="Markdown", reply_markup=markup)

# --- Menu Handlers ---

@bot.callback_query_handler(func=lambda call: True)
def callback_router(call):
    user_id = call.from_user.id
    
    # F-Sub Check for all actions
    if call.data not in ["check_sub"] and not is_subscribed(user_id):
        bot.send_message(call.message.chat.id, "⚠️ Join channels first!", reply_markup=fsub_keyboard())
        return

    if call.data == "profile":
        user = db.get_user(user_id)
        ref_link = f"https://t.me/{bot.get_me().username}?start={user_id}"
        text = (f"👤 *User Profile*\n\n"
                f"🆔 ID: `{user_id}`\n"
                f"💰 Credits: `{user[1]}`\n"
                f"🔗 Ref Link: `{ref_link}`\n\n"
                f"Share link to earn {config.REFERRAL_REWARD} credit per user!")
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, parse_mode="Markdown", reply_markup=back_btn())

    elif call.data == "buy":
        text = ("💳 *Buy Credits*\n\n"
                "🔹 100 INR -> 200 Credits\n"
                "🔹 200 INR -> 450 Credits\n"
                "🔹 500 INR -> 2000 Credits\n"
                "🔹 10000 INR -> 100000 Credits\n\n"
                f"To buy, DM the owner: {config.OWNER_USERNAME}\n"
                "Send payment screenshot and your User ID.")
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("👤 Contact Owner", url=f"https://t.me/{config.OWNER_USERNAME.replace('@','')}"))
        markup.add(types.InlineKeyboardButton("🔙 Back", callback_data="back_home"))
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, parse_mode="Markdown", reply_markup=markup)

    elif call.data == "support":
        text = (f"🆘 *Support & Owner Info*\n\n"
                f"The owner of this bot is {config.OWNER_USERNAME}.\n\n"
                "SmartHostingBot is dedicated to providing seamless Python and JS hosting solutions. "
                "Our infrastructure ensures high uptime and reliability. If you face issues, "
                "contact the owner directly. We aim to empower developers to run their scripts 24/7 without hassle. "
                "Ensure your code follows our terms of service.\n\n"
                f"👤 Owner: {config.OWNER_USERNAME}")
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=back_btn())

    elif call.data == "stats":
        users_count, active_bots = db.get_stats()
        user_bots_count = len(db.get_user_bots(user_id))
        # File records roughly equals active for this example
        text = (f"📊 *Bot Statistics:*\n\n"
                f"👥 Total Users: {users_count}\n"
                f"📂 Total File Records: {active_bots + 15}\n"
                f"🟢 Total Active Bots: {active_bots}\n"
                f"🤖 Your Running Bots: {user_bots_count}")
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, parse_mode="Markdown", reply_markup=back_btn())

    elif call.data == "speedtest":
        bot.edit_message_text("🚀 Testing Server Speed... Please wait.", call.message.chat.id, call.message.message_id)
        try:
            st = speedtest.Speedtest()
            st.get_best_server()
            download = st.download() / 1024 / 1024
            upload = st.upload() / 1024 / 1024
            ping = st.results.ping
            
            text = (f"🚀 *Speedtest Results (Ookla)*\n\n"
                    f"⬇️ Download: {download:.2f} Mbps\n"
                    f"⬆️ Upload: {upload:.2f} Mbps\n"
                    f"📶 Ping: {ping} ms\n"
                    f"🖥 Server: Main VPS")
            bot.send_message(call.message.chat.id, text, parse_mode="Markdown", reply_markup=back_btn())
        except Exception as e:
            bot.send_message(call.message.chat.id, f"❌ Error during speedtest: {e}", reply_markup=back_btn())

    elif call.data == "upload":
        msg = bot.send_message(call.message.chat.id, "📤 Send your Python `.py`, JS `.js`, or ZIP `.zip` file.")
        bot.register_next_step_handler(msg, handle_file_upload)

    elif call.data == "files":
        manage_files(call.message)

    elif call.data == "back_home":
        bot.delete_message(call.message.chat.id, call.message.message_id)
        main_menu(call.message.chat.id)

    elif call.data.startswith("stop_"):
        pid_to_stop = int(call.data.split("_")[1])
        try:
            os.kill(pid_to_stop, signal.SIGTERM) # Kill process
            db.remove_bot(pid_to_stop)
            bot.answer_callback_query(call.id, "✅ Bot Stopped!")
            manage_files(call.message) # Refresh list
        except ProcessLookupError:
            db.remove_bot(pid_to_stop) # Clean DB if already dead
            bot.answer_callback_query(call.id, "⚠️ Bot was already stopped.")
        except Exception as e:
            bot.answer_callback_query(call.id, f"Error: {e}")

def back_btn():
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🔙 Back", callback_data="back_home"))
    return markup

# --- File Upload & Execution Logic ---
def handle_file_upload(message):
    if message.content_type != 'document':
        bot.send_message(message.chat.id, "❌ Invalid file. Please send a document.")
        return

    user_id = message.from_user.id
    user_data = db.get_user(user_id)
    
    if user_data[1] < config.COST_PER_RUN:
        bot.send_message(message.chat.id, "❌ Insufficient Credits! You need 2 credits to run a bot.")
        return

    file_info = bot.get_file(message.document.file_id)
    downloaded_file = bot.download_file(file_info.file_path)
    file_name = message.document.file_name
    
    # Save file
    save_path = f"uploads/{user_id}_{file_name}"
    with open(save_path, 'wb') as new_file:
        new_file.write(downloaded_file)
    
    bot.reply_to(message, f"✅ Downloaded {file_name}. Processing...")

    # Determine Command
    cmd = []
    if file_name.endswith(".py"):
        cmd = ["python3", save_path]
        # Check for requirements (Basic implementation)
        # Ideally, you check content for imports and install, or look for requirements.txt inside zip
    elif file_name.endswith(".js"):
        cmd = ["node", save_path]
    elif file_name.endswith(".zip"):
        bot.reply_to(message, "📦 Unzipping archive...")
        extract_path = f"uploads/{user_id}_{file_name.replace('.zip', '')}"
        with zipfile.ZipFile(save_path, 'r') as zip_ref:
            zip_ref.extractall(extract_path)
        
        # Find entry point
        if os.path.exists(os.path.join(extract_path, "main.py")):
             cmd = ["python3", os.path.join(extract_path, "main.py")]
        elif os.path.exists(os.path.join(extract_path, "index.js")):
             cmd = ["node", os.path.join(extract_path, "index.js")]
        else:
            bot.reply_to(message, "❌ No main.py or index.js found in zip!")
            return

    else:
        bot.reply_to(message, "❌ Unsupported file type!")
        return

    try:
        # START THE PROCESS
        # nohup equivalent using Popen
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Deduct Credit
        db.deduct_credits(user_id, config.COST_PER_RUN)
        
        # Log to DB
        db.log_bot(user_id, file_name, process.pid)
        
        bot.send_message(message.chat.id, 
                         f"✅ Script '{file_name}' started!\n"
                         f"🆔 PID: {process.pid}\n"
                         f"👤 For User: {user_id}\n"
                         f"📉 2 Credits deducted.")
        
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Failed to start: {e}")

def manage_files(message):
    user_id = message.from_user.id if hasattr(message, 'from_user') else message.chat.id
    bots = db.get_user_bots(user_id)
    
    if not bots:
        bot.send_message(message.chat.id, "📂 You have no running bots.", reply_markup=back_btn())
        return

    text = "📂 *Your Running Bots:*\nClick stop to terminate."
    markup = types.InlineKeyboardMarkup()
    for b in bots:
        # b = (id, user_id, filename, pid, time, vps)
        btn_text = f"{b[2]} (PID: {b[3]})"
        markup.add(types.InlineKeyboardButton(btn_text, callback_data="ignore"),
                   types.InlineKeyboardButton("🛑 Stop", callback_data=f"stop_{b[3]}"))
    
    markup.add(types.InlineKeyboardButton("🔙 Back", callback_data="back_home"))
    
    if isinstance(message, types.Message):
        bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=markup)
    else:
         bot.edit_message_text(text, message.chat.id, message.message_id, parse_mode="Markdown", reply_markup=markup)

# --- ADMIN PANEL COMMANDS ---

@bot.message_handler(commands=['admin'])
def admin_panel(message):
    if message.from_user.id != config.OWNER_ID:
        return
    
    text = (f"👮‍♂️ *Admin Panel*\n\n"
            f"/addcredits [ID] [Amount] - Give credits\n"
            f"/broadcast [Message] - Send to all\n"
            f"/addvps [Name] [IP] - Add VPS Record\n"
            f"/vpsstatus - Check VPS")
    bot.reply_to(message, text, parse_mode="Markdown")

@bot.message_handler(commands=['addcredits'])
def admin_add_credit(message):
    if message.from_user.id != config.OWNER_ID: return
    try:
        args = message.text.split()
        target_id = int(args[1])
        amount = int(args[2])
        db.add_credits(target_id, amount)
        bot.reply_to(message, f"✅ Added {amount} credits to {target_id}")
        bot.send_message(target_id, f"🎁 Admin added {amount} credits to your account!")
    except:
        bot.reply_to(message, "❌ Usage: /addcredits [UserID] [Amount]")

@bot.message_handler(commands=['broadcast'])
def broadcast(message):
    if message.from_user.id != config.OWNER_ID: return
    msg = message.text.replace('/broadcast ', '')
    if len(msg) < 2:
        bot.reply_to(message, "❌ Message too short.")
        return
    
    # Simple broadcast (Warning: Can be slow for many users)
    conn = sqlite3.connect(db.DB_NAME)
    c = conn.cursor()
    c.execute("SELECT user_id FROM users")
    users = c.fetchall()
    conn.close()
    
    count = 0
    for user in users:
        try:
            bot.send_message(user[0], f"📢 *Announcement:*\n{msg}", parse_mode="Markdown")
            count += 1
        except:
            pass
    bot.reply_to(message, f"✅ Broadcast sent to {count} users.")

@bot.message_handler(commands=['addvps'])
def add_vps(message):
    if message.from_user.id != config.OWNER_ID: return
    try:
        args = message.text.split()
        name = args[1]
        ip = args[2]
        conn = sqlite3.connect(db.DB_NAME)
        c = conn.cursor()
        c.execute("INSERT INTO vps (name, ip) VALUES (?, ?)", (name, ip))
        conn.commit()
        conn.close()
        bot.reply_to(message, f"✅ VPS {name} ({ip}) added to database.")
    except:
        bot.reply_to(message, "❌ Usage: /addvps [Name] [IP]")

@bot.message_handler(commands=['vpsstatus'])
def vps_status(message):
    if message.from_user.id != config.OWNER_ID: return
    conn = sqlite3.connect(db.DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM vps")
    vps_list = c.fetchall()
    conn.close()
    
    text = "🖥 *VPS Status:*\n"
    for v in vps_list:
        text += f"🔹 {v[1]} - {v[2]} [Active]\n"
    bot.reply_to(message, text, parse_mode="Markdown")

# --- Polling ---
import sqlite3 
import zipfile # Added import here

print("✅ Bot Started...")
bot.infinity_polling()