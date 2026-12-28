import os, threading
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
import jdatetime
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, MessageHandler, CallbackQueryHandler, filters

TOKEN = os.environ["BOT_TOKEN"]

# آیدی تلگرام پشتیبان را اینجا بنویس
SUPPORT = "@aryamastyle"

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
            "درود و احترام 🌷\n"
            "به سامانه‌ی پیگیری سفارش فروشگاه آریاما خوش آمدید.\n\n"
            "لطفاً کد سفارش خود را ارسال فرمایید.")
        return
    if code not in ORDERS:
        await update.message.reply_text(
            "سفارشی با این کد در سامانه یافت نشد.\n"
            "لطفاً کد را بررسی و مجدداً ارسال فرمایید.\n\n"
            f"پشتیبانی: {SUPPORT}")
        return
    origin, d = ORDERS[code]
    low, high = WEEKS[origin]
    button = InlineKeyboardButton("مهلت تحویل گذشته و سفارش نرسیده", callback_data=code)
    await update.message.reply_text(
        "مشتری گرامی، از اعتماد و انتخاب شما سپاسگزاریم 🌷\n\n"
        f"🔖 کد سفارش: {code}\n"
        f"📦 مسیر ارسال: باربری {origin}\n"
        f"🗓 تاریخ ثبت: {d}\n"
        f"⏳ بازه‌ی تحویل: {low} تا {high} هفته\n"
        f"✅ آخرین مهلت تحویل: {due_date(code).strftime('%Y/%m/%d')}\n\n"
        "سفارش شما در روند ارسال قرار دارد و با دقت پیگیری می‌شود.",
        reply_markup=InlineKeyboardMarkup([[button]]))

async def late(update, context):
    q = update.callback_query
    await q.answer()
    if q.data not in ORDERS:
        return
    due = due_date(q.data)
    today = jdatetime.date.today()
    if today <= due:
        text = ("مشتری گرامی، سفارش شما همچنان در بازه‌ی تحویل قرار دارد.\n"
                f"آخرین مهلت تحویل: {due.strftime('%Y/%m/%d')}")
    elif today <= due + timedelta(weeks=2):
        text = ("مشتری گرامی، از شکیبایی شما سپاسگزاریم 🙏\n"
                "با توجه به شرایط فعلی باربری، این تأخیر طبیعی است و سفارش شما "
                "حداکثر تا یک و نیم الی دو هفته‌ی آینده به دستتان می‌رسد.\n\n"
                f"پشتیبانی: {SUPPORT}")
    else:
        text = ("مشتری گرامی، بابت تأخیر پیش‌آمده صمیمانه پوزش می‌خواهیم.\n"
                "لطفاً کد سفارش خود را برای پشتیبانی ارسال فرمایید تا "
                f"به صورت ویژه پیگیری شود:\n{SUPPORT}")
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
