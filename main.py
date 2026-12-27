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
                send(chat, "لسه مفيش ملصقات هنا، جرب قسم تاني 🙏", CATS); return
    mine = seen.setdefault(user, set())
    fresh = [s for s in pool if s not in mine] or pool
    if len(fresh) == len(pool): mine.clear()
    s = random.choice(fresh); mine.add(s)
    call("sendSticker", chat_id=chat, sticker=s,
         reply_markup=json.dumps({"inline_keyboard": [[
             btn("عجبتني ❤️", "like"), btn("لا، وريني غيرها 🔄", "cat:" + cat)],
             [btn("رجوع ↩️", "stickers")]]}))

def handle(msg):
    chat = msg["chat"]["id"]; user = msg["from"]["id"]
    name = msg["from"].get("first_name", "صديقي")
    text = msg.get("text", "")
    if text == "/iamadmin" and not db["admin"]:
        db["admin"] = user; save(); send(chat, "بقيت الأدمن 👑 ابعتلي أي ملصق وأنا أصنفه، أو ابعت لينك باك كده:\n/import laugh اسم_الباك"); return
    if text.startswith("/import") and user == db["admin"]:
        parts = text.split()
        if len(parts) == 3 and parts[1] in NAMES:
            pack = parts[2].rstrip("/").split("/")[-1]
            r = call("getStickerSet", name=pack)
            if r.get("ok"):
                ids = [s["file_id"] for s in r["result"]["stickers"]]
                db["stickers"][parts[1]] = list(set(db["stickers"][parts[1]] + ids)); save()
                send(chat, f"تمام ✅ ضفت {len(ids)} ملصق في {NAMES[parts[1]]}")
            else:
                send(chat, "معرفتش أجيب الباك ده، اتأكد من الاسم")
        else:
            send(chat, "اكتبها كده:\n/import laugh اسم_الباك")
        return
    if "sticker" in msg and user == db["admin"]:
        pending[user] = msg["sticker"]["file_id"]
        send(chat, "الملصق ده تبع إيه؟", [[btn(NAMES[c], "save:" + c) for c in ["laugh", "sad"]],
                                          [btn(NAMES[c], "save:" + c) for c in ["anger", "love"]]])
        return
