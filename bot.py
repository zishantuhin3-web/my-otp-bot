import os, re, time, requests, logging, asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, MessageHandler, filters, ContextTypes

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

BOT_TOKEN = os.environ.get("8995731898:AAG9zMu8bqIJjzuZShlXYjFmirrxeHnq3qE")
API_KEY = os.environ.get("M5Y2DC9JUIR")
OWNER_NAME = os.environ.get("OWNER_NAME", "Admin")
BASE_URL = "https://api.2oo9.cloud/MXS47FLFX0U/tness/@public/api"
POLL_INTERVAL = 5
OTP_TIMEOUT = 1500 

_sessions = {}
def get_sess(uid): return _sessions.get(uid)
def set_sess(uid, d): _sessions[uid] = d
def del_sess(uid): _sessions.pop(uid, None)

MAIN_MENU = ReplyKeyboardMarkup(
    [[KeyboardButton("🚀 Start"), KeyboardButton("📱 Get Number")]], 
    resize_keyboard=True
)

HEADERS = {"mauthapi": API_KEY, "Content-Type": "application/json", "Accept": "application/json"}

def api_get_number(rid):
    try:
        return requests.post(f"{BASE_URL}/getnum", headers=HEADERS, json={"rid": rid}, timeout=15).json()
    except Exception as e:
        return {"meta": {"code": 500}, "message": str(e)}

def api_get_otp():
    try:
        return requests.get(f"{BASE_URL}/success-otp", headers=HEADERS, timeout=15).json()
    except Exception as e:
        return {"meta": {"code": 500}, "message": str(e)}

def extract_otp(msg):
    match = re.search(r'\b(\d{4,8})\b', msg)
    return match.group(1) if match else msg

async def poll_otp(app, uid, target_num):
    target_clean = target_num.replace("+", "").replace(" ", "").strip()
    for i in range(OTP_TIMEOUT // POLL_INTERVAL):
        await asyncio.sleep(POLL_INTERVAL)
        s = get_sess(uid)
        if not s or s.get("state") != "waiting_otp":
            return
        res = api_get_otp()
        if res.get("meta", {}).get("code") == 200 and res.get("data", {}).get("otps"):
            for otp_data in res["data"]["otps"]:
                otp_num = str(otp_data.get("number", "")).replace("+", "").replace(" ", "").strip()
                if otp_num == target_clean:
                    original_msg = otp_data.get("message", "")
                    otp_code = extract_otp(original_msg)
                    try: 
                        await app.bot.send_message(uid, f"🎟️ <b>Your OTP is</b> <code>{otp_code}</code>\n\n<i>✨ Served by Premium Panel Bot</i>", parse_mode="HTML")
                    except: pass
                    del_sess(uid)
                    return
    else:
        try: await app.bot.send_message(uid, "র <b>OTP Timeout!</b>\n\n⏳ <i>Maximum 25 minutes waited.</i>", parse_mode="HTML")
        except: pass
        del_sess(uid)

async def fetch_number(ctx, uid, edit_msg=None, reply_msg=None):
    s = get_sess(uid)
    if not s: return
    res = api_get_number(s["rid"])
    if res.get("meta", {}).get("code") == 200 and res.get("data"):
        data = res["data"]
        full_num = data.get("full_number", "Unknown")
        country = data.get("country", "Unknown")
        operator = data.get("operator", "Unknown")
        no_plus_num = str(data.get("no_plus_number", full_num.replace("+", ""))).strip()
        s["full_number"] = full_num
        s["no_plus_number"] = no_plus_num
        s["state"] = "waiting_otp"
        set_sess(uid, s)
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔄 Change Number", callback_data="change_number")],
            [InlineKeyboardButton("❌ Cancel", callback_data="cancel")]
        ])
        txt = (
            "🎉 <b>Number Allocated Successfully!</b>\n\n"
            f"📱 <b>Number:</b> <code>{full_num}</code>\n"
            f"🌍 <b>Country:</b> {country}\n"
            f"📡 <b>Operator:</b> {operator}\n"
            f"📌 <b>Service:</b> {s['service_name']}\n"
            f"📊 <b>Range:</b> <code>{s['range_input']}</code>\n\n"
            "⏳ <i>Waiting for OTP (Max 25 mins)...</i>"
        )
        if edit_msg: await edit_msg.edit_text(txt, reply_markup=kb, parse_mode="HTML")
        else: await reply_msg.reply_text(txt, reply_markup=kb, parse_mode="HTML")
        asyncio.create_task(poll_otp(ctx.application, uid, no_plus_num))
    else:
        err = res.get("message", "Number not found.")
        err_txt = f"⚠️ <b>Error!</b>\n\n📛 <code>{err}</code>"
        if edit_msg: await edit_msg.edit_text(err_txt, parse_mode="HTML")
        else: await reply_msg.reply_text(err_txt, parse_mode="HTML")
        s["state"] = "waiting_range"
        set_sess(uid, s)

def get_service_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📘  Facebook", callback_data="svc_Facebook")],
        [InlineKeyboardButton("📸  Instagram", callback_data="svc_Instagram")]
    ])

async def on_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text.strip()
    if text == "🚀 Start":
        del_sess(uid)
        welcome_msg = (
            "👋 <b>WELCOME TO PREMIUM OTP SERVICE</b> 🎈\n\n"
            "🤖 <i>PREMIUM NUMBER BOT এর সেবা!</i>\n\n"
            f"🕷️ POWERED BY {OWNER_NAME}=-♡"
        )
        await update.message.reply_text(welcome_msg, parse_mode="HTML")
    elif text == "📱 Get Number":
        del_sess(uid)
        await update.message.reply_text("📌 <b>Select Your Service</b>\n\n<i>Choose the platform:</i>", reply_markup=get_service_keyboard(), parse_mode="HTML")
    else:
        s = get_sess(uid)
        if s and s.get("state") == "waiting_range":
            rid = text.upper().replace("X", "")
            if not rid.isdigit():
                await update.message.reply_text("⚠️ <b>Invalid Range!</b>\n\n📝 <i>Format:</i> <code>26134XXX</code>", parse_mode="HTML")
                return
            s["rid"], s["range_input"], s["state"] = rid, text, "fetching"
            set_sess(uid, s)
            msg = await update.message.reply_text("⏳ <i>Connecting...</i>", parse_mode="HTML")
            await fetch_number(ctx, uid, reply_msg=msg)
        else:
            await update.message.reply_text("🚫 <b>Invalid Action!</b>\n\n👇 <i>Use menu buttons.</i>", parse_mode="HTML")

async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    del_sess(uid)
    welcome_msg = (
        "👋 <b>WELCOME TO PREMIUM OTP SERVICE</b> 🎈\n\n"
        "🤖 <i>PREMIUM NUMBER BOT এর সেবা!</i>\n\n"
        f"🕷️ POWERED BY {OWNER_NAME}=-♡"
    )
    await update.message.reply_text(welcome_msg, reply_markup=MAIN_MENU, parse_mode="HTML")

async def on_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid, data = q.from_user.id, q.data
    if data.startswith("svc_"):
        svc = data[4:]
        set_sess(uid, {"state": "waiting_range", "service_name": svc})
        await q.edit_message_text(f"✅ <b>Selected:</b> {svc}\n\n📊 <b>Send Range:</b> <code>26134XXX</code>", parse_mode="HTML")
    elif data == "change_number":
        s = get_sess(uid)
        if not s or "rid" not in s: return
        s["state"] = "fetching"
        set_sess(uid, s)
        await q.edit_message_text("🔄 <i>Fetching new number...</i>", parse_mode="HTML")
        await fetch_number(ctx, uid, edit_msg=q.message)
    elif data == "cancel":
        del_sess(uid)
        await q.edit_message_text("❌ <b>Cancelled.</b>", parse_mode="HTML")

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CallbackQueryHandler(on_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_message))
    print("✅ Bot is running...")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
