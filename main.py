import os, json, random, urllib.request, urllib.parse, threading
from http.server import HTTPServer, BaseHTTPRequestHandler

TOKEN = os.environ["BOT_TOKEN"]
API = f"https://api.telegram.org/bot{TOKEN}/"
DB_FILE = "data.json"

try:
    db = json.load(open(DB_FILE))
except:
    db = {"admin": None, "stickers": {"laugh": [], "sad": [], "anger": [], "love": []}}
seen = {}
waiting = {}
pending = {}

def save():
    json.dump(db, open(DB_FILE, "w"))

def call(method, **kw):
    data = urllib.parse.urlencode(kw).encode()
    try:
        return json.load(urllib.request.urlopen(API + method, data, timeout=35))
    except Exception as e:
        print(e); return {}

def send(chat, text, buttons=None):
    kw = {"chat_id": chat, "text": text}
    if buttons:
        kw["reply_markup"] = json.dumps({"inline_keyboard": buttons})
    call("sendMessage", **kw)

def btn(text, data):
    return {"text": text, "callback_data": data}

MAIN = [[btn("ملصقات واتساب 🎭", "stickers"), btn("تعديل صور 🖼️", "soon")],
        [btn("تصميم اسم ✍️", "soon"), btn("صورة بروفايل 👤", "soon")]]
CATS = [[btn("ضحك 😂", "cat:laugh"), btn("حزن 😢", "cat:sad")],
        [btn("غضب 😡", "cat:anger"), btn("حب ❤️", "cat:love")],
        [btn("رجوع ↩️", "main")]]
NAMES = {"laugh": "ضحك 😂", "sad": "حزن 😢", "anger": "غضب 😡", "love": "حب ❤️"}

def give_sticker(chat, user, cat):
    pool = db["stickers"].get(cat, [])
    if not pool:
        send(chat, "لسه م
