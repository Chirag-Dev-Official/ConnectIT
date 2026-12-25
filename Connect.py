"""PingIT
Run:  pip install -r requirements.txt
      streamlit run PING.py
To make PingAI a real AI (Google Gemini): pip install google-genai, then put GEMINI_API_KEY=your-key in a file named .env next to PING.py.
"""
import base64, hashlib, html, importlib.util, json, os, re, secrets, sqlite3, threading, time
from datetime import datetime
from urllib.parse import quote
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import streamlit as st
import streamlit.components.v1 as components


def load_env():
    """Reads KEY=VALUE lines from a .env file next to the script (or the current folder) into the environment."""
    for folder in (os.path.dirname(os.path.abspath(__file__)), os.getcwd()):
        path = os.path.join(folder, ".env")
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    key = key.replace("export ", "").strip()
                    if not os.environ.get(key):
                        os.environ[key] = value.strip().strip('"').strip("'")


load_env()

DB = "pingit.json"
for old in ("connectit.json", "chatit.json"):  # keep data saved under the earlier app names
    if os.path.exists(old) and not os.path.exists(DB):
        os.replace(old, DB)
# all accounts, chats, calls and posts are saved here
MAX_MB = 10
MIN_PW = 7  # passwords only need to be above 6 characters; any characters are allowed
PAGES = ["ChatIT", "CallIT", "WatchIT", "Besties"]
CEO_USERNAME = "Akshaj_Ceo_Official"
TIMEZONES = [
    "Etc/GMT+12",
    "Pacific/Pago_Pago",
    "Pacific/Honolulu",
    "America/Anchorage",
    "America/Los_Angeles",
    "America/Denver",
    "America/Chicago",
    "America/New_York",
    "America/Halifax",
    "America/Sao_Paulo",
    "Atlantic/South_Georgia",
    "Atlantic/Azores",
    "UTC",
    "Europe/Berlin",
    "Africa/Johannesburg",
    "Europe/Moscow",
    "Asia/Dubai",
    "Asia/Karachi",
    "Asia/Kolkata",
    "Asia/Dhaka",
    "Asia/Bangkok",
    "Asia/Singapore",
    "Asia/Tokyo",
    "Australia/Sydney",
    "Pacific/Guadalcanal",
]
rng = secrets.SystemRandom()

st.set_page_config(page_title="PingIT", page_icon="💬", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');
:root{--acc:#2DD4BF;--ink:#04201C;--line:#232B36;--card:#171D26;--mute:#8B98A8}
html{font-size:16px}
html,body,.stApp,button,input,textarea{font-family:'Manrope',sans-serif}
.block-container{max-width:1320px;padding:4rem 2.5rem 9rem !important;overflow:visible !important}
[data-testid="stAppViewContainer"],[data-testid="stMain"],[data-testid="stMainBlockContainer"]{overflow:visible !important}
[data-testid="stSidebar"]{background:#10151C;border-right:1px solid var(--line)}
[data-testid="stSidebar"] :is(p,span,label,small){color:#D7DEE7}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:.3rem}
[data-testid="stSidebar"] .stButton button{justify-content:flex-start;text-align:left;border:0;background:transparent;min-height:40px;border-radius:10px}
[data-testid="stSidebar"] .stButton button:hover{background:#1A222D}
[data-testid="stSidebar"] hr{margin:.6rem 0;border-color:var(--line)}
.stButton button,.stDownloadButton button,.stLinkButton a{border-radius:10px;min-height:42px;font-weight:600}
button[kind="primary"]{background:var(--acc);color:var(--ink);border:0}
button[kind="tertiary"]{border:1px solid var(--line)!important;border-radius:10px!important;background:#10151C!important}
button[kind="tertiary"]:hover{border-color:var(--acc)!important;background:#171D26!important}
[data-testid="stSidebar"] .stButton button[kind="tertiary"]{border:0!important;background:transparent!important}
[data-testid="stSidebar"] .stButton button[kind="tertiary"]:hover{background:#1A222D!important}
[data-testid="stSidebar"] button[kind="primary"]{background:#2DD4BF1F;box-shadow:inset 3px 0 0 var(--acc)}
[data-testid="stSidebar"] button[kind="primary"] *{color:var(--acc)!important}
.hero{padding:6px 0 10px}
.hero h1{font-size:2.4rem;font-weight:800;margin:0;padding:0}
.hero p{opacity:.7;margin:0}
.brand{font-size:1.4rem;font-weight:800;padding:.2rem .4rem .6rem;color:#fff}
.brand span{color:var(--acc)}
.topbar{display:flex;align-items:center;justify-content:space-between;gap:12px;background:#10151C;border:1px solid var(--line);border-radius:14px;padding:12px 18px;margin-top:12px;margin-bottom:14px}
.ptitle{font-size:1.25rem;font-weight:800;color:#fff;margin:0;line-height:1.3}
.subhint{font-size:.82rem;color:var(--mute)}
.rail-head{font-size:.78rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--mute);margin-bottom:8px}
.chat-head{display:flex;align-items:center;justify-content:space-between;gap:12px;background:#10151C;border:1px solid var(--line);border-radius:14px;padding:10px 14px;margin-bottom:10px}
.av{display:inline-flex;width:38px;height:38px;border-radius:50%;align-items:center;justify-content:center;color:#fff!important;font-weight:700;margin-right:10px;font-size:.95rem}
.who{display:inline-flex;flex-direction:column;vertical-align:middle;line-height:1.25}
.who small{color:var(--mute)}
.bubble{padding:9px 14px;border-radius:14px 14px 14px 4px;background:var(--card);border:1px solid var(--line);color:#E6EDF3;width:fit-content;max-width:78%;white-space:pre-wrap;overflow-wrap:anywhere;margin:3px 0;font-size:.95rem}
.me{margin-left:auto;background:#0F5F59;border-color:#13746C;color:#F2FFFD;border-radius:14px 14px 4px 14px}
.time{display:block;font-size:10.5px;opacity:.6;text-align:right;margin-top:2px}
.quote{border-left:3px solid var(--acc);background:#0000002e;border-radius:8px;padding:5px 9px;margin-bottom:5px;font-size:.85rem}
.gone{font-style:italic;opacity:.65}
.react{font-size:1rem;margin-top:2px}
.badge{display:inline-flex;align-items:center;justify-content:center;min-width:24px;height:24px;padding:0 6px;background:var(--acc);color:var(--ink)!important;border-radius:999px;font-weight:800;font-size:.75rem;line-height:1;flex-shrink:0}
.peek{font-size:.8rem;color:var(--mute);margin:2px 0 0 48px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.wa-card-meta{display:flex;align-items:center;gap:10px;min-width:0}
.wa-time{font-size:.76rem;color:var(--mute);white-space:nowrap}
</style>""", unsafe_allow_html=True)


# ---------- data: kept in pingit.json, queried through an in-memory database ----------
SCHEMA = {
    "users": "id INTEGER PRIMARY KEY, name TEXT UNIQUE COLLATE NOCASE, salt BLOB, pw BLOB, token TEXT UNIQUE, tz TEXT DEFAULT 'UTC'",
    "besties": "a INT, b INT, status TEXT, UNIQUE(a,b)",
    "messages": "id INTEGER PRIMARY KEY, s INT, r INT, body TEXT, file BLOB, fname TEXT, mime TEXT, ts REAL, reply INT, edited INT DEFAULT 0, gone INT DEFAULT 0, hide TEXT DEFAULT ',', stars TEXT DEFAULT ',', react TEXT DEFAULT ''",
    "calls": "id INTEGER PRIMARY KEY, s INT, r INT, kind TEXT, room TEXT, ts REAL",
    "posts": "id INTEGER PRIMARY KEY, uid INT, body TEXT, file BLOB, mime TEXT, story INT, ts REAL",
    "chatset": "uid INT, peer INT, pin INT DEFAULT 0, hidden INT DEFAULT 0, cleared REAL DEFAULT 0, seen REAL, UNIQUE(uid,peer)",
    "likes": "post INT, uid INT, UNIQUE(post,uid)",
    "comments": "id INTEGER PRIMARY KEY, post INT, uid INT, body TEXT, ts REAL",
    "meta": "key TEXT PRIMARY KEY, value TEXT",
}


SCHEMA_KEY = json.dumps(SCHEMA)  # changing the tables changes this key, so the database is rebuilt


@st.cache_resource
def store(schema_key):
    con = sqlite3.connect(":memory:", check_same_thread=False)
    con.row_factory = sqlite3.Row
    for table, cols in SCHEMA.items():
        con.execute(f"CREATE TABLE {table}({cols})")
    if os.path.exists(DB):
        with open(DB, encoding="utf-8") as f:
            saved = json.load(f)
        for table in SCHEMA:
            for row in saved.get(table, []):
                values = [base64.b64decode(v["b64"]) if isinstance(v, dict) else v for v in row.values()]
                cols = list(row.keys())
                if table == "users" and "tz" not in cols:
                    cols.append("tz")
                    values.append("UTC")
                con.execute(f"INSERT INTO {table}({','.join(cols)}) VALUES({','.join('?' * len(cols))})", values)
    con.commit()
    return con, threading.RLock()


def save(con):
    def pack(v):
        return {"b64": base64.b64encode(v).decode()} if isinstance(v, bytes) else v
    data = {t: [{k: pack(r[k]) for k in r.keys()} for r in con.execute(f"SELECT * FROM {t}")] for t in SCHEMA}
    with open(DB + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(DB + ".tmp", DB)


def q(sql, *args):
    con, lock = store(SCHEMA_KEY)
    with lock:
        cur = con.execute(sql, args)
        if cur.description:
            return cur.fetchall()
        con.commit()
        save(con)
        return cur.lastrowid


def get_tz(tz_name=None):
    name = tz_name or (me["tz"] if "me" in globals() and me else "UTC")
    try:
        return ZoneInfo(name or "UTC")
    except ZoneInfoNotFoundError:
        return ZoneInfo("UTC")


def clock(ts, tz_name=None):
    return datetime.fromtimestamp(ts, tz=get_tz(tz_name)).strftime("%d %b, %H:%M")


def short_stamp(ts, tz_name=None):
    return datetime.fromtimestamp(ts, tz=get_tz(tz_name)).strftime("%H:%M")


def history():
    """This user's own history as readable JSON."""
    uid = me["id"]
    data = {
        "messages": q("""SELECT x.name AS sender, y.name AS receiver, body, fname, ts FROM messages m
            JOIN users x ON x.id=m.s JOIN users y ON y.id=m.r WHERE m.s=? OR m.r=? ORDER BY m.id""", uid, uid),
        "calls": q("""SELECT x.name AS caller, y.name AS callee, kind, ts FROM calls c
            JOIN users x ON x.id=c.s JOIN users y ON y.id=c.r WHERE c.s=? OR c.r=? ORDER BY c.id""", uid, uid),
        "posts": q("SELECT body, story, ts FROM posts WHERE uid=?", uid),
        "comments": q("SELECT post, body, ts FROM comments WHERE uid=?", uid),
    }
    return json.dumps({k: [{**dict(r), "ts": clock(r["ts"], me["tz"])} for r in v] for k, v in data.items()},
                      ensure_ascii=False, indent=2)


def make_token():
    """3 digits + 2 letters + 1 currency + 2 special characters, shuffled."""
    pools = [("0123456789", 3), ("ABCDEFGHJKLMNPQRSTUVWXYZ", 2), ("₹$€£¥₩", 1), ("!@#%&*?+=~", 2)]
    while True:
        chars = [rng.choice(p) for p, n in pools for _ in range(n)]
        rng.shuffle(chars)
        token = "".join(chars)
        if not q("SELECT 1 FROM users WHERE token=?", token):
            return token


def hashed(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)


def is_ceo(user):
    return bool(user) and user["name"].lower() == CEO_USERNAME.lower()


def is_reserved_name(name):
    cleaned = name.replace(" ", "").replace("_", "").lower()
    return cleaned in ("connectai", "pingai") or name.strip().lower() == CEO_USERNAME.lower()


def seed_ceo_account():
    """Pre-seeds the CEO account after reboots if CEO_PASSWORD is set in env or st.secrets."""
    try:
        ceo_pw = os.environ.get("CEO_PASSWORD") or st.secrets.get("CEO_PASSWORD", "")
    except Exception:
        ceo_pw = ""
    if not isinstance(ceo_pw, str) or len(ceo_pw) < MIN_PW:
        return
    if q("SELECT id FROM users WHERE LOWER(name)=LOWER(?)", CEO_USERNAME):
        return
    salt = secrets.token_bytes(16)
    try:
        q("INSERT INTO users(name,salt,pw,token,tz) VALUES(?,?,?,?,?)",
          CEO_USERNAME, salt, hashed(ceo_pw, salt), make_token(), "Asia/Kolkata")
    except sqlite3.IntegrityError:
        pass


def get_broadcast():
    row = q("SELECT value FROM meta WHERE key='broadcast'")
    if not row:
        return None
    try:
        data = json.loads(row[0]["value"])
    except Exception:
        return None
    if data.get("active") and time.time() < data.get("expires_at", 0):
        return data
    return None


def set_broadcast(msg, hours, user):
    if not is_ceo(user):
        return
    payload = {
        "active": True,
        "msg": msg.strip(),
        "expires_at": time.time() + (hours * 3600),
        "version": int(time.time()),
    }
    q("INSERT OR REPLACE INTO meta(key,value) VALUES('broadcast',?)", json.dumps(payload))


def clear_broadcast(user):
    if not is_ceo(user):
        return
    q("DELETE FROM meta WHERE key='broadcast'")


def link(a, b):
    rows = q("SELECT * FROM besties WHERE (a=? AND b=?) OR (a=? AND b=?)", a, b, b, a)
    return rows[0] if rows else None


def friends(uid):
    return q("""SELECT u.id,u.name FROM users u JOIN besties f
        ON (f.a=u.id AND f.b=?) OR (f.b=u.id AND f.a=?) WHERE f.status='accepted' ORDER BY u.name""", uid, uid)


def say(sender, to, body):
    q("INSERT INTO messages(s,r,body,ts) VALUES(?,?,?,?)", sender, to, body, time.time())


@st.cache_resource
def ai_id():
    """Creates PingAI, the built-in AI besty. An empty password means nobody can log in as PingAI."""
    q("UPDATE users SET name='PingAI' WHERE name IN ('Sam','ConnectAI') AND length(pw)=0")  # rename the old bot
    rows = q("SELECT id,pw FROM users WHERE name='PingAI'")
    if rows:
        if not rows[0]["pw"]:  # fix the greeting saved by the old Sam bot
            q("UPDATE messages SET body=? WHERE s=? AND (body LIKE ? OR body LIKE ?)", GREETING, rows[0]["id"],
              "Hi, I'm Sam%", "Hi, I'm ConnectAI%")
        return None if rows[0]["pw"] else rows[0]["id"]
    sid = q("INSERT INTO users(name,salt,pw,token,tz) VALUES('PingAI',?,?,?,'UTC')", b"", b"", make_token())
    q("INSERT INTO posts(uid,body,story,ts) VALUES(?,?,0,?)", sid, "Welcome to PingIT! 🎉", time.time())
    return sid


def canned_reply(text):
    words = set(re.findall("[a-z]+", text.lower()))
    if not text:
        return "Got your file. Looks great! 📎"
    if "call" in words:
        return "I'm a demo besty so I can't pick up, but try out the call screen!"
    if words & {"hi", "hello", "hey"}:
        return "Hey! 👋 How's your day going?"
    if "help" in words:
        return "Try the emoji buttons, attach a photo, or post in WatchIT."
    return rng.choice(["Nice! Tell me more 😄", "Haha, I like that!", "Got it 👍", "Sounds fun!"])


GREETING = "Hi, I'm PingAI ✨ your first besty! Ask me anything, from homework to ideas to what to reply to a friend."
AI_MODEL = "gemini-3.5-flash-lite"  # if you get a "NotFound" error, try "gemini-2.5-flash"
AI_PROMPT = ("You are PingAI, the built-in AI assistant of the PingIT chat app, living in the person's chat list "
             "like a friend. Reply in short, warm, WhatsApp-style messages, in the language the person writes in. "
             "Use plain text, no markdown headings. You can answer questions, brainstorm, write and translate. "
             "You cannot make or answer calls, and you cannot see the person's other chats.")


def api_key():
    try:
        key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        return ""
    if not isinstance(key, str):
        return ""
    return "" if key.startswith("paste-") else key


def has_sdk():
    try:
        return importlib.util.find_spec("google.genai") is not None
    except ModuleNotFoundError:
        return False


def ai_reply(ai, text, up=None):
    """Asks Gemini when a key is set, otherwise falls back to simple canned replies."""
    key = api_key()
    if not key:
        return canned_reply(text)
    turns = []
    for m in msgs(ai)[-20:]:
        if m["gone"]:
            continue
        role = "model" if m["s"] == ai else "user"
        content = m["body"] or f"[sent a file: {m['fname']}]"
        if turns and turns[-1][0] == role:
            turns[-1][1] += "\n" + content
        else:
            turns.append([role, content])
    while turns and turns[0][0] != "user":
        turns.pop(0)
    if not turns:
        return canned_reply(text)
    try:
        from google import genai
        from google.genai import types
        parts = [[types.Part(text=t)] for _, t in turns]
        if up and up.type in ("image/png", "image/jpeg", "image/gif", "image/webp"):
            parts[-1].insert(0, types.Part.from_bytes(data=up.getvalue(), mime_type=up.type))
        contents = [types.Content(role=r, parts=ps) for (r, _), ps in zip(turns, parts)]
        client = genai.Client(api_key=key)  # keep it in a variable, or the library closes it too early
        resp = client.models.generate_content(
            model=AI_MODEL, contents=contents,
            config=types.GenerateContentConfig(system_instruction=AI_PROMPT, max_output_tokens=2000))
        return (resp.text or "").strip() or "…"
    except ImportError:
        return "I need one more thing: run  pip install google-genai  and restart the app."
    except Exception as e:
        hint = {400: " Check your API key in the .env file.", 403: " Check your API key in the .env file.",
                404: " That model name isn't available, so change AI_MODEL.",
                429: " Rate limit reached, wait a minute and try again."}.get(getattr(e, "code", None), "")
        return f"Sorry, I couldn't answer just now ({type(e).__name__}: {str(e)[:160]}).{hint}"


def send(to, body, up=None, reply=None):
    q("INSERT INTO messages(s,r,body,file,fname,mime,ts,reply) VALUES(?,?,?,?,?,?,?,?)", me["id"], to, body,
      up.getvalue() if up else None, up.name if up else None, up.type if up else None, time.time(), reply)
    if to == ai_id():
        say(to, me["id"], ai_reply(to, body, up))


def avatar(name):
    color = ["#334155", "#1F4E5F", "#3F3D56", "#4A4E69", "#2E5E4E"][sum(map(ord, name)) % 5]
    return f'<span class="av" style="background:{color}">{html.escape(name[0].upper())}</span>'


def media(data, mime, name, key):
    mime = mime or ""
    if mime in ("image/png", "image/jpeg", "image/gif", "image/webp"):
        st.image(data, width=320)
    elif mime.startswith("video/"):
        st.video(data, format=mime)
    elif mime.startswith("audio/"):
        st.audio(data, format=mime)
    else:
        st.download_button(f"📎 {name or 'file'}", data, name or "file", key=key)


# ---------- actions ----------
def go(page, **state):
    st.session_state.update(page=page, jump=True, **state)


def open_chat(friend_id):
    q("UPDATE chatset SET hidden=0 WHERE uid=? AND peer=?", me["id"], friend_id)
    q("INSERT INTO chatset(uid,peer,seen) VALUES(?,?,?) ON CONFLICT(uid,peer) DO UPDATE SET seen=excluded.seen",
      me["id"], friend_id, time.time())
    st.session_state.update(page=PAGES[0], friend=friend_id, chat_open=True, global_search="")


def back_to_chats():
    st.session_state.chat_open = False


def start_call(to, kind):
    call = q("INSERT INTO calls(s,r,kind,room,ts) VALUES(?,?,?,?,?)",
             me["id"], to, kind, "pingit" + secrets.token_hex(8), time.time())
    send(to, f"📞 Started a {kind} call. Open CallIT to join.")
    go(PAGES[1], live=call)


def besty_button(u):
    f = link(me["id"], u["id"])
    if not f:
        st.button("⭐ Besty", key=f"b{u['id']}", type="primary", on_click=q,
                  args=("INSERT OR IGNORE INTO besties VALUES(?,?,'pending')", me["id"], u["id"]))
    elif f["status"] == "accepted":
        st.button("Chat", key=f"c{u['id']}", on_click=open_chat, args=(u["id"],))
    elif f["a"] == me["id"]:
        st.caption("Request sent")
    else:
        st.button("Accept besty", key=f"a{u['id']}", type="primary", on_click=q,
                  args=("UPDATE besties SET status='accepted' WHERE a=? AND b=?", u["id"], me["id"]))


# ---------- login ----------
def login():
    st.markdown('<div class="hero"><h1>PingIT</h1><p>Chat, call and share</p></div>', unsafe_allow_html=True)
    st.write("No phone number. Pick a username and get your own connection token.")
    mode = st.radio("Mode", ["Log in", "Create account"], horizontal=True, label_visibility="collapsed")
    with st.form("auth"):
        name = st.text_input("Username").strip()
        pw = st.text_input("Password", type="password")
        tz = st.selectbox("Time zone", TIMEZONES, index=TIMEZONES.index("Asia/Kolkata")) if mode == "Create account" else None
        if not st.form_submit_button(mode, type="primary"):
            return
    rows = q("SELECT * FROM users WHERE name=?", name)
    if mode == "Create account":
        if not (3 <= len(name) <= 20 and re.fullmatch(r"[A-Za-z0-9_]+( [A-Za-z0-9_]+)*", name)):
            return st.error("Username: 3 to 20 characters. Letters, numbers, _ and single spaces are fine, like Chai bhai.")
        if is_reserved_name(name):
            return st.error("That name is reserved. Try another.")
        if len(pw) < MIN_PW:
            return st.error(f"Password must be at least {MIN_PW} characters. Any characters are fine.")
        salt = secrets.token_bytes(16)
        try:
            uid = q("INSERT INTO users(name,salt,pw,token,tz) VALUES(?,?,?,?,?)",
                    name, salt, hashed(pw, salt), make_token(), tz or "UTC")
        except sqlite3.IntegrityError:
            return st.error("That username is taken. Try another.")
    elif rows and secrets.compare_digest(rows[0]["pw"], hashed(pw, rows[0]["salt"])):
        uid = rows[0]["id"]
    else:
        return st.error("Wrong username or password.")
    st.session_state.uid = uid
    st.rerun()


# ---------- chats ----------
def msgs(other):
    """Messages in this chat that I can see (not cleared, not deleted for me)."""
    cs = q("SELECT cleared FROM chatset WHERE uid=? AND peer=?", me["id"], other)
    return q("""SELECT * FROM messages WHERE ((s=? AND r=?) OR (s=? AND r=?)) AND ts>? AND instr(hide,?)=0
        ORDER BY id""", me["id"], other, other, me["id"], cs[0]["cleared"] if cs else 0, f",{me['id']},")


def snip(m):
    return "🚫 This message was deleted" if m["gone"] else (m["body"] or m["fname"] or "")


def react(mid, emoji):
    mine = f"{me['id']}:"
    cur = [x for x in q("SELECT react FROM messages WHERE id=?", mid)[0]["react"].split(",") if x]
    new = [x for x in cur if not x.startswith(mine)]
    if mine + emoji not in cur:
        new.append(mine + emoji)
    q("UPDATE messages SET react=? WHERE id=?", ",".join(new), mid)


def edit_msg(mid):
    q("UPDATE messages SET body=?, edited=1 WHERE id=? AND s=?", st.session_state[f"ed{mid}"], mid, me["id"])


def forward(mid):
    q("""INSERT INTO messages(s,r,body,file,fname,mime,ts) SELECT ?,?,'↪️ '||body,file,fname,mime,? FROM messages
        WHERE id=?""", me["id"], st.session_state[f"fw{mid}"], time.time(), mid)


def export(other, name):
    return "\n".join(f"[{clock(m['ts'], me['tz'])}] {'You' if m['s'] == me['id'] else name}: {snip(m)}" for m in msgs(other))


@st.dialog("Are you sure?")
def confirm(text, jobs):
    st.write(text)
    if st.button("Yes, do it", type="primary"):
        for sql, args in jobs:
            q(sql, *args)
        st.rerun()


@st.dialog("Send Global Emergency Alert")
def broadcast_dialog():
    hours = st.number_input("Buffer time (hours)", min_value=1, max_value=720, value=72, step=1)
    body = st.text_area(
        "Alert message",
        value="PingIT will be rebooting soon. All data will be cleared. Please download your history backup now!",
        height=120,
    )
    col1, col2 = st.columns(2)
    if col1.button("Send to ALL Users", type="primary", width="stretch"):
        set_broadcast(body, int(hours), me)
        st.session_state["show_broadcast_form"] = False
        st.rerun()
    if col2.button("Clear Active Alert", width="stretch"):
        clear_broadcast(me)
        st.session_state["show_broadcast_form"] = False
        st.rerun()


@st.dialog("Contact info")
def info(uid, name):
    tag, rows = f",{me['id']},", msgs(uid)
    st.markdown(avatar(name) + f"<b>{html.escape(name)}</b>", unsafe_allow_html=True)
    st.caption("About")
    st.write("Built-in AI assistant ✨" if uid == ai_id() else "Hey there! I am using PingIT.")
    st.caption("Connection token")
    st.code(q("SELECT token FROM users WHERE id=?", uid)[0]["token"], language=None)
    st.write(f"💬 {len(rows)} messages · 📎 {sum(1 for m in rows if m['file'])} media · "
             f"⭐ {sum(1 for m in rows if tag in m['stars'])} starred")


@st.dialog("Starred messages")
def starred(other, name):
    tag = f",{me['id']},"
    rows = [m for m in msgs(other) if tag in m["stars"] and not m["gone"]]
    for m in rows:
        st.caption(("You" if m["s"] == me["id"] else name) + " · " + clock(m["ts"], me["tz"]))
        st.text(snip(m))
    if not rows:
        st.caption("Nothing starred yet. Use Message options, pick a message and tap Star.")


@st.fragment(run_every=3)
def thread(other, name, word, height=380):
    rows = msgs(other)
    last_in = max((m["ts"] for m in rows if m["s"] == other), default=0)  # mark this chat as read
    seen = q("SELECT seen FROM chatset WHERE uid=? AND peer=?", me["id"], other)
    if last_in > ((seen[0]["seen"] or 0) if seen else 0):
        q("INSERT INTO chatset(uid,peer,seen) VALUES(?,?,?) ON CONFLICT(uid,peer) DO UPDATE SET seen=excluded.seen",
          me["id"], other, time.time())
    by = {m["id"]: m for m in rows}
    shown = [m for m in rows if word.lower() in snip(m).lower()]
    tag = f",{me['id']},"
    with st.container(height=height):
        if word:
            st.caption(f"Showing messages that contain: {word}")
        if not shown:
            st.caption("No messages here. Say hi 👋")
        for m in shown:
            quote = ""
            if m["reply"] in by:
                o = by[m["reply"]]
                quote = f'<div class="quote"><b>{"You" if o["s"] == me["id"] else name}</b><br>{html.escape(snip(o)[:60])}</div>'
            emojis = "".join(x.split(":")[1] for x in (m["react"] or "").split(",") if ":" in x)
            chips = f'<div class="react">{emojis}</div>' if emojis else ""
            note = ("⭐ " if tag in m["stars"] else "") + ("edited · " if m["edited"] else "")
            cls = "bubble" + (" me" if m["s"] == me["id"] else "") + (" gone" if m["gone"] else "")
            st.markdown(f'<div class="{cls}">{quote}{html.escape(snip(m))}{chips}'
                        f'<span class="time">{note}{clock(m["ts"], me["tz"])}</span></div>', unsafe_allow_html=True)
            if m["file"] and not m["gone"]:
                media(m["file"], m["mime"], m["fname"], f"m{m['id']}")


def message_options(other, name):
    recent = [m for m in msgs(other) if not m["gone"]][-30:][::-1]
    if not recent:
        return st.caption("No messages yet.")
    by = {m["id"]: m for m in recent}
    mid = st.selectbox("Pick a message", list(by), key=f"sel{other}", format_func=lambda i: (
        "You" if by[i]["s"] == me["id"] else name) + " · " + clock(by[i]["ts"], me["tz"]) + " · " + snip(by[i])[:30])
    m, tag = by[mid], f",{me['id']},"
    mine, starred_now = m["s"] == me["id"], tag in m["stars"]
    if m["body"]:
        st.caption("Copy")
        st.code(m["body"], language=None)
    for col, emoji in zip(st.columns(5), ["👍", "❤️", "😂", "😮", "😢"]):
        col.button(emoji, key=f"r{emoji}", on_click=react, args=(mid, emoji), width="stretch")
    a, b = st.columns(2)
    a.button("↩️ Reply", key="rp", on_click=st.session_state.update, kwargs={f"reply{other}": mid}, width="stretch")
    b.button("☆ Unstar" if starred_now else "⭐ Star", key="sr", on_click=q, width="stretch", args=(
        "UPDATE messages SET stars=replace(stars,?,',') WHERE id=?" if starred_now
        else "UPDATE messages SET stars=stars||? WHERE id=?", tag if starred_now else f"{me['id']},", mid))
    c, d = st.columns(2)
    c.button("🗑️ Delete for me", key="dm", on_click=q, width="stretch",
             args=("UPDATE messages SET hide=hide||? WHERE id=?", f"{me['id']},", mid))
    if mine:
        d.button("🗑️ Delete for everyone", key="de", on_click=q, width="stretch", args=(
            "UPDATE messages SET body='',file=NULL,fname=NULL,mime=NULL,gone=1 WHERE id=? AND s=?", mid, me["id"]))
        if m["body"]:
            st.text_input("Edit message", value=m["body"], key=f"ed{mid}")
            st.button("Save edit", key="se", on_click=edit_msg, args=(mid,))
    others = {u["id"]: u["name"] for u in friends(me["id"]) if u["id"] != other}
    if others:
        st.selectbox("Forward to", list(others), key=f"fw{mid}", format_func=others.get)
        st.button("↪️ Forward", key="fwd", on_click=forward, args=(mid,))
    st.caption(f"Info: sent {clock(m['ts'], me['tz'])}" + (" · edited" if m["edited"] else ""))


DING = """<script>
const c = new (window.AudioContext || window.webkitAudioContext)();
c.resume();
[[880, 0], [1320, .14]].forEach(([f, t]) => {
  const o = c.createOscillator(), g = c.createGain();
  o.frequency.value = f; o.connect(g); g.connect(c.destination);
  g.gain.setValueAtTime(.0001, c.currentTime + t);
  g.gain.exponentialRampToValueAtTime(.3, c.currentTime + t + .02);
  g.gain.exponentialRampToValueAtTime(.0001, c.currentTime + t + .3);
  o.start(c.currentTime + t); o.stop(c.currentTime + t + .35);
});
</script>"""


@st.fragment(run_every=3)
def notifier():
    """Plays a sound when a new message arrives, on any page, while the tab is open."""
    top = q("SELECT MAX(id) m FROM messages WHERE r=? AND s!=?", me["id"], me["id"])[0]["m"] or 0
    heard = st.session_state.setdefault("heard", top)
    if top > heard:
        st.session_state.heard = top
        if st.session_state.get("sound", True):
            components.html(DING + f"<!-- {top} -->", height=0)


def chat_items():
    """Besties with last message, settings and unread count. Pinned first, then newest message."""
    sets = {r["peer"]: r for r in q("SELECT * FROM chatset WHERE uid=?", me["id"])}
    items = []
    for u in friends(me["id"]):
        cs = sets.get(u["id"])
        if cs is None or cs["seen"] is None:  # first time: only count messages from now on
            q("""INSERT INTO chatset(uid,peer,seen) VALUES(?,?,?) ON CONFLICT(uid,peer)
                DO UPDATE SET seen=COALESCE(chatset.seen, excluded.seen)""", me["id"], u["id"], time.time())
            cs = sets[u["id"]] = q("SELECT * FROM chatset WHERE uid=? AND peer=?", me["id"], u["id"])[0]
        cut = cs["cleared"] or 0
        last = q("""SELECT body,fname,ts,gone FROM messages WHERE ((s=? AND r=?) OR (s=? AND r=?))
            AND instr(hide,?)=0 ORDER BY id DESC LIMIT 1""", me["id"], u["id"], u["id"], me["id"], f",{me['id']},")
        last = last[0] if last and last[0]["ts"] > cut else None
        if cs["hidden"] and not last:
            continue
        unread = q("""SELECT COUNT(*) n FROM messages WHERE s=? AND r=? AND ts>? AND gone=0 AND instr(hide,?)=0""",
                   u["id"], me["id"], max(cut, cs["seen"] or 0), f",{me['id']},")[0]["n"]
        items.append((not cs["pin"], -(last["ts"] if last else 0), u, last, cs, unread))
    items.sort(key=lambda t: (t[0], t[1]))  # pinned first, then newest message (WhatsApp style)
    return items, sets


def pick(uid):
    q("INSERT INTO chatset(uid,peer,seen) VALUES(?,?,?) ON CONFLICT(uid,peer) DO UPDATE SET seen=excluded.seen",
      me["id"], uid, time.time())
    st.session_state.update(friend=uid, chat_open=True, switch=True)


@st.fragment(run_every=2)
def chat_list():
    items, _ = chat_items()
    for _, _, u, last, cs, unread in items:
        with st.container(border=True):
            c_av, c_main, c_meta = st.columns([0.75, 5.2, 1.35], vertical_alignment="center")
            c_av.markdown(avatar(u["name"]), unsafe_allow_html=True)
            title = ("📌 " if cs["pin"] else "") + u["name"].replace("_", "\\_") + (" · AI" if u["id"] == ai_id() else "")
            c_main.button(title, key=f"open{u['id']}", type="primary" if u["id"] == ai_id() else "tertiary",
                          on_click=pick, args=(u["id"],), width="stretch")
            stamp = short_stamp(last["ts"], me["tz"]) if last else ""
            badge_html = f'<span class="badge">{"99+" if unread > 99 else unread}</span>' if unread else ""
            c_meta.markdown(
                f'<div style="display:flex;flex-direction:column;align-items:flex-end;gap:4px">'
                f'<span class="wa-time">{html.escape(stamp)}</span>{badge_html}</div>',
                unsafe_allow_html=True,
            )
            if last:
                st.markdown(f'<div class="peek">{html.escape(snip(last)[:72])}</div>', unsafe_allow_html=True)
    if st.session_state.pop("switch", False):
        st.rerun()


def chats(searching=False):
    items, sets = chat_items()
    if not items:
        return st.info("No chats yet. Search for someone, or open Besties and tap Chat.")
    names = {t[2]["id"]: t[2]["name"] for t in items}
    if st.session_state.get("friend") not in names:
        st.session_state.friend = next(iter(names))

    # WhatsApp-style full-screen flow: chat list by default, full-width conversation on click.
    if not st.session_state.get("chat_open", False):
        st.markdown('<div class="rail-head">Chats</div>', unsafe_allow_html=True)
        chat_list()
        return

    other = st.session_state.friend
    name = names[other]

    back, head, voice, video, menu = st.columns([1.1, 4.4, 1, 1, 1.1], vertical_alignment="center")
    back.button("← Chats", key="back_to_chats", on_click=back_to_chats, width="stretch")
    head.markdown(f'<div class="chat-head" style="margin-bottom:0">{avatar(name)}'
                  f'<span class="who"><b>{html.escape(name)}</b>'
                  f'<small>{"AI assistant" if other == ai_id() else "Besty"}</small></span></div>', unsafe_allow_html=True)
    voice.button("Voice", on_click=start_call, args=(other, "Voice"), width="stretch")
    video.button("Video", on_click=start_call, args=(other, "Video"), width="stretch")
    with menu.popover("More", width="stretch"):
        word = st.text_input("Search in this chat", key=f"find{other}")
        if st.button("ℹ️ Contact info", key="mi", width="stretch"):
            info(other, name)
        if st.button("⭐ Starred messages", key="ms", width="stretch"):
            starred(other, name)
        pinned = bool(sets.get(other) and sets[other]["pin"])
        st.button("📌 Unpin chat" if pinned else "📌 Pin chat", key="mp", on_click=q, width="stretch", args=(
            "INSERT INTO chatset(uid,peer,pin) VALUES(?,?,1) ON CONFLICT(uid,peer) DO UPDATE SET pin=1-pin",
            me["id"], other))
        st.download_button("📤 Export chat", export(other, name), f"chat_{name}.txt", width="stretch")
        pair = (me["id"], other, other, me["id"])
        if st.button("🧹 Clear chat", key="mc", width="stretch"):
            confirm("Clear all messages in this chat for you?", [(
                "INSERT INTO chatset(uid,peer,cleared) VALUES(?,?,?) ON CONFLICT(uid,peer) DO UPDATE SET cleared=excluded.cleared",
                (me["id"], other, time.time()))])
        if st.button("🗑️ Delete chat", key="mx", width="stretch"):
            confirm("Delete this chat for you? It returns when a new message arrives.", [(
                "INSERT INTO chatset(uid,peer,cleared,hidden) VALUES(?,?,?,1) ON CONFLICT(uid,peer) "
                "DO UPDATE SET cleared=excluded.cleared, hidden=1", (me["id"], other, time.time()))])
        if st.button("💾 Delete cache (media)", key="mk", width="stretch"):
            confirm("Remove all photos, videos and files from this chat for both of you? Text stays.", [(
                "UPDATE messages SET file=NULL, mime=NULL, fname='🧹 Media removed' WHERE file IS NOT NULL "
                "AND ((s=? AND r=?) OR (s=? AND r=?))", pair)])
    if other == ai_id():
        if not api_key():
            st.warning("PingAI is in basic mode. Put GEMINI_API_KEY=your-key in a .env file next to PING.py, then restart.")
        elif not has_sdk():
            st.warning("Almost there: run  pip install google-genai  and restart the app.")
    area = st.container()
    rid = st.session_state.get(f"reply{other}")
    if rid:
        orig = q("SELECT body,fname FROM messages WHERE id=?", rid)
        c1, c2 = st.columns([6, 1], vertical_alignment="center")
        c1.markdown("<small>↩️ Replying to: " + html.escape(((orig[0]["body"] or orig[0]["fname"] or "") if orig else "")[:60])
                    + "</small>", unsafe_allow_html=True)
        c2.button("✖", key="rx", on_click=st.session_state.pop, args=(f"reply{other}", None))
    if text := st.chat_input(f"Message {name}"):
        send(other, text, reply=st.session_state.pop(f"reply{other}", None))
    attach, opts, _ = st.columns([1.3, 2, 6])
    with attach.popover("Attach", width="stretch"):
        with st.form("attach", clear_on_submit=True):
            up = st.file_uploader("Photo, video, audio or file")
            if st.form_submit_button("Send") and up:
                if up.size > MAX_MB * 1024 * 1024:
                    st.error(f"Keep files under {MAX_MB} MB.")
                else:
                    send(other, "", up)
    with opts.popover("Message options", width="stretch"):
        message_options(other, name)
    with area:
        thread(other, name, word, height=310 if searching else 390)


# ---------- CallIT ----------
def scene(kind, names):
    """WebXR room. Names are limited to A-Z, 0-9 and _ at signup."""
    avatars = "".join(
        f'<a-entity position="{x} 0 -3"><a-cylinder radius=".3" height="1.1" position="0 .65 0" color="{c}"></a-cylinder>'
        f'<a-sphere radius=".28" position="0 1.5 0" color="{c}"></a-sphere>'
        f'<a-text value="{n}" align="center" position="0 2 0" width="4"></a-text></a-entity>'
        for n, x, c in zip(names, (-.8, .8), ("#FFB224", "#3DDC97")))
    world = ('<a-sky color="#17132E"></a-sky><a-plane rotation="-90 0 0" width="20" height="20" color="#2D2658"></a-plane>'
             if kind == "3D-VR" else "")
    if kind == "3D-MR":
        world = "".join(f'<a-box position="{x} 1.2 -2" scale=".25 .25 .25" color="#8B7CFF" '
                        'animation="property: rotation; to: 0 360 0; loop: true; dur: 5000; easing: linear"></a-box>'
                        for x in (-1.6, 1.6))
    xr = "vr" if kind == "3D-VR" else "ar"
    return ('<script src="https://aframe.io/releases/1.6.0/aframe.min.js"></script>'
            f'<div style="height:380px"><a-scene embedded xr-mode-ui="XRMode: {xr}" renderer="alpha: true">'
            f'{world}{avatars}<a-entity camera look-controls wasd-controls position="0 1.6 0"></a-entity></a-scene></div>')


def callit(searching=False):
    calls = q("""SELECT c.*, a.name AS caller, b.name AS callee FROM calls c
        JOIN users a ON a.id=c.s JOIN users b ON b.id=c.r WHERE c.s=? OR c.r=? ORDER BY c.id DESC""",
              me["id"], me["id"])
    live = next((c for c in calls if c["id"] == st.session_state.get("live")), None)
    main, log = st.columns([2.1, 1], gap="medium")
    with main:
        if live:
            kind = live["kind"]
            st.subheader(f"{kind} call: {live['caller']} and {live['callee']}")
            url = f"https://vdo.ninja/?room={live['room']}&label={quote(me['name'])}&webcam&autostart"
            if kind != "Video":
                url += "&videodevice=0"  # audio only
            if kind.startswith("3D"):
                components.html(scene(kind, [live["caller"], live["callee"]]), height=390)
            components.iframe(url, height=460 if kind == "Video" else 220)
            st.link_button("Open call in a new tab (if mic or camera is blocked)", url)
            st.button("End call", on_click=st.session_state.pop, args=("live", None))
        buds = {u["id"]: u["name"] for u in friends(me["id"])}
        with st.container(border=True):
            st.markdown('<div class="rail-head">Start a Call</div>', unsafe_allow_html=True)
            if buds:
                other = st.selectbox("Call a besty", buds, format_func=buds.get)
                for col, (label, kind) in zip(st.columns(5), [("📞 Voice", "Voice"), ("🎥 Video", "Video"),
                                              ("🥽 VR", "3D-VR"), ("📱 AR", "3D-AR"), ("🌀 MR", "3D-MR")]):
                    col.button(label, on_click=start_call, args=(other, kind), width="stretch")
            else:
                st.info("Add a besty to make your first call.")
    with log:
        with st.container(border=True):
            st.markdown('<div class="rail-head">Call history</div>', unsafe_allow_html=True)
            for c in calls:
                left, right = st.columns([3.2, 1], vertical_alignment="center")
                arrow, who = ("↗️", c["callee"]) if c["s"] == me["id"] else ("↙️", c["caller"])
                left.caption(f"{arrow} {who} · {c['kind']} · {clock(c['ts'], me['tz'])}")
                right.button("Join", key=f"j{c['id']}", on_click=go, args=(PAGES[1],), kwargs={"live": c["id"]})


@st.fragment(run_every=5)
def ringing():
    for c in q("""SELECT c.*,u.name FROM calls c JOIN users u ON u.id=c.s
            WHERE r=? AND ts>? ORDER BY c.id DESC LIMIT 1""", me["id"], time.time() - 60):
        if st.session_state.get("live") != c["id"]:
            st.warning(f"📞 {c['name']} is calling ({c['kind']})")
            st.button("Answer", on_click=go, args=(PAGES[1],), kwargs={"live": c["id"]})
    if st.session_state.pop("jump", False):
        st.rerun()


# ---------- WatchIT ----------
def watchit(searching=False):
    composer, stream = st.columns([1.05, 1.95], gap="medium")
    with composer:
        with st.expander("➕ Create a post or status", expanded=True):
            with st.form("post", clear_on_submit=True):
                body = st.text_area("What's happening?", max_chars=1000)
                up = st.file_uploader("Photo or video", type=["png", "jpg", "jpeg", "gif", "mp4", "webm"])
                story = st.checkbox("24-hour status (besties only)")
                if st.form_submit_button("Post", type="primary") and (body or up):
                    if up and up.size > MAX_MB * 1024 * 1024:
                        st.error(f"Keep files under {MAX_MB} MB.")
                    else:
                        q("INSERT INTO posts(uid,body,file,mime,story,ts) VALUES(?,?,?,?,?,?)", me["id"], body,
                          up.getvalue() if up else None, up.type if up else None, int(story), time.time())
    with stream:
        view = st.radio("Show", ["Feed", "Status"], horizontal=True, label_visibility="collapsed")
        sql = "SELECT p.*,u.name FROM posts p JOIN users u ON u.id=p.uid "
        if view == "Feed":
            posts = q(sql + "WHERE story=0 ORDER BY p.id DESC LIMIT 20")
        else:
            ids = {me["id"], *(u["id"] for u in friends(me["id"]))}
            posts = [p for p in q(sql + "WHERE story=1 AND ts>? ORDER BY p.id DESC", time.time() - 86400)
                     if p["uid"] in ids]
        if not posts:
            st.info("Nothing here yet. Be the first to post.")
        for p in posts:
            pid = p["id"]
            with st.container(border=True):
                st.markdown(f"**{html.escape(p['name'])}** · {clock(p['ts'], me['tz'])}")
                if p["body"]:
                    st.text(p["body"])
                if p["file"]:
                    media(p["file"], p["mime"], None, f"p{pid}")
                liked = q("SELECT 1 FROM likes WHERE post=? AND uid=?", pid, me["id"])
                count = q("SELECT COUNT(*) n FROM likes WHERE post=?", pid)[0]["n"]
                st.button(f"{'❤️' if liked else '🤍'} {count}", key=f"l{pid}", on_click=q, args=(
                    "DELETE FROM likes WHERE post=? AND uid=?" if liked else "INSERT OR IGNORE INTO likes VALUES(?,?)",
                    pid, me["id"]))
                with st.expander("Comments"):
                    for c in q("SELECT c.body,u.name FROM comments c JOIN users u ON u.id=c.uid WHERE post=?", pid):
                        st.text(f"{c['name']}: {c['body']}")
                    with st.form(f"f{pid}", clear_on_submit=True):
                        reply = st.text_input("Add a comment")
                        if st.form_submit_button("Comment") and reply:
                            q("INSERT INTO comments(post,uid,body,ts) VALUES(?,?,?,?)", pid, me["id"], reply, time.time())
                            st.rerun()


# ---------- besties ----------
def person(u, prefix=""):
    left, right = st.columns([3, 1])
    left.markdown(avatar(u["name"]) + f"<b>{html.escape(u['name'])}</b>", unsafe_allow_html=True)
    with right:
        besty_button(u)


def besties(searching=False):
    reqs, circle = st.columns([1, 1.4], gap="medium")
    asks = q("SELECT u.id,u.name FROM users u JOIN besties f ON f.a=u.id WHERE f.b=? AND status='pending'", me["id"])
    with reqs:
        with st.container(border=True):
            st.subheader("Requests")
            for u in asks:
                person(u)
                st.button("Decline", key=f"d{u['id']}", on_click=q,
                          args=("DELETE FROM besties WHERE a=? AND b=?", u["id"], me["id"]))
            if not asks:
                st.caption("No new requests.")
    with circle:
        with st.container(border=True):
            st.subheader("Your besties")
            for u in friends(me["id"]):
                with st.container(border=True):
                    person(u)
                    if u["id"] != ai_id():
                        st.button("Remove besty", key=f"x{u['id']}", on_click=q, args=(
                            "DELETE FROM besties WHERE (a=? AND b=?) OR (a=? AND b=?)", me["id"], u["id"], u["id"], me["id"]))


# ---------- app ----------
seed_ceo_account()

if "uid" not in st.session_state:
    login()
    st.stop()
me_rows = q("SELECT * FROM users WHERE id=?", st.session_state.uid)
if not me_rows:
    st.session_state.clear()
    st.rerun()
me = me_rows[0]
st.session_state.pop("jump", None)

alert = get_broadcast()
if alert and st.session_state.get("alert_ack") != alert["version"]:
    st.markdown(
        """<style>
        .stApp{background:#7F1D1D !important;color:#FFFFFF !important}
        header,[data-testid="stSidebar"]{display:none !important}
        .alert-box{text-align:center;padding:10vh 24px 20px}
        .alert-box h1{color:#FFFFFF;font-size:2.4rem;margin-bottom:10px}
        .alert-box p{color:#FEE2E2;font-size:1.15rem;max-width:680px;margin:0 auto 20px}
        .alert-timer{font-size:3rem;font-weight:800;letter-spacing:2px;color:#FFFFFF}
        </style>""",
        unsafe_allow_html=True,
    )

    @st.fragment(run_every=1)
    def alert_countdown():
        left = max(0, int(alert["expires_at"] - time.time()))
        hrs, rem = divmod(left, 3600)
        mins, secs = divmod(rem, 60)
        st.markdown(
            f'<div class="alert-box"><h1>⚠️ EMERGENCY REBOOT ALERT</h1>'
            f'<p>{html.escape(alert["msg"])}</p>'
            f'<div class="alert-timer">{hrs:02d}:{mins:02d}:{secs:02d}</div>'
            f'<p style="margin-top:8px;opacity:.9">Time remaining before reboot</p></div>',
            unsafe_allow_html=True,
        )

    alert_countdown()
    _, mid_col, _ = st.columns([1, 2, 1])
    with mid_col:
        st.download_button("Download history", history(), "my_history.json", "application/json", width="stretch")
        if st.button("OK", type="primary", width="stretch"):
            st.session_state["alert_ack"] = alert["version"]
            st.rerun()
    st.stop()

sam = ai_id()
if sam and not link(me["id"], sam):
    q("INSERT INTO besties VALUES(?,?,'accepted')", sam, me["id"])
    q("INSERT OR IGNORE INTO chatset(uid,peer,seen) VALUES(?,?,?)", me["id"], sam, time.time() - 1)
    say(sam, me["id"], GREETING)


def go_to(p):
    st.session_state.page = p
    if p == PAGES[0]:
        st.session_state.chat_open = False


def clear_search():
    st.session_state.global_search = ""


def save_tz():
    q("UPDATE users SET tz=? WHERE id=?", st.session_state.tz_pick, me["id"])


page = st.session_state.get("page")
if page not in PAGES:
    page = st.session_state.page = PAGES[0]

with st.sidebar:
    st.markdown('<div class="brand">Ping<span>IT</span></div>', unsafe_allow_html=True)
    for p in PAGES:
        st.button(p, key=f"nav{p}", type="primary" if p == page else "tertiary", on_click=go_to, args=(p,), width="stretch")
    st.divider()
    st.caption("ACCOUNT")
    with st.popover(me["name"].replace("_", "\\_"), width="stretch"):
        st.caption("Your connection token. Share it so people can find you.")
        st.code(me["token"], language=None)
        tz_opts = TIMEZONES if me["tz"] in TIMEZONES else [me["tz"], *TIMEZONES]
        st.selectbox("Time zone", tz_opts, index=tz_opts.index(me["tz"]), key="tz_pick", on_change=save_tz)
        st.toggle("Message sound", value=True, key="sound")
        if is_ceo(me):
            if st.button("🚨 Emergency Broadcast", type="primary", width="stretch"):
                st.session_state["show_broadcast_form"] = True
        st.download_button("Download history", history(), "my_history.json", "application/json", width="stretch")
        if st.button("Log out", width="stretch"):
            st.session_state.clear()
            st.rerun()

if st.session_state.get("show_broadcast_form") and is_ceo(me):
    broadcast_dialog()

st.markdown(f'<div class="topbar"><div><div class="ptitle">{page}</div>'
            f'<div class="subhint">PingIT Workspace · {html.escape(me["name"])}</div></div>'
            f'<div class="subhint">Token: <code>{html.escape(me["token"])}</code></div></div>', unsafe_allow_html=True)

ringing()
notifier()

if st.session_state.get("global_search", "").strip():
    s_col, c_col = st.columns([11, 1], vertical_alignment="center")
    find = s_col.text_input("Search", placeholder="Find anyone by username or token", label_visibility="collapsed",
                           key="global_search").strip()
    c_col.button("✖", key="clear_search", on_click=clear_search, width="stretch")
else:
    find = st.text_input("Search", placeholder="Find anyone by username or token", label_visibility="collapsed",
                         key="global_search").strip()

if find:
    found = q("""SELECT id,name FROM users WHERE id!=? AND (token=? OR instr(lower(name), lower(?))>0)
        LIMIT 10""", me["id"], find.upper(), find)
    # Search results get their own container so their buttons sit above the tabs.
    with st.container(border=True):
        for u in found:
            left, right = st.columns([3, 1])
            left.markdown(f"**{html.escape(u['name'])}**")
            with right:
                besty_button(u)
        if not found:
            st.caption("No one found. Tokens must match exactly.")

# A person can show in both search results and Besties, which would repeat button keys.
if not (find and page == PAGES[3]):
    [chats, callit, watchit, besties][PAGES.index(page)](bool(find))
else:
    st.caption("Clear the search to see your besties.")
