"""
帳號系統：email 註冊（寄驗證碼）、登入、忘記密碼、記住登入、存課表與問答紀錄。

- 資料放在 data/users.db（SQLite，不上傳；路徑可用環境變數 USERS_DB 改）。
- 密碼用 PBKDF2-SHA256 加鹽雜湊，不存明碼；驗證碼、登入 token 也只存雜湊。
- 寄信用 .env 的 SMTP_*（例如 Gmail 應用程式密碼）。沒設定時把驗證碼印在終端機，方便本機測試。
- 登入是選用的：沒登入時介面一切照舊。
"""

import hashlib
import hmac
import json
import os
import re
import secrets
import smtplib
import sqlite3
import time
from email.message import EmailMessage
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PW_MIN = 8
CODE_TTL = 10 * 60            # 驗證碼 10 分鐘內有效
CODE_TRIES = 5                # 同一組驗證碼最多試 5 次
RESEND_GAP = 60               # 60 秒內不重寄
SESSION_DAYS = 30             # 「記住我」30 天
PBKDF2_ROUNDS = 200_000
HISTORY_MAX = 50              # 每學期最多存 50 輪問答

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}$")

# 錯誤代碼：介面用 i18n 顯示（auth_err_<代碼>）
BAD_EMAIL, SHORT_PW, BLANK_PW, TAKEN, NO_USER, BAD_PW, UNVERIFIED, BAD_CODE, EXPIRED, TOO_MANY, WAIT, MAIL_FAIL = (
    "bad_email", "short_pw", "blank_pw", "taken", "no_user", "bad_pw", "unverified", "bad_code", "expired",
    "too_many", "wait", "mail_fail")
# 管理者頁面用
DISABLED, NOT_ADMIN, SELF, ENV_ADMIN = "disabled", "not_admin", "self", "env_admin"


class AuthError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def db_path():
    return Path(os.environ.get("USERS_DB", ROOT / "data" / "users.db"))


def _conn():
    p = db_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(p)
    c.row_factory = sqlite3.Row
    c.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, pw_hash TEXT NOT NULL,
            verified INTEGER NOT NULL DEFAULT 0, created REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS codes (
            email TEXT NOT NULL, purpose TEXT NOT NULL, code_hash TEXT NOT NULL,
            expires REAL NOT NULL, tries INTEGER NOT NULL DEFAULT 0, sent REAL NOT NULL,
            PRIMARY KEY (email, purpose));
        CREATE TABLE IF NOT EXISTS sessions (
            token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL, expires REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS user_data (
            user_id INTEGER NOT NULL, term TEXT NOT NULL, key TEXT NOT NULL, value TEXT NOT NULL,
            updated REAL NOT NULL, PRIMARY KEY (user_id, term, key));
    """)
    # 12/20 加管理者頁面：舊的 users.db（例如 TUF 上已經有人註冊）自動補欄位，不用刪資料庫
    cols = {r["name"] for r in c.execute("PRAGMA table_info(users)")}
    for col, ddl in (("is_admin", "INTEGER NOT NULL DEFAULT 0"), ("disabled", "INTEGER NOT NULL DEFAULT 0"),
                     ("last_login", "REAL")):
        if col not in cols:
            c.execute(f"ALTER TABLE users ADD COLUMN {col} {ddl}")
    return c


# ---------- 管理者 ----------

def admin_emails():
    """.env 的 ADMIN_EMAILS（逗號分隔）：這些信箱註冊並驗證後一定是管理者，頁面上也取消不了。"""
    return {norm_email(e) for e in os.environ.get("ADMIN_EMAILS", "").split(",") if e.strip()}


def _public(u):
    return {"id": u["id"], "email": u["email"],
            "is_admin": bool(u["is_admin"]) or u["email"] in admin_emails()}


def _touch(c, uid):
    c.execute("UPDATE users SET last_login=? WHERE id=?", (time.time(), uid))
    c.commit()


def refresh(user):
    """每次重畫頁面都重新讀一次：帳號被刪、被停用就當作登出；被設成／取消管理者馬上生效。"""
    if not user:
        return None
    with _conn() as c:
        u = c.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone()
        return _public(u) if u and u["verified"] and not u["disabled"] else None


# ---------- 雜湊 ----------

def _hash_pw(pw, salt=None):
    salt = salt or secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), PBKDF2_ROUNDS).hex()
    return f"pbkdf2${PBKDF2_ROUNDS}${salt}${h}"


def _check_pw(pw, stored):
    try:
        _, rounds, salt, h = stored.split("$")
        got = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), int(rounds)).hex()
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(got, h)


def _sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


# ---------- 檢查 ----------

def check_pw(pw):
    """新密碼：至少 PW_MIN 個字，而且不能全是空白（12/19 防呆測試：8 個空白也能註冊）。"""
    pw = pw or ""
    if len(pw) < PW_MIN:
        raise AuthError(SHORT_PW)
    if not pw.strip():
        raise AuthError(BLANK_PW)


def norm_email(email):
    return (email or "").strip().lower()


def valid_email(email):
    e = norm_email(email)
    return len(e) <= 254 and bool(EMAIL_RE.match(e))


def _user(c, email):
    return c.execute("SELECT * FROM users WHERE email=?", (norm_email(email),)).fetchone()


# ---------- 寄信 ----------

MAIL_TEXT = {
    "verify": ("輔大選課助理 註冊驗證碼 / Sign-up code",
               "你的註冊驗證碼是 {code}，10 分鐘內有效。\nYour sign-up code is {code}. It expires in 10 minutes."),
    "reset": ("輔大選課助理 重設密碼驗證碼 / Password reset code",
              "你的重設密碼驗證碼是 {code}，10 分鐘內有效。不是你本人申請的話，請忽略這封信。\n"
              "Your password reset code is {code}. It expires in 10 minutes. "
              "If you did not ask for it, ignore this email."),
}


def mail_configured():
    return bool(os.environ.get("SMTP_HOST") and os.environ.get("SMTP_USER") and os.environ.get("SMTP_PASSWORD"))


def send_mail(to, subject, body):
    """寄信；沒設定 SMTP 時印在終端機（本機測試用）。測試可以換掉這個函式。"""
    if not mail_configured():
        print(f"[auth] SMTP 未設定，信件沒有寄出 → {to}\n{subject}\n{body}\n", flush=True)
        return
    msg = EmailMessage()
    msg["From"] = os.environ.get("MAIL_FROM") or os.environ["SMTP_USER"]
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    host, port = os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT", "587"))
    with smtplib.SMTP(host, port, timeout=20) as s:
        s.starttls()
        s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        s.send_message(msg)


def _send_code(c, email, purpose):
    now = time.time()
    old = c.execute("SELECT sent FROM codes WHERE email=? AND purpose=?", (email, purpose)).fetchone()
    if old and now - old["sent"] < RESEND_GAP:
        raise AuthError(WAIT)
    code = f"{secrets.randbelow(10**6):06d}"
    subject, body = MAIL_TEXT[purpose]
    try:
        send_mail(email, subject, body.format(code=code))
    except Exception as e:                       # 寄信失敗：不要讓整個介面掛掉
        print(f"[auth] 寄信失敗：{e}", flush=True)
        raise AuthError(MAIL_FAIL)
    c.execute("INSERT OR REPLACE INTO codes VALUES (?,?,?,?,0,?)",
              (email, purpose, _sha(code), now + CODE_TTL, now))
    c.commit()


def _use_code(c, email, purpose, code):
    row = c.execute("SELECT * FROM codes WHERE email=? AND purpose=?", (email, purpose)).fetchone()
    if not row:
        raise AuthError(BAD_CODE)
    if time.time() > row["expires"]:
        raise AuthError(EXPIRED)
    if row["tries"] >= CODE_TRIES:
        raise AuthError(TOO_MANY)
    if not hmac.compare_digest(_sha((code or "").strip()), row["code_hash"]):
        c.execute("UPDATE codes SET tries=tries+1 WHERE email=? AND purpose=?", (email, purpose))
        c.commit()
        raise AuthError(TOO_MANY if row["tries"] + 1 >= CODE_TRIES else BAD_CODE)
    c.execute("DELETE FROM codes WHERE email=? AND purpose=?", (email, purpose))


# ---------- 註冊、登入、忘記密碼 ----------

def register(email, pw):
    """建立（尚未驗證的）帳號並寄驗證碼。同一個 email 還沒驗證時可以重新註冊（改密碼、重寄）。"""
    email = norm_email(email)
    if not valid_email(email):
        raise AuthError(BAD_EMAIL)
    check_pw(pw)
    with _conn() as c:
        u = _user(c, email)
        if u and u["verified"]:
            raise AuthError(TAKEN)
        _send_code(c, email, "verify")
        if u:
            c.execute("UPDATE users SET pw_hash=? WHERE id=?", (_hash_pw(pw), u["id"]))
        else:
            c.execute("INSERT INTO users (email, pw_hash, verified, created) VALUES (?,?,0,?)",
                      (email, _hash_pw(pw), time.time()))
        c.commit()


def resend_verify(email):
    email = norm_email(email)
    with _conn() as c:
        u = _user(c, email)
        if not u:
            raise AuthError(NO_USER)
        if u["verified"]:
            raise AuthError(TAKEN)
        _send_code(c, email, "verify")


def verify(email, code):
    """驗證碼正確 → 帳號啟用，回傳 user dict。"""
    email = norm_email(email)
    with _conn() as c:
        u = _user(c, email)
        if not u:
            raise AuthError(NO_USER)
        if u["disabled"]:
            raise AuthError(DISABLED)
        _use_code(c, email, "verify", code)
        c.execute("UPDATE users SET verified=1 WHERE id=?", (u["id"],))
        _touch(c, u["id"])
        return _public(c.execute("SELECT * FROM users WHERE id=?", (u["id"],)).fetchone())


def login(email, pw):
    email = norm_email(email)
    with _conn() as c:
        u = _user(c, email)
        if not u:
            raise AuthError(NO_USER)
        if not _check_pw(pw or "", u["pw_hash"]):
            raise AuthError(BAD_PW)
        if not u["verified"]:
            raise AuthError(UNVERIFIED)
        if u["disabled"]:
            raise AuthError(DISABLED)
        _touch(c, u["id"])
        return _public(u)


def request_reset(email):
    """忘記密碼：不管這個 email 有沒有註冊，對外都一樣（不透露誰有帳號；12/19 防呆測試）。
    有註冊才真的寄；60 秒內重按也不報錯，只是不重寄。"""
    email = norm_email(email)
    if not valid_email(email):
        raise AuthError(BAD_EMAIL)
    with _conn() as c:
        u = _user(c, email)
        if not u or not u["verified"] or u["disabled"]:
            return
        try:
            _send_code(c, email, "reset")
        except AuthError as e:
            if e.code != WAIT:
                raise


def reset_password(email, code, new_pw):
    email = norm_email(email)
    check_pw(new_pw)
    with _conn() as c:
        u = _user(c, email)
        if not u or u["disabled"]:
            raise AuthError(BAD_CODE)              # 沒註冊（或被停用）的 email 也只說驗證碼不對
        _use_code(c, email, "reset", code)
        c.execute("UPDATE users SET pw_hash=? WHERE id=?", (_hash_pw(new_pw), u["id"]))
        c.execute("DELETE FROM sessions WHERE user_id=?", (u["id"],))      # 其他裝置一律登出
        _touch(c, u["id"])
        return _public(u)


# ---------- 記住登入（token 放在瀏覽器 cookie，資料庫只存雜湊） ----------

def new_session(user_id, days=SESSION_DAYS):
    token = secrets.token_urlsafe(32)
    with _conn() as c:
        c.execute("DELETE FROM sessions WHERE expires < ?", (time.time(),))
        c.execute("INSERT INTO sessions VALUES (?,?,?)", (_sha(token), user_id, time.time() + days * 86400))
        c.commit()
    return token


def session_user(token):
    if not token:
        return None
    with _conn() as c:
        row = c.execute("SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id "
                        "WHERE s.token_hash=? AND s.expires > ? AND u.verified=1 AND u.disabled=0",
                        (_sha(token), time.time())).fetchone()
        if not row:
            return None
        _touch(c, row["id"])
        return _public(row)


def end_session(token):
    if token:
        with _conn() as c:
            c.execute("DELETE FROM sessions WHERE token_hash=?", (_sha(token),))
            c.commit()


# ---------- 使用者資料：課表、問答紀錄（每學期分開） ----------

def save(user_id, term, key, value):
    with _conn() as c:
        c.execute("INSERT OR REPLACE INTO user_data VALUES (?,?,?,?,?)",
                  (user_id, term, key, json.dumps(value, ensure_ascii=False), time.time()))
        c.commit()


def load(user_id, term, key, default=None):
    with _conn() as c:
        row = c.execute("SELECT value FROM user_data WHERE user_id=? AND term=? AND key=?",
                        (user_id, term, key)).fetchone()
    if not row:
        return default
    try:
        return json.loads(row["value"])
    except ValueError:
        return default


def save_raw(user_id, term, key, blob):
    """已經是 JSON 字串（介面用來比對有沒有變，避免重複寫入）。"""
    with _conn() as c:
        c.execute("INSERT OR REPLACE INTO user_data VALUES (?,?,?,?,?)", (user_id, term, key, blob, time.time()))
        c.commit()


def merge_ids(saved, local, limit):
    """登入時合併課表：帳號裡的在前，這次瀏覽新加的接在後面，不重複，最多 limit 門。"""
    out = []
    for cid in list(saved or []) + list(local or []):
        if cid not in out:
            out.append(cid)
    return out[:limit]


def merge_history(saved, local, limit=HISTORY_MAX):
    """登入時合併問答紀錄：帳號裡的在前，這次瀏覽的接在後面，只留最後 limit 輪。"""
    seen = {json.dumps(x, ensure_ascii=False, sort_keys=True) for x in saved or []}
    out = list(saved or []) + [x for x in local or []
                               if json.dumps(x, ensure_ascii=False, sort_keys=True) not in seen]
    return out[-limit:]


def storable(turns, limit=HISTORY_MAX):
    """只存得進 JSON 的問答（保險起見），最後 limit 輪。"""
    out = []
    for x in (turns or [])[-limit:]:
        try:
            json.dumps(x, ensure_ascii=False)
            out.append(x)
        except (TypeError, ValueError):
            pass
    return out


# ---------- 管理者頁面的帳號操作（每個都先在資料庫確認操作的人是管理者，不信任介面） ----------

def _require_admin(c, actor_id):
    a = c.execute("SELECT * FROM users WHERE id=?", (actor_id,)).fetchone()
    if not a or not a["verified"] or a["disabled"] or not _public(a)["is_admin"]:
        raise AuthError(NOT_ADMIN)


def _target(c, actor_id, uid):
    _require_admin(c, actor_id)
    if uid == actor_id:
        raise AuthError(SELF)                    # 不能停用／刪除／降級自己，免得把自己鎖在外面
    u = c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not u:
        raise AuthError(NO_USER)
    return u


def list_users(actor_id):
    with _conn() as c:
        _require_admin(c, actor_id)
        env = admin_emails()
        now = time.time()
        rows = c.execute("""
            SELECT u.*, (SELECT COUNT(*) FROM sessions s WHERE s.user_id=u.id AND s.expires > ?) AS n_sessions,
                   (SELECT GROUP_CONCAT(term) FROM (SELECT DISTINCT term FROM user_data d WHERE d.user_id=u.id)) AS terms
            FROM users u ORDER BY u.created""", (now,)).fetchall()
        return [{"id": r["id"], "email": r["email"], "verified": bool(r["verified"]), "disabled": bool(r["disabled"]),
                 "is_admin": bool(r["is_admin"]) or r["email"] in env, "env_admin": r["email"] in env,
                 "created": r["created"], "last_login": r["last_login"], "n_sessions": r["n_sessions"],
                 "terms": sorted((r["terms"] or "").split(",")) if r["terms"] else []} for r in rows]


def set_disabled(actor_id, uid, flag):
    with _conn() as c:
        u = _target(c, actor_id, uid)
        if flag and u["email"] in admin_emails():
            raise AuthError(ENV_ADMIN)
        c.execute("UPDATE users SET disabled=? WHERE id=?", (1 if flag else 0, uid))
        if flag:
            c.execute("DELETE FROM sessions WHERE user_id=?", (uid,))      # 停用 → 所有裝置馬上登出
        c.commit()


def set_admin(actor_id, uid, flag):
    with _conn() as c:
        u = _target(c, actor_id, uid)
        if not flag and u["email"] in admin_emails():
            raise AuthError(ENV_ADMIN)
        c.execute("UPDATE users SET is_admin=? WHERE id=?", (1 if flag else 0, uid))
        c.commit()


def end_all_sessions(actor_id, uid):
    """強制登出：刪掉這個帳號所有「記住我」token（已開著的分頁下次重畫也會被登出，見 refresh）。"""
    with _conn() as c:
        _target(c, actor_id, uid)
        c.execute("DELETE FROM sessions WHERE user_id=?", (uid,))
        c.commit()


def delete_user(actor_id, uid):
    """刪除帳號，連同課表、問答紀錄、登入 token、驗證碼。不能復原。"""
    with _conn() as c:
        u = _target(c, actor_id, uid)
        if u["email"] in admin_emails():
            raise AuthError(ENV_ADMIN)
        for sql in ("DELETE FROM sessions WHERE user_id=?", "DELETE FROM user_data WHERE user_id=?",
                    "DELETE FROM users WHERE id=?"):
            c.execute(sql, (uid,))
        c.execute("DELETE FROM codes WHERE email=?", (u["email"],))
        c.commit()
