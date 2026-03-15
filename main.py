import telebot, razorpay, json, os, uuid, time, random
from telebot import types
from datetime import datetime, timedelta

# --- CONFIG ---
TOKEN = "8605579853:AAGQMIxX30j93GPpH7RnDlBrGvU_ieur7wA"
RZP_ID = "rzp_test_SR49M7WzYgNEca"
RZP_SEC = "nQK3qocixBFneDLbn5uHMb5y"
ADMIN_ID = 7004552573
DB_FILE = "army_final_db.json"

# Threading disable karke dekhte hain agar Railway crash kar raha hai
bot = telebot.TeleBot(TOKEN, threaded=False)
rzp = razorpay.Client(auth=(RZP_ID, RZP_SEC))

# --- DATABASE ENGINE ---
def load_db():
    if not os.path.exists(DB_FILE):
        return {"users": {}, "coupons": {"Basic 1": [], "Basic 2": [], "Basic 5": []}, "orders": {}}
    try:
        with open(DB_FILE, 'r') as f:
            data = json.load(f)
            # Ensure essential keys exist
            if "orders" not in data: data["orders"] = {}
            return data
    except:
        return {"users": {}, "coupons": {"Basic 1": [], "Basic 2": [], "Basic 5": []}, "orders": {}}

def save_db(data):
    with open(DB_FILE, 'w') as f:
        json.dump(data, f, indent=4)

# --- KEYBOARDS ---
def main_menu():
    mk = types.InlineKeyboardMarkup(row_width=2)
    mk.add(types.InlineKeyboardButton("🛍️ SHOP", callback_data="shop"),
           types.InlineKeyboardButton("📊 STOCK", callback_data="stock"),
           types.InlineKeyboardButton("👥 REFER", callback_data="refer"),
           types.InlineKeyboardButton("📜 HISTORY", callback_data="history"),
           types.InlineKeyboardButton("💰 REDEEM", callback_data="redeem"),
           types.InlineKeyboardButton("🎡 SPIN", callback_data="spin_info"),
           types.InlineKeyboardButton("👨‍💻 ADMIN", url="https://t.me/INPUT03"))
    return mk

# --- COMMANDS ---
@bot.message_handler(commands=['start'])
def start_cmd(m):
    uid = str(m.chat.id)
    db = load_db()
    if uid not in db['users']:
        db['users'][uid] = {"coins": 0, "history": [], "last_spin": "", "active_discount": None, "refs": 0}
        save_db(db)
    bot.send_message(uid, "🔱 **INPUT ARMY PRO SHOP**", reply_markup=main_menu(), parse_mode="Markdown")

# --- ALL BUTTONS CALLBACK ---
@bot.callback_query_handler(func=lambda c: True)
def handle_all_callbacks(c):
    uid = str(c.message.chat.id)
    mid = c.message.id
    db = load_db()
    
    # Pre-answer to stop loading icon
    bot.answer_callback_query(c.id)

    if c.data == "home":
        bot.edit_message_text("🔱 **MAIN MENU**", uid, mid, reply_markup=main_menu(), parse_mode="Markdown")

    elif c.data == "stock":
        s = db['coupons']
        u = db['users'].get(uid, {"coins": 0})
        txt = (f"🪙 **Coins: {u['coins']}**\n\n"
               f"🛒 **Stock:**\n"
               f"┕ Basic 1: `{len(s['Basic 1'])}` \n"
               f"┕ Basic 2: `{len(s['Basic 2'])}` \n"
               f"┕ Basic 5: `{len(s['Basic 5'])}` ")
        bot.edit_message_text(txt, uid, mid, reply_markup=main_menu(), parse_mode="Markdown")

    elif c.data == "history":
        h = db['users'][uid].get('history', [])
        txt = "📜 **ORDER HISTORY:**\n\n"
        if not h:
            txt += "Koi orders nahi mile."
        else:
            for i in h[-10:]:
                txt += f"🆔 `{i['oid']}` | {i['status']} | ₹{i['amt']}\n"
        bot.edit_message_text(txt, uid, mid, reply_markup=main_menu(), parse_mode="Markdown")

    elif c.data == "spin_info":
        txt = "🎡 **DAILY SPIN**\nRewards: 5-20 Coins & Discounts!"
        mk = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🌀 SPIN NOW", callback_data="do_spin"))
        mk.add(types.InlineKeyboardButton("🔙 BACK", callback_data="home"))
        bot.edit_message_text(txt, uid, mid, reply_markup=mk, parse_mode="Markdown")

    elif c.data == "do_spin":
        today = datetime.now().strftime("%Y-%m-%d")
        if db['users'][uid].get('last_spin') == today:
            bot.send_message(uid, "❌ Aaj ka spin ho gaya!")
            return
        
        rewards = [("5 Coins", 5), ("10 Coins", 10), ("3% OFF", "d3"), ("Try Again", 0)]
        res_name, res_val = random.choice(rewards)
        
        db['users'][uid]['last_spin'] = today
        if isinstance(res_val, int):
            db['users'][uid]['coins'] += res_val
        else:
            exp = (datetime.now() + timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S")
            db['users'][uid]['active_discount'] = {"val": 3, "exp": exp}
        
        save_db(db)
        bot.send_message(uid, f"🎡 **SPIN RESULT:** {res_name}")

    elif c.data == "shop":
        mk = types.InlineKeyboardMarkup(row_width=1)
        for n, p in [('Basic 1', 90), ('Basic 2', 170), ('Basic 5', 400)]:
            mk.add(types.InlineKeyboardButton(f"🛒 {n} - ₹{p}", callback_data=f"buy|{n}|{p}"))
        mk.add(types.InlineKeyboardButton("🔙 BACK", callback_data="home"))
        bot.edit_message_text("🛍️ **SHOP MENU**", uid, mid, reply_markup=mk, parse_mode="Markdown")

    elif c.data.startswith("buy|"):
        _, cat, price = c.data.split("|")
        if len(db['coupons'][cat]) == 0:
            bot.send_message(uid, "❌ Stock Khatam!"); return
        
        oid = f"IA-{uuid.uuid4().hex[:5].upper()}"
        try:
            link = rzp.payment_link.create({"amount": int(price)*100, "currency": "INR", "description": oid})
            db['users'][uid]['history'].append({"oid": oid, "amt": price, "status": "⏳ PENDING"})
            db['orders'][link['id']] = {"uid": uid, "oid": oid, "cat": cat}
            save_db(db)
            mk = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("💳 PAY", url=link['short_url']))
            mk.add(types.InlineKeyboardButton("✅ VERIFY", callback_data=f"chk|{link['id']}"))
            bot.send_message(uid, f"🆔 ID: `{oid}`\n💰 ₹{price}", reply_markup=mk)
        except: bot.send_message(uid, "RZP Error")

    elif c.data.startswith("chk|"):
        pid = c.data.split("|")[1]
        if rzp.payment_link.fetch(pid)['status'] == 'paid':
            bot.send_message(uid, "✅ Payment Success! (Code processing...)")
        else:
            bot.send_message(uid, "❌ Payment nahi mili.")

# --- START BOT ---
if __name__ == "__main__":
    print("Bot is starting...")
    bot.remove_webhook()
    # Crash se bachne ke liye simple polling
    bot.polling(none_stop=True, interval=0, timeout=20)
