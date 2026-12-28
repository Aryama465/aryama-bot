import os, threading
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
import jdatetime
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, MessageHandler, CallbackQueryHandler, filters

TOKEN = os.environ["BOT_TOKEN"]

# کد سفارش: (مبدأ، تاریخ ثبت شمسی)
ORDERS = {
    "48213": ("دبی", "1405/08/01"),
    "50917": ("ترکیه", "1405/09/20"),
}
WEEKS = {"دبی": (5, 7), "ترکیه": (3, 5)}
FA = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")

def due_date(code):
    origin, d = ORDERS[code]
    y, m, day = map(int, d.split("/"))
    return jdatetime.date(y, m, day) + timedelta(weeks=WEEKS[origin][1])

async def message(update, context):
    code = update.message.text.strip().translate(FA)
    if code == "/start":
        await update.message.reply_text(
            "سلام، به فروشگاه ما خوش آمدید 🌷\n"
            "برای پیگیری، لطفاً کد سفارش خود را ارسال کنید.")
        return
    if code not in ORDERS:
        await update.message.reply_text(
            "متأسفانه سفارشی با این کد پیدا نشد. 🙏\n"
            "لطفاً کد را بررسی و دوباره ارسال کنید.")
        return
    origin, d = ORDERS[code]
    low, high = WEEKS[origin]
    button = InlineKeyboardButton("مهلت گذشته و هنوز نرسیده", callback_data=code)
    await update.message.reply_text(
        "مشتری گرامی، از اعتماد شما سپاسگزاریم 🌷\n\n"
        f"📦 مسیر ارسال: باربری {origin}\n"
        f"🗓 تاریخ ثبت سفارش: {d}\n"
        f"⏳ زمان تحویل: {low} تا {high} هفته\n"
        f"✅ مهلت تحویل: {due_date(code).strftime('%Y/%m/%d')}\n\n"
        "سفارش شما ثبت شده و پیگیر آن هستیم؛ جای نگرانی نیست.",
        reply_markup=InlineKeyboardMarkup([[button]]))

async def late(update, context):
    q = update.callback_query
    await q.answer()
    if q.data not in ORDERS:
        return
    due = due_date(q.data)
    today = jdatetime.date.today()
    if today <= due:
        text = (f"نگران نباشید 🌷 سفارش شما هنوز در بازه‌ی تحویل است "
                f"و مهلت آن تا {due.strftime('%Y/%m/%d')} است.")
    elif today <= due + timedelta(weeks=2):
        text = ("مشتری گرامی، از صبوری شما سپاسگزاریم 🙏\n"
                "با توجه به شرایط فعلی، این تأخیر در باربری طبیعی است. "
                "سفارش شما حداکثر تا یک و نیم الی دو هفته‌ی آینده می‌رسد. "
                "جای نگرانی نیست، ما کنار شما هستیم.")
    else:
        text = ("بابت تأخیر پیش‌آمده عذرخواهی می‌کنیم 🙏\n"
                "لطفاً کد سفارش را برای پشتیبانی بفرستید تا پیگیری ویژه شود.")
    await q.message.reply_text(text)

class Health(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass

server = HTTPServer(("0.0.0.0", 8000), Health)
threading.Thread(target=server.serve_forever, daemon=True).start()

app = Application.builder().token(TOKEN).build()
app.add_handler(MessageHandler(filters.TEXT, message))
app.add_handler(CallbackQueryHandler(late))
app.run_polling()
