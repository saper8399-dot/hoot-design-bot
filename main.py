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
       if text == "/start" or user not in waiting:
        a, b = random.randint(1, 20), random.randint(21, 50)
        waiting[user] = a - b
        send(chat, f"أهلًا بيك في HOOT DESIGN 🦉\nللتأكد إنك مش روبوت، جاوب:\n{a} - {b} = كام؟")
        return
    if user in waiting:
        try: ans = int(text.strip())
        except: ans = None
        if ans == waiting[user]:
            del waiting[user]
            send(chat, f"إزيك يا {name} 👋 عامل إيه؟\nاختار عايز تعمل إيه:", MAIN)
        else:
            send(chat, "غلط 😅 ركز، النتيجة ممكن تبقى بالسالب. جرب تاني:")
        return

def handle_cb(cb):
    chat = cb["message"]["chat"]["id"]; user = cb["from"]["id"]; data = cb["data"]
    call("answerCallbackQuery", callback_query_id=cb["id"])
    if data == "main":
        send(chat, "اختار عايز تعمل إيه:", MAIN)
    elif data == "stickers":
        send(chat, "عايز ملصقات إيه؟", CATS)
    elif data.startswith("cat:"):
        give_sticker(chat, user, data[4:])
    elif data == "like":
        send(chat, "حلو إنها عجبتك ❤️ عايز واحدة تانية؟", CATS)
    elif data == "soon":
        send(chat, "دي لسه بنجهزها 🔧 جرب ملصقات واتساب دلوقتي", MAIN)
    elif data.startswith("save:") and user in pending:
        cat = data[5:]
        if pending[user] not in db["stickers"][cat]:
            db["stickers"][cat].append(pending[user]); save()
        del pending[user]
        send(chat, f"اتحفظ في {NAMES[cat]} ✅ ابعت اللي بعده")
  import threading, time
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers()
        self.wfile.write(b"HOOT DESIGN bot is running")
    def log_message(self, *a): pass
threading.Thread(target=lambda: HTTPServer(
    ("0.0.0.0", int(os.environ.get("PORT", 8080))), H).serve_forever(),
    daemon=True).start()

offset = 0
while True:
    try:
        r = call("getUpdates", offset=offset, timeout=30)
        for u in r.get("result", []):
            offset = u["update_id"] + 1
            if "message" in u: handle(u["message"])
            elif "callback_query" in u: handle_cb(u["callback_query"])
    except Exception as e:
        print(e); time.sleep(3)
