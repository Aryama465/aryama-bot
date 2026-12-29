import asyncio, csv, io, os, re, threading, time, urllib.request
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
import jdatetime
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, MessageHandler, CallbackQueryHandler, filters

TOKEN = os.environ["BOT_TOKEN"]

# آیدی تلگرام پشتیبان را اینجا بنویس
SUPPORT = "@aryamastyle"

WEEKS = {"دبی": (5, 7), "ترکیه": (3, 5)}
FA = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "0123456789" * 2)
SHEET_ID = re.search(r"/d/([\w-]+)", os.environ["SHEET_URL"]).group(1)
CSV_URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv"
CACHE = {"time": 0.0, "orders": {}}

def clean(code):
    return re.sub(r"[^A-Z0-9]", "", code.translate(FA).upper())

def parse_date(text):
    a, b, c = (int(x) for x in re.findall(r"\d+", text.translate(FA))[:3])
    y, m, d = (a, b, c) if a > 1000 else (c, a, b)
    return jdatetime.date(y, m, d)

def parse(text):
    orders = {}
    for row in csv.DictReader(io.StringIO(text)):
        origin = (row.get("origin") or "").strip().replace("ي", "ی")
        if origin not in WEEKS:
            continue
        try:
            date = parse_date(row.get("date") or "")
        except ValueError:
            continue
        shown = (row.get("code") or "").strip().upper()
        orders[clean(shown)] = (origin, date, shown)
    return orders

def download():
    with urllib.request.urlopen(CSV_URL, timeout=20) as r:
        return r.read().decode("utf-8-sig")

async def get_orders():
    if time.time() - CACHE["time"] > 60:
        try:
            CACHE["orders"] = parse(await asyncio.to_thread(download))
            CACHE["time"] = time.time()
        except Exception as e:
            print("sheet error:", e, flush=True)
    return CACHE["orders"]

def due_date(order):
    return order[1] + timedelta(weeks=WEEKS[order[0]][1])

async def message(update, context):
    code = update.message.text.strip().translate(FA)
    if code == "/start":
        await update.message.reply_text(
            "درود و احترام 🌷\n"
            "به سامانه‌ی پیگیری سفارش فروشگاه آریاما خوش آمدید.\n\n"
            "لطفاً کد سفارش خود را ارسال فرمایید.")
        return
    orders = await get_orders()
    key = clean(code)
    if key not in orders:
        await update.message.reply_text(
            "سفارشی با این کد در سامانه یافت نشد.\n"
            "لطفاً کد را بررسی و مجدداً ارسال فرمایید.\n\n"
            f"پشتیبانی: {SUPPORT}")
        return
    origin, date, code = orders[key]
    d = date.strftime("%Y/%m/%d")
    low, high = WEEKS[origin]
    button = InlineKeyboardButton("مهلت تحویل گذشته و سفارش نرسیده", callback_data=key)
    await update.message.reply_text(
        "مشتری گرامی، از اعتماد و انتخاب شما سپاسگزاریم 🌷\n\n"
        f"🔖 کد سفارش: {code}\n"
        f"📦 مسیر ارسال: باربری {origin}\n"
        f"🗓 تاریخ ثبت: {d}\n"
        f"⏳ بازه‌ی تحویل: {low} تا {high} هفته\n"
        f"✅ آخرین مهلت تحویل: {due_date(orders[key]).strftime('%Y/%m/%d')}\n\n"
        "سفارش شما در روند ارسال قرار دارد و با دقت پیگیری می‌شود.",
        reply_markup=InlineKeyboardMarkup([[button]]))

async def late(update, context):
    q = update.callback_query
    await q.answer()
    orders = await get_orders()
    if q.data not in orders:
        return
    due = due_date(orders[q.data])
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
