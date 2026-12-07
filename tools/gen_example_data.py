# -*- coding: utf-8 -*-
"""生成报告/幻灯片的示例数据。所有数字由本脚本算出，写进 DOC，
   保证 KPI、月度、门店、渠道、品类、利润桥互相自洽。"""
import json, pathlib, re

# ---------- 基础数据（唯一的来源） ----------
STORES = ["Tech Park", "Riverside", "Main St", "Airport", "Old Town", "Campus"]
MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]

# 2025 每月销售额（千元）。最好、最差的月份由下面算出来写进标题，不手写
SALES_M2025 = [15.2, 12.1, 16.8, 17.5, 18.9, 20.4, 22.6, 23.1, 19.7, 18.2, 19.4, 21.4]
# 2024 每月销售额，用于算同比
SALES_M2024 = [14.6, 11.8, 15.9, 16.8, 17.9, 19.4, 21.5, 21.9, 18.6, 17.4, 18.5, 20.3]

SALES_2025 = round(sum(SALES_M2025), 1)   # 227.9 → 用它做所有分母
SALES_2024 = round(sum(SALES_M2024), 1)
CUPS_2025 = 65200.0      # 全年杯数
CUPS_2024 = 60800.0
REPEAT_2025, REPEAT_2024 = 38.5, 35.1

# 每杯均价：由销售额 ÷ 杯数算出，不手填
AVG_2025 = SALES_2025 * 1000 / CUPS_2025
AVG_2024 = SALES_2024 * 1000 / CUPS_2024

# 门店占当月比例（6 家，加起来 = 1）
STORE_W = [0.215, 0.209, 0.155, 0.171, 0.121, 0.129]
assert abs(sum(STORE_W) - 1) < 1e-9

# 渠道：每月杯数占比（dine-in, delivery, pickup），三者相加 = 1
CH_DINE = [0.47,0.36,0.43,0.44,0.45,0.44,0.43,0.42,0.41,0.40,0.39,0.38]
CH_DLV  = [0.20,0.21,0.24,0.25,0.26,0.28,0.29,0.30,0.31,0.32,0.33,0.35]
CH_PICK = [1 - a - b for a, b in zip(CH_DINE, CH_DLV)]

# 品类：占销售额比例，相加 = 1
CAT_W = {"Coffee": 0.703, "Tea": 0.125, "Bakery": 0.092, "Desserts": 0.080}
assert abs(sum(CAT_W.values()) - 1) < 1e-9

# ---------- 计算 ----------
def pct(a, b): return (a - b) / abs(b) * 100

store_sales = {s: round(SALES_2025 * w, 1) for s, w in zip(STORES, STORE_W)}
# 抹平四舍五入误差
diff = round(SALES_2025 - sum(store_sales.values()), 1)
store_sales[STORES[0]] = round(store_sales[STORES[0]] + diff, 1)
assert abs(sum(store_sales.values()) - SALES_2025) < 0.05

# 每月杯数按当月销售额比例分配
scales = [v / SALES_2025 for v in SALES_M2025]
cups_m = [round(CUPS_2025 * x, 0) for x in scales]
cups_m[-1] += CUPS_2025 - sum(cups_m)
assert abs(sum(cups_m) - CUPS_2025) < 1

# 每月按渠道拆三份，用最大余数法凑整到 0.1k，保证每月三份相加正好等于当月杯数
def split3(total, w):
    """把 total 按权重 w 拆成 3 个 0.1k 的整数单位，加起来正好 = total"""
    units = round(total * 10)
    raw = [units * x for x in w]
    base = [int(x) for x in raw]
    rest = units - sum(base)
    order = sorted(range(3), key=lambda i: raw[i] - base[i], reverse=True)
    for i in order[:rest]:
        base[i] += 1
    return [u / 10 for u in base]

dine, dlv, pick = [], [], []
for c, w in zip(cups_m, zip(CH_DINE, CH_DLV, CH_PICK)):
    a, b, d = split3(c / 1000, w)
    dine.append(a); dlv.append(b); pick.append(d)

# 逐月各自取整会累积漂移（每月最多 0.05k），让最后一个月吸收掉，
# 保证「三个渠道加起来 = 全年杯数」这条在图上也算得对
drift = round(CUPS_2025 / 1000 - (sum(dine) + sum(dlv) + sum(pick)), 1)
if drift:
    pick[-1] = round(pick[-1] + drift, 1)

TOTAL_CH = sum(dine) + sum(dlv) + sum(pick)
assert abs(TOTAL_CH - CUPS_2025 / 1000) < 0.05, (TOTAL_CH, CUPS_2025 / 1000)

# 每月三个渠道之和必须等于当月杯数（最后一个月除外，它吸收了全局漂移）
for i, c in enumerate(cups_m[:-1]):
    s = dine[i] + dlv[i] + pick[i]
    assert abs(s - c / 1000) < 0.05, ("month %d" % (i + 1), s, c / 1000)

cat_sales = {k: round(SALES_2025 * w, 1) for k, w in CAT_W.items()}
cdiff = round(SALES_2025 - sum(cat_sales.values()), 1)
cat_sales["Coffee"] = round(cat_sales["Coffee"] + cdiff, 1)

top2 = sum(sorted(store_sales.values(), reverse=True)[:2])
top2_share = top2 / SALES_2025 * 100

# 利润桥
PROFIT_2024 = 28.5
sales_up = round(SALES_2025 - SALES_2024, 1)
wf = [("2024 profit", PROFIT_2024), ("Sales up", sales_up), ("Beans", -4.8),
      ("Rent", -2.1), ("Staff", -3.4), ("Delivery fees", -1.9), ("New menu", 3.2)]
PROFIT_2025 = round(sum(v for _, v in wf), 1)
neg_total = round(sum(v for _, v in wf if v < 0), 1)

# 最好、最差的月份和第一名门店：标题、高亮和摘要都用这几个值
MONTH_FULL = ["January","February","March","April","May","June","July","August","September","October","November","December"]
BEST_M = SALES_M2025.index(max(SALES_M2025))
LOW_M = SALES_M2025.index(min(SALES_M2025))
TOP_STORE = max(store_sales, key=store_sales.get)
assert SALES_M2025.count(max(SALES_M2025)) == 1, "best month must be unique"

# ---------- 校验 ----------
print("SALES_2025 = %.1f   (KPI / monthly / stores / categories 必须一致)" % SALES_2025)
print("  sum monthly  = %.1f" % sum(SALES_M2025))
print("  sum stores   = %.1f" % sum(store_sales.values()))
print("  sum categories = %.1f" % sum(cat_sales.values()))
print("CUPS_2025 = %.0f" % CUPS_2025)
print("  sum dine+dlv+pick = %.1f (= %.1fk)" % ((sum(dine)+sum(dlv)+sum(pick))*1000, sum(dine)+sum(dlv)+sum(pick)))
print("AVG price/cup = %.2f (2025)  %.2f (2024)" % (AVG_2025, AVG_2024))
print("top2 share = %.1f%%" % top2_share)
print("profit 2025 = %.1f, change = %+.1f" % (PROFIT_2025, PROFIT_2025 - PROFIT_2024))

DOC = {
 "title": "2025 coffee shop review",
 "subtitle": "Sales, stores and channels across 6 stores",
 "author": "NeoSun",
 "date": "2026-01-15",
 "lang": "en",
 "summary": [
   "Sales grew %.1f%% to $%.1fk from %.1f%% more cups sold" % (pct(SALES_2025, SALES_2024), SALES_2025, pct(CUPS_2025, CUPS_2024)),
   "Delivery went from %.1fk to %.1fk cups a month over the year" % (dlv[0], dlv[-1]),
   "%s was the best month; %s is the top store" % (MONTH_FULL[BEST_M], TOP_STORE)
 ],
 "notes": [
   "Made-up coffee shop data for 6 stores, 2025 vs 2024",
   "Sales are summed by month, by store and by category; all three add up to $%.1fk" % SALES_2025,
   "Average price per cup is sales divided by cups sold, not average order value",
   "Shares are rounded so they add up to 100%%"
 ],
 "mode": "report",
 "sections": [
  {"kind": "kpi",
   "title": "Sales grew %.1f%%, but the average price per cup fell" % pct(SALES_2025, SALES_2024),
   "subtitle": "2025 vs 2024", "labelB": "vs last year",
   "rows": [
     {"name": "Sales ($)", "a": SALES_2025, "b": SALES_2024, "unit": "k"},
     {"name": "Cups sold", "a": round(CUPS_2025/1000, 1), "b": round(CUPS_2024/1000, 1), "unit": "k"},
     {"name": "Avg price / cup ($)", "a": round(AVG_2025, 2), "b": round(AVG_2024, 2), "unit": ""},
     {"name": "Repeat rate", "a": REPEAT_2025, "b": REPEAT_2024, "unit": "%"}
   ],
   "points": [
     "Cups sold rose %.1f%%, more than sales" % pct(CUPS_2025, CUPS_2024),
     "Average price per cup fell from $%.2f to $%.2f" % (AVG_2024, AVG_2025),
     "Repeat rate up %.1f points" % (REPEAT_2025 - REPEAT_2024)
   ]},

  {"kind": "column", "title": "%s was the best month" % MONTH_FULL[BEST_M],
   "subtitle": "Monthly sales, $ thousands", "highlight": MONTHS[BEST_M],
   "rows": [{"name": m, "a": v} for m, v in zip(MONTHS, SALES_M2025)],
   "points": [
     "$%.1fk in %s, the highest of the year" % (SALES_M2025[BEST_M], MONTH_FULL[BEST_M]),
     "%s was the low point at $%.1fk" % (MONTH_FULL[LOW_M], SALES_M2025[LOW_M]),
     "The 12 months add up to $%.1fk" % SALES_2025
   ]},

  {"kind": "bar", "title": "Tech Park and Riverside lead",
   "subtitle": "2025 sales by store, $ thousands",
   "rows": [{"name": s, "a": v} for s, v in sorted(store_sales.items(), key=lambda x: -x[1])],
   "points": [
     "The top 2 stores bring in %.0f%% of sales" % top2_share,
     "All 6 stores add up to $%.1fk" % SALES_2025
   ]},

  {"kind": "line", "title": "Delivery is catching up with dine-in",
   "subtitle": "Cups per month, thousands",
   "series": ["Dine-in", "Delivery", "Pickup"],
   "rows": [{"name": m, "v": [a, b, c]} for m, a, b, c in zip(MONTHS, dine, dlv, pick)],
   "points": [
     "Delivery cups rose from %.1fk to %.1fk a month" % (dlv[0], dlv[-1]),
     "Dine-in fell from %.0f%% to %.0f%% of cups sold" % (
       dine[0] / (dine[0] + dlv[0] + pick[0]) * 100,
       dine[-1] / (dine[-1] + dlv[-1] + pick[-1]) * 100)
   ]},

  {"kind": "donut", "title": "Coffee is about seven tenths of sales",
   "subtitle": "2025 sales by category", "unit": "k",
   "rows": [{"name": k, "a": v} for k, v in sorted(cat_sales.items(), key=lambda x: -x[1])]},

  {"kind": "waterfall", "title": "Why profit went up",
   "subtitle": "$ thousands", "endLabel": "2025 profit",
   "rows": [{"name": n, "a": v} for n, v in wf],
   "points": [
     "Higher sales added $%.1fk" % sales_up,
     "Beans, rent, staff and delivery fees took away $%.1fk" % abs(neg_total),
     "Profit ended at $%.1fk, up $%.1fk" % (PROFIT_2025, PROFIT_2025 - PROFIT_2024)
   ]}
 ]
}

# ---------- 写进两个示例 ----------
root = pathlib.Path(__file__).resolve().parent.parent
doc_json = json.dumps(DOC, ensure_ascii=False, indent=1)
# 幻灯片用同一份数据，只换 mode 和封面小字；忘了换 mode 会把幻灯片示例变成第二份报告
SLIDES = dict(DOC, mode="slides", kicker="Annual review")

for name, doc in [("report.html", DOC), ("slides.html", SLIDES)]:
    p = root / "examples" / name
    h = p.read_text(encoding="utf-8")
    js = json.dumps(doc, ensure_ascii=False, indent=1)
    if not re.search(r"var DOC = \{.*?\n\};", h, flags=re.S):
        print("!! no DOC found in", name); raise SystemExit(1)
    h2 = re.sub(r"var DOC = \{.*?\n\};", lambda m: "var DOC = " + js + ";", h, count=1, flags=re.S)
    if h2 == h:
        print(name, "DOC unchanged"); continue
    p.write_text(h2, encoding="utf-8")
    print(name, "DOC updated (%d bytes)" % len(js))

# ================= demo.html：图表目录，用同一份数据 =================
# demo 的每张图原来各自手写数字，互相对不上（12 个月加起来比全年多、每日销售额加起来是全年的 10 倍）。
# 这里只改数字和带结论的标题，图的类型、文件名、图片等设置保持手写的样子。
import random

def split_n(total, w):
    """把 total（单位 0.1）按权重 w 拆成 n 份，最大余数法凑整，加起来正好 = total"""
    units = round(total * 10)
    sw = sum(w)
    raw = [units * x / sw for x in w]
    base = [int(x) for x in raw]
    for i in sorted(range(len(w)), key=lambda i: raw[i] - base[i], reverse=True)[:units - sum(base)]:
        base[i] += 1
    return [u / 10 for u in base]

def share(v, tot): return v / tot

# 门店 2024 销售额：按各店增长率倒推，再整体缩放到 2024 全年合计
STORE_GROWTH = {"Tech Park": 0.035, "Riverside": 0.060, "Main St": 0.052, "Airport": 0.028, "Old Town": 0.046, "Campus": 0.090}
raw24 = [store_sales[st] / (1 + STORE_GROWTH[st]) for st in STORES]
store_24 = dict(zip(STORES, split_n(SALES_2024, raw24)))
store_g = {st: store_sales[st] / store_24[st] - 1 for st in STORES}

# 门店目标（手定的输入）和达成率
TARGET = {"Tech Park": 50, "Riverside": 46, "Main St": 34, "Airport": 40, "Old Town": 26, "Campus": 30}
hit = {st: store_sales[st] / TARGET[st] for st in STORES}

# 门店杯数：机场客单高、校园客单低，所以杯数占比和销售额占比不一样；合计 = 全年杯数
PRICE_F = {"Tech Park": 1.0, "Riverside": 0.98, "Main St": 1.0, "Airport": 1.12, "Old Town": 0.97, "Campus": 0.92}
store_cups = dict(zip(STORES, split_n(CUPS_2025 / 1000, [store_sales[st] / PRICE_F[st] for st in STORES])))

# 渠道销售额：每月销售额按当月杯数的渠道占比拆，再按季度加总；每季三份加起来 = 当季销售额
CH = ["Dine-in", "Delivery", "Pickup"]
quarters = []
for q in range(4):
    ms = range(q * 3, q * 3 + 3)
    qsales = round(sum(SALES_M2025[m] for m in ms), 1)
    w = [sum(SALES_M2025[m] * c[m] for m in ms) for c in (CH_DINE, CH_DLV, CH_PICK)]
    quarters.append(split_n(qsales, w))
ch_sales = [round(sum(q[i] for q in quarters), 1) for i in range(3)]
assert abs(sum(ch_sales) - SALES_2025) < 0.05

# 门店 × 渠道：从各店的大致结构出发，迭代缩放到「行 = 门店销售额、列 = 渠道销售额」（IPF）
SEED = {"Tech Park": (.55, .30, .15), "Riverside": (.66, .22, .12), "Main St": (.60, .27, .13),
        "Airport": (.62, .10, .28), "Old Town": (.70, .20, .10), "Campus": (.32, .55, .13)}
M = {st: list(SEED[st]) for st in STORES}
for _ in range(200):
    for st in STORES:
        f = store_sales[st] / sum(M[st]); M[st] = [x * f for x in M[st]]
    for j in range(3):
        f = ch_sales[j] / sum(M[st][j] for st in STORES)
        for st in STORES: M[st][j] *= f
store_ch = {st: split_n(store_sales[st], M[st]) for st in STORES}
for j in range(3):
    assert abs(sum(store_ch[st][j] for st in STORES) - ch_sales[j]) < 0.3, (CH[j], sum(store_ch[st][j] for st in STORES), ch_sales[j])
dlv_share = {st: store_ch[st][1] / store_sales[st] for st in STORES}
DLV_TOP = max(dlv_share, key=dlv_share.get)

# 每日销售额（美元）：星期规律 + 少量波动 + 几个节日，按月缩放，每月加起来正好 = 当月销售额
rng = random.Random(2025)
import datetime
WEEKDAY = [0.90, 0.90, 0.95, 1.00, 1.10, 1.28, 1.17]
SPIKE = {"2025-02-14": 1.45, "2025-05-11": 1.35, "2025-07-04": 0.6, "2025-11-28": 1.5, "2025-12-24": 1.6, "2025-12-25": 0.5, "2025-01-01": 0.7}
daily = []
for m in range(12):
    d0 = datetime.date(2025, m + 1, 1)
    days = [d0 + datetime.timedelta(i) for i in range(31) if (d0 + datetime.timedelta(i)).month == m + 1]
    w = [WEEKDAY[d.weekday()] * (1 + rng.uniform(-0.07, 0.07)) * SPIKE.get(d.isoformat(), 1) for d in days]
    tot = round(SALES_M2025[m] * 1000)
    vals = [int(tot * x / sum(w)) for x in w]
    vals[-1] += tot - sum(vals)
    daily += [(d.isoformat(), v) for d, v in zip(days, vals)]
assert sum(v for _, v in daily) == round(SALES_2025 * 1000)

# 畅销品：每个品类里的单品占比（其余是没上榜的单品），单价是手定的输入，杯数 = 销售额 ÷ 单价
ITEMS = [("Latte", "Coffee", .30, 3.6), ("Coconut latte", "Coffee", .22, 3.9), ("Oat latte", "Coffee", .18, 3.9),
         ("Americano", "Coffee", .15, 3.0), ("Pour-over", "Coffee", .05, 4.6), ("Matcha latte", "Tea", .45, 3.8),
         ("Lemon tea", "Tea", .35, 3.1), ("Croissant", "Bakery", .50, 2.9), ("Bagel", "Bakery", .25, 2.5),
         ("Cheesecake", "Desserts", .45, 4.3)]
item_sales = {n: round(cat_sales[c] * w, 1) for n, c, w, _ in ITEMS}
item_cups = {n: round(item_sales[n] / pr, 1) for n, _, _, pr in ITEMS}
for c in CAT_W:
    assert sum(item_sales[n] for n, cc, _, _ in ITEMS if cc == c) <= cat_sales[c]
assert sum(item_cups.values()) <= CUPS_2025 / 1000, "top items can't sell more cups than the whole year"
TOP_ITEM = max(item_cups, key=item_cups.get)
LOW_ITEM = min(item_cups, key=item_cups.get)

# 送外卖的州（虚构）：按原来的比例，合计 = 全年外送杯数
STATE_W = [("CA", 9.1), ("NY", 7.4), ("TX", 6.8), ("FL", 5.2), ("WA", 4.6), ("IL", 4.1), ("MA", 3.8), ("PA", 3.2), ("NJ", 2.9), ("GA", 2.6),
           ("CO", 2.4), ("OR", 2.2), ("VA", 2.1), ("NC", 2.0), ("MI", 1.8), ("AZ", 1.7), ("OH", 1.5), ("MN", 1.3), ("MD", 1.2), ("UT", 0.9)]
state_v = split_n(round(sum(dlv), 1), [w for _, w in STATE_W])

# 雷达：每项按 6 家店里最好的 = 100 打分
def score(d, st): return round(d[st] / max(d.values()) * 100)
RADAR = [("Sales", store_sales), ("Growth", store_g), ("Cups", store_cups), ("Target hit", hit), ("Delivery share", dlv_share)]
assert max(store_sales, key=store_sales.get) == "Tech Park" and max(store_g, key=store_g.get) == "Campus", "radar title"

by_sales = sorted(STORES, key=lambda st: -store_sales[st])
kpi_rows = DOC["sections"][0]["rows"]
months = lambda vals: [{"name": m, "a": v} for m, v in zip(MONTHS, vals)]
cats = [{"name": k, "a": v} for k, v in sorted(cat_sales.items(), key=lambda x: -x[1])]
line_rows = [{"name": m, "v": [a, b, c]} for m, a, b, c in zip(MONTHS, dine, dlv, pick)]
coffee_pct = round(cat_sales["Coffee"] / SALES_2025 * 100)

demo_p = root / "examples" / "demo.html"
dh = demo_p.read_text(encoding="utf-8")
dm = re.search(r"var DOC = (\{.*?\n\});", dh, re.S)
demo = json.loads(dm.group(1))
C = demo["charts"]
def ch(i, kind):
    assert C[i]["kind"] == kind, (i, C[i]["kind"], kind)
    return C[i]

dash = ch(0, "dashboard")
dash["panels"] = [
    {"kind": "kpi", "labelB": "vs last year", "rows": kpi_rows},
    {"kind": "column", "title": "%s sold the most" % MONTH_FULL[BEST_M], "subtitle": "Monthly sales, $k", "highlight": MONTHS[BEST_M], "rows": months(SALES_M2025)},
    {"kind": "bar", "title": "%s is #1" % TOP_STORE, "subtitle": "Sales by store, $k", "rows": [{"name": st, "a": store_sales[st]} for st in by_sales]},
    {"kind": "line", "title": "Delivery is catching up", "subtitle": "Cups per month, thousands", "series": CH, "rows": line_rows},
    {"kind": "donut", "title": "Coffee is %d%% of sales" % coffee_pct, "subtitle": "Sales by category, $k", "unit": "k", "rows": cats}]
ch(1, "bar")["rows"] = [{"name": st, "a": store_sales[st]} for st in STORES]
c = ch(2, "column"); c["rows"] = months(SALES_M2025); c["highlight"] = MONTHS[BEST_M]
c = ch(3, "line"); c["series"] = CH; c["rows"] = line_rows
ch(4, "donut")["rows"] = cats
c = ch(5, "stacked"); c["series"] = CH; c["rows"] = [{"name": "Q%d" % (i + 1), "v": q} for i, q in enumerate(quarters)]
ch(6, "waterfall")["rows"] = [{"name": n, "a": v} for n, v in wf]
ch(7, "kpi")["rows"] = [kpi_rows[0], kpi_rows[1], kpi_rows[2], {"name": "Members", "a": 1.86, "b": 1.42, "unit": "k"},
                        kpi_rows[3], {"name": "Stores", "a": 6, "b": 6, "unit": ""}]
ch(8, "dumbbell")["rows"] = [{"name": st, "a": store_24[st], "b": store_sales[st]} for st in STORES]
ch(9, "waffle")["rows"] = cats
ch(10, "bullet")["rows"] = [{"name": st, "a": store_sales[st], "b": TARGET[st]} for st in STORES]
for i, k in ((11, "calendar"), (12, "calendarMonths")):
    ch(i, k)["rows"] = [{"name": d, "a": v} for d, v in daily]
c = ch(13, "bar"); c["title"] = "%s relies most on delivery" % DLV_TOP
c["series"] = ["Delivery", "Dine-in", "Pickup"]
c["rows"] = [{"name": st, "v": [store_ch[st][1], store_ch[st][0], store_ch[st][2]]} for st in STORES]
c = ch(14, "imageCards"); old = {r["name"]: r for r in c["rows"]}
c["rows"] = [dict(old[n], sub=cat, a=item_sales[n]) for n, cat, _, _ in sorted(ITEMS, key=lambda x: -item_sales[x[0]])]
c = ch(15, "tileMap"); c["title"] = "Most delivery goes to the coasts"
c["subtitle"] = "2025 delivery cups by state, thousands (made-up data)"
c["rows"] = [{"name": n, "a": v} for (n, _), v in zip(STATE_W, state_v)]
c = ch(16, "scatter"); c["title"] = "%s sells most, %s least" % (TOP_ITEM, LOW_ITEM.lower()); c["highlight"] = [TOP_ITEM]
c["rows"] = [{"name": n, "a": pr, "b": item_cups[n]} for n, _, _, pr in ITEMS]
ch(17, "table")["rows"] = [{"name": st, "v": [store_sales[st], round(store_g[st], 4), store_cups[st], round(hit[st], 4)]} for st in by_sales]
c = ch(18, "radar"); c["rows"] = [{"name": n, "v": [score(d, "Tech Park"), score(d, "Campus")]} for n, d in RADAR]

djs = json.dumps(demo, ensure_ascii=False, indent=1)
dh2 = dh[:dm.start(1)] + djs + dh[dm.end(1):]
if dh2 == dh:
    print("demo.html DOC unchanged")
else:
    demo_p.write_text(dh2, encoding="utf-8")
    print("demo.html DOC updated (%d bytes)" % len(djs))
