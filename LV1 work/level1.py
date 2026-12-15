#!/usr/bin/env python3
"""Level 1：會員資料健檢（僅用標準函式庫）
用法：python3 work/level1.py   （於專案根目錄執行）
輸出：work/out/level1_profile.txt、members_clean.csv、level1.db、answers_level1.json
"""
import csv, json, re, sqlite3, datetime as dt
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "level1" / "crm_members.csv"
POS = ROOT / "level1" / "pos.db"
OUT = ROOT / "work" / "out"
OUT.mkdir(parents=True, exist_ok=True)
EXPORT_DATE = dt.date(2026, 11, 30)

log_lines = []
def log(*a):
    s = " ".join(str(x) for x in a)
    print(s); log_lines.append(s)

def blank(v):
    return v is None or str(v).strip() == ""

# ---------- STD 標準化函式 ----------
def std_phone(v):                       # STD-01
    d = re.sub(r"\D", "", v or "")
    if d.startswith("886"):
        d = "0" + d[3:]
    return d if re.fullmatch(r"09\d{8}", d) else None

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
def std_email(v):                       # STD-02
    s = (v or "").strip().lower()
    return s if EMAIL_RE.match(s) else None

def std_date(v):                        # STD-03
    s = (v or "").strip()
    pats = [
        (r"(\d{4})/(\d{1,2})/(\d{1,2})", 0),
        (r"(\d{4})-(\d{1,2})-(\d{1,2})", 0),
        (r"(\d{4})(\d{2})(\d{2})", 0),
        (r"(\d{3})[/.](\d{2})[/.](\d{2})", 1911),   # 民國
    ]
    for p, off in pats:
        m = re.fullmatch(p, s)
        if m:
            y, mo, d = (int(x) for x in m.groups())
            try:
                return dt.date(y + off, mo, d).isoformat()
            except ValueError:
                return None
    return None

GENDER = {"m": "M", "男": "M", "1": "M", "male": "M",
          "f": "F", "女": "F", "2": "F", "female": "F"}
def std_gender(v):                      # STD-04
    return GENDER.get((v or "").strip().lower(), "U")

CITY = {
    "臺北市": ["台北", "台北市", "臺北", "臺北市", "taipei", "tpe", "taipei city"],
    "新北市": ["新北", "新北市", "new taipei", "new taipei city"],
    "桃園市": ["桃園", "桃園市", "taoyuan"],
    "臺中市": ["台中", "台中市", "臺中", "臺中市", "taichung"],
    "臺南市": ["台南", "台南市", "臺南", "臺南市", "tainan"],
    "高雄市": ["高雄", "高雄市", "kaohsiung"],
}
CITY_MAP = {alias: std for std, aliases in CITY.items() for alias in aliases}
unmapped_city = Counter()
def std_city(v):                        # STD-05
    s = (v or "").strip()
    if not s:
        return "未知"
    k = s.lower()
    if k not in CITY_MAP:
        unmapped_city[s] += 1
        return "未知"
    return CITY_MAP[k]

def std_member_id(v):                   # STD-06
    s = (v or "").strip().upper()
    if s.startswith("M"):
        s = s[1:]
    return "M" + s.zfill(6) if s.isdigit() else None

LEVEL = {"一般": "一般", "normal": "一般", "general": "一般",
         "銀卡": "銀卡", "silver": "銀卡", "金卡": "金卡", "gold": "金卡"}
def std_level(v):
    return LEVEL.get((v or "").strip().lower())

# ---------- 1-1 盤點 ----------
with open(SRC, encoding="utf-8-sig", newline="") as f:
    reader = csv.reader(f)
    header = next(reader)
    raw = [r for r in reader]
log("=== 1-1 資料盤點 ===")
log(f"crm_members.csv：CSV（UTF-8），{len(raw)} 筆，欄位 {header}")
con = sqlite3.connect(POS)
for (t,) in con.execute("select name from sqlite_master where type='table'"):
    cols = [c[1] for c in con.execute(f"pragma table_info({t})")]
    n = con.execute(f"select count(*) from {t}").fetchone()[0]
    log(f"pos.db / {t}：SQLite，{n} 筆，欄位 {cols}")

# ---------- 1-2 剖析 ----------
log("\n=== 1-2 資料剖析 ===")
seen, rows = set(), []
for r in raw:
    t = tuple(r)
    if t not in seen:
        seen.add(t); rows.append(dict(zip(header, r)))
q1, q2 = len(raw), len(raw) - len(rows)
log(f"原始 {q1} 筆，完全重複 {q2} 筆，剖析基礎 {len(rows)} 筆")

log("\n欄位空值（空字串或只有空白視為空值）：")
for c in header:
    n = sum(blank(r[c]) for r in rows)
    log(f"  {c:<13} {n:>4}  {n/len(rows):6.1%}")

for c in ["gender", "city", "member_level"]:
    log(f"\n{c} 原始值：{dict(Counter(r[c] for r in rows).most_common())}")

bad_email = [r for r in rows if not blank(r["email"]) and std_email(r["email"]) is None]
bad_phone = [r for r in rows if not blank(r["phone"]) and std_phone(r["phone"]) is None]
bad_birth = [r for r in rows if not blank(r["birthday"]) and std_date(r["birthday"]) is None]
late_join = [r for r in rows if (d := std_date(r["join_date"])) and d > EXPORT_DATE.isoformat()]
for name, lst, col in [("Email 無效", bad_email, "email"), ("手機無效", bad_phone, "phone"),
                       ("生日無效", bad_birth, "birthday"), ("入會日晚於匯出日", late_join, "join_date")]:
    log(f"\n{name}：{len(lst)} 筆 → " + ", ".join(f"{r['member_id']}={r[col]!r}" for r in lst))
bad_join = [r for r in rows if not blank(r["join_date"]) and std_date(r["join_date"]) is None]
log(f"\n(參考) 入會日無法解析：{len(bad_join)} 筆")

# ---------- 1-3 標準化與去重 ----------
clean = []
for r in rows:
    clean.append({
        "member_id": std_member_id(r["member_id"]),
        "name": r["name"].strip(),
        "gender": std_gender(r["gender"]),
        "birthday": std_date(r["birthday"]),
        "phone": std_phone(r["phone"]),
        "email": std_email(r["email"]),
        "city": std_city(r["city"]),
        "join_date": std_date(r["join_date"]),
        "member_level": std_level(r["member_level"]),
    })
if unmapped_city:
    log(f"\n⚠ 未對應的城市值（已歸為未知）：{dict(unmapped_city)}")
unk_level = [r["member_id"] for r in clean if r["member_level"] is None]
if unk_level:
    log(f"⚠ 無法對應的會員等級：{unk_level}")

def dedup_key(i, r):
    if r["phone"]: return ("phone", r["phone"])
    if r["email"]: return ("email", r["email"])
    return ("row", i)

def sort_key(r):  # join_date 最早；空值排最後；同日 member_id 數字較小
    return (r["join_date"] or "9999-99-99", int(r["member_id"][1:]))

groups = {}
for i, r in enumerate(clean):
    groups.setdefault(dedup_key(i, r), []).append(r)
final = sorted((min(g, key=sort_key) for g in groups.values()), key=lambda r: r["member_id"])
for r in final:
    r["join_after_export"] = int(bool(r["join_date"]) and r["join_date"] > EXPORT_DATE.isoformat())
log(f"\n=== 1-3 標準化與去重 ===\n標準化後 {len(clean)} 筆，同人重複移除 {len(clean)-len(final)} 筆，最終 {len(final)} 位會員")

cols = list(final[0].keys())
with open(OUT / "members_clean.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(final)
db = sqlite3.connect(OUT / "level1.db")
db.execute("drop table if exists members")
db.execute("""create table members (member_id TEXT PRIMARY KEY, name TEXT, gender TEXT, birthday TEXT,
  phone TEXT, email TEXT, city TEXT, join_date TEXT, member_level TEXT, join_after_export INTEGER)""")
db.executemany(f"insert into members values ({','.join('?'*len(cols))})", [tuple(r.values()) for r in final])
db.execute("drop table if exists stores")
db.execute("create table stores (store_id TEXT PRIMARY KEY, store_name TEXT, city TEXT, city_raw TEXT, open_date TEXT, status TEXT)")
for sid, nm, city, od, st in con.execute("select store_id, store_name, city, open_date, status from stores"):
    db.execute("insert into stores values (?,?,?,?,?,?)", (sid, nm, std_city(city), city, od, (st or "").strip().upper()))
db.commit()

# ---------- 1-5 分析 ----------
log("\n=== 1-5 簡單分析 ===")
sql = """
with m as (select city, count(*) n from members group by city),
     s as (select city, count(*) n from stores where status='OPEN' group by city)
select m.city, m.n, coalesce(s.n,0), case when s.n>0 then round(1.0*m.n/s.n, 1) end
from m left join s using(city) order by m.n desc"""
stats = {}
log(f"{'城市':<6}{'會員數':>6}{'營業門市':>8}{'平均會員/店':>10}")
for city, n, sn, avg in db.execute(sql):
    stats[city] = (n, sn, avg)
    log(f"{city:<6}{n:>6}{sn:>8}{avg if avg is not None else '-':>10}")
if unmapped_city:
    log(f"⚠ 未對應的城市值：{dict(unmapped_city)}")

kh_n, kh_s, _ = stats["高雄市"]
answers = {
    "Q1": q1, "Q2": q2, "Q3": len(bad_email), "Q4": len(bad_phone), "Q5": len(bad_birth),
    "Q6": len(late_join), "Q7": len(final), "Q8": stats.get("臺北市", (0,))[0],
    "Q9": round(kh_n / kh_s + 1e-9, 1),
}
log("\n答案：", answers)
(ROOT / "answers_level1.json").write_text(json.dumps(answers, ensure_ascii=False, indent=2), encoding="utf-8")
(OUT / "level1_profile.txt").write_text("\n".join(log_lines), encoding="utf-8")
