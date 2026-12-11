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
   "Shares are rounded so they add up to 100%"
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

root = pathlib.Path(__file__).resolve().parent.parent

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

# ================= 中文版：同一份数据，中文名称和单位 =================
# 金额合计用「万元」，数字和英文版的 $k 相同；每杯均价、单价、每日销售额用「元」，是英文版的 10 倍；
# 杯数用「千杯」（KPI 用「万杯」）。英文版以前就是从中文直接翻过去、没换单位，才出现 $34.8 客单价、$15–32 一杯。
import copy

STORE_ZH = {"Tech Park": "高新园店", "Riverside": "滨江店", "Main St": "人民路店", "Airport": "机场店", "Old Town": "老城店", "Campus": "大学城店"}
MONTH_ZH = ["%d月" % (i + 1) for i in range(12)]
CH_ZH = {"Dine-in": "堂食", "Delivery": "外卖", "Pickup": "自提"}
CAT_ZH = {"Coffee": "咖啡", "Tea": "茶饮", "Bakery": "烘焙", "Desserts": "甜点"}
ITEM_ZH = {"Latte": "拿铁", "Coconut latte": "生椰拿铁", "Oat latte": "燕麦拿铁", "Americano": "美式", "Pour-over": "手冲",
           "Matcha latte": "抹茶拿铁", "Lemon tea": "柠檬茶", "Croissant": "可颂", "Bagel": "贝果", "Cheesecake": "芝士蛋糕"}
WF_ZH = {"2024 profit": "2024 利润", "Sales up": "销售额增加", "Beans": "原料涨价", "Rent": "房租", "Staff": "人工",
         "Delivery fees": "外卖抽成", "New menu": "新品"}
QUARTER_ZH = ["一季度", "二季度", "三季度", "四季度"]
PROV_W = [("广东", 8.2), ("浙江", 6.9), ("江苏", 6.5), ("上海", 5.8), ("北京", 5.1), ("山东", 4.0), ("四川", 3.6), ("福建", 3.2), ("湖北", 2.9), ("河南", 2.7),
          ("湖南", 2.4), ("安徽", 2.1), ("河北", 1.9), ("陕西", 1.7), ("重庆", 1.6), ("天津", 1.3), ("辽宁", 1.2), ("江西", 1.1), ("云南", 0.9), ("广西", 0.9)]
mz = lambda vals: [{"name": m, "a": v} for m, v in zip(MONTH_ZH, vals)]
cats_zh = [{"name": CAT_ZH[k], "a": v} for k, v in sorted(cat_sales.items(), key=lambda x: -x[1])]
line_zh = [{"name": m, "v": [a, b, c]} for m, a, b, c in zip(MONTH_ZH, dine, dlv, pick)]
CHS_ZH = [CH_ZH[c] for c in CH]
AVG_ZH_25, AVG_ZH_24 = round(AVG_2025 * 10, 1), round(AVG_2024 * 10, 1)
kpi_zh = [{"name": "销售额", "a": SALES_2025, "b": SALES_2024, "unit": "万元"},
          {"name": "杯数", "a": round(CUPS_2025 / 10000, 2), "b": round(CUPS_2024 / 10000, 2), "unit": "万杯"},
          {"name": "每杯均价", "a": AVG_ZH_25, "b": AVG_ZH_24, "unit": "元"},
          {"name": "复购率", "a": REPEAT_2025, "b": REPEAT_2024, "unit": "%"}]
top2_st = sorted(STORES, key=lambda st: -store_sales[st])[:2]
BEST_ZH, LOW_ZH = BEST_M + 1, LOW_M + 1

DOC_ZH = {
 "title": "2025 年咖啡店经营复盘",
 "subtitle": "6 家门店的销售额、门店和渠道",
 "author": "NeoSun",
 "date": "2026-01-15",
 "lang": "zh",
 "summary": [
   "销售额增长 %.1f%%，到 %.1f 万元，杯数多卖了 %.1f%%" % (pct(SALES_2025, SALES_2024), SALES_2025, pct(CUPS_2025, CUPS_2024)),
   "外卖每月杯数从 %.1f 千涨到 %.1f 千" % (dlv[0], dlv[-1]),
   "%d 月卖得最好，%s是第一名" % (BEST_ZH, STORE_ZH[TOP_STORE])
 ],
 "notes": [
   "虚构的咖啡店数据，6 家门店，2025 年和 2024 年比",
   "销售额按月、按门店、按品类分别加总，三种加法都是 %.1f 万元" % SALES_2025,
   "每杯均价 = 销售额 ÷ 杯数，不是客单价（数据里没有订单数）",
   "占比四舍五入后加起来是 100%"
 ],
 "mode": "report",
 "sections": [
  {"kind": "kpi", "title": "销售额增长 %.1f%%，每杯均价却降了" % pct(SALES_2025, SALES_2024),
   "subtitle": "2025 年和 2024 年比", "labelB": "较去年", "rows": kpi_zh,
   "points": [
     "杯数多卖了 %.1f%%，比销售额涨得多" % pct(CUPS_2025, CUPS_2024),
     "每杯均价从 %.1f 元降到 %.1f 元" % (AVG_ZH_24, AVG_ZH_25),
     "复购率提高 %.1f 个百分点" % (REPEAT_2025 - REPEAT_2024)
   ]},
  {"kind": "column", "title": "%d 月卖得最好" % BEST_ZH,
   "subtitle": "每月销售额，万元", "highlight": MONTH_ZH[BEST_M], "rows": mz(SALES_M2025),
   "points": [
     "%d 月 %.1f 万元，全年最高" % (BEST_ZH, SALES_M2025[BEST_M]),
     "%d 月最低，%.1f 万元" % (LOW_ZH, SALES_M2025[LOW_M]),
     "12 个月加起来是 %.1f 万元" % SALES_2025
   ]},
  {"kind": "bar", "title": "%s和%s领先" % (STORE_ZH[top2_st[0]], STORE_ZH[top2_st[1]]),
   "subtitle": "2025 年各门店销售额，万元",
   "rows": [{"name": STORE_ZH[s], "a": v} for s, v in sorted(store_sales.items(), key=lambda x: -x[1])],
   "points": [
     "前两家店占了 %.0f%% 的销售额" % top2_share,
     "6 家店加起来是 %.1f 万元" % SALES_2025
   ]},
  {"kind": "line", "title": "外卖正在追上堂食",
   "subtitle": "每月杯数，千杯", "series": CHS_ZH, "rows": line_zh,
   "points": [
     "外卖每月杯数从 %.1f 千涨到 %.1f 千" % (dlv[0], dlv[-1]),
     "堂食占杯数的比例从 %.0f%% 降到 %.0f%%" % (
       dine[0] / (dine[0] + dlv[0] + pick[0]) * 100,
       dine[-1] / (dine[-1] + dlv[-1] + pick[-1]) * 100)
   ]},
  {"kind": "donut", "title": "咖啡占了大约七成销售额",
   "subtitle": "2025 年各品类销售额", "unit": "万", "rows": cats_zh},
  {"kind": "waterfall", "title": "利润为什么涨了",
   "subtitle": "万元", "endLabel": "2025 利润",
   "rows": [{"name": WF_ZH[n], "a": v} for n, v in wf],
   "points": [
     "销售额增加带来 %.1f 万元" % sales_up,
     "原料、房租、人工和外卖抽成一共花掉 %.1f 万元" % abs(neg_total),
     "利润最后是 %.1f 万元，多了 %.1f 万元" % (PROFIT_2025, PROFIT_2025 - PROFIT_2024)
   ]}
 ]
}
assert 0.65 < cat_sales["Coffee"] / SALES_2025 < 0.75, "「大约七成」/ about seven tenths"
SLIDES_ZH = dict(DOC_ZH, mode="slides", kicker="年度复盘")

# 中文图表目录：在英文版 demo 上换名称、单位和标题
dz = copy.deepcopy(demo)
dz["title"] = "示例图表"
dz["lang"] = "zh"
Z = dz["charts"]
def zc(i, kind, title, subtitle, **kw):
    c = Z[i]; assert c["kind"] == kind, (i, c["kind"])
    c["title"], c["subtitle"] = title, subtitle
    c.update(kw)
    return c
by_sales_zh = [{"name": STORE_ZH[st], "a": store_sales[st]} for st in by_sales]
c = zc(0, "dashboard", "2025 年咖啡店经营看板", "6 家门店 · 数据截至 2025-12-31", lang="zh")
c["panels"] = [
    {"kind": "kpi", "labelB": "较去年", "rows": kpi_zh},
    {"kind": "column", "title": "%d 月卖得最多" % BEST_ZH, "subtitle": "每月销售额，万元", "highlight": MONTH_ZH[BEST_M], "rows": mz(SALES_M2025)},
    {"kind": "bar", "title": "%s第一" % STORE_ZH[TOP_STORE], "subtitle": "各门店销售额，万元", "rows": by_sales_zh},
    {"kind": "line", "title": "外卖快追上堂食了", "subtitle": "每月杯数，千杯", "series": CHS_ZH, "rows": line_zh},
    {"kind": "donut", "title": "咖啡占 %d%%" % coffee_pct, "subtitle": "各品类销售额，万元", "unit": "万", "rows": cats_zh}]
zc(1, "bar", "6 家店谁卖得最多", "2025 年销售额，万元", rows=[{"name": STORE_ZH[st], "a": store_sales[st]} for st in STORES])
zc(2, "column", "2025 年每月销售额", "万元", rows=mz(SALES_M2025), highlight=MONTH_ZH[BEST_M])
zc(3, "line", "外卖快追上堂食了", "2025 年每月杯数，千杯", series=CHS_ZH, rows=line_zh)
zc(4, "donut", "2025 年销售额构成", "按品类，万元", unit="万", rows=cats_zh)
zc(5, "stacked", "每季度销售额，按渠道", "万元", series=CHS_ZH, rows=[{"name": QUARTER_ZH[i], "v": q} for i, q in enumerate(quarters)])
zc(6, "waterfall", "今年利润为什么多了", "万元", endLabel="2025 利润", rows=[{"name": WF_ZH[n], "a": v} for n, v in wf])
zc(7, "kpi", "2025 年经营概况", "和 2024 年比", labelB="较去年",
   rows=kpi_zh[:3] + [{"name": "会员数", "a": 1.86, "b": 1.42, "unit": "千人"}, kpi_zh[3], {"name": "门店数", "a": 6, "b": 6, "unit": "家"}])
zc(8, "dumbbell", "各门店销售额：2024 vs 2025", "万元", labelA="2024", labelB="2025",
   rows=[{"name": STORE_ZH[st], "a": store_24[st], "b": store_sales[st]} for st in STORES])
zc(9, "waffle", "2025 年销售额构成", "按品类，1 格 = 1%", unit="万", rows=cats_zh)
zc(10, "bullet", "2025 年各门店目标完成情况", "万元", rows=[{"name": STORE_ZH[st], "a": store_sales[st], "b": TARGET[st]} for st in STORES])
zc(11, "calendar", "2025 年每天的销售额", "颜色越深，那天卖得越多", rows=[{"name": d, "a": v * 10} for d, v in daily])
zc(12, "calendarMonths", "按月看每天的销售额", "黑框是全年卖得最多的一天", rows=[{"name": d, "a": v * 10} for d, v in daily])
zc(13, "bar", "%s最靠外卖" % STORE_ZH[DLV_TOP], "2025 年各渠道销售额占比", series=["外卖", "堂食", "自提"],
   rows=[{"name": STORE_ZH[st], "v": [store_ch[st][1], store_ch[st][0], store_ch[st][2]]} for st in STORES])
c = zc(14, "imageCards", "2025 年哪款卖得最好", "销售额，万元", unit="万", labelB="较去年")
c["rows"] = [dict(r, name=ITEM_ZH[r["name"]], sub=CAT_ZH[r["sub"]]) for r in c["rows"]]
prov_v = split_n(round(sum(dlv), 1), [w for _, w in PROV_W])
zc(15, "tileMap", "外卖主要送到东南沿海", "2025 年各省外卖杯数，千杯（虚构数据）", unit="千",
   rows=[{"name": n, "a": v} for (n, _), v in zip(PROV_W, prov_v)])
zc(16, "scatter", "%s卖得最多，%s最少" % (ITEM_ZH[TOP_ITEM], ITEM_ZH[LOW_ITEM]), "2025 年每款产品的单价和杯数",
   labelA="单价（元）", labelB="杯数（千杯）", highlight=[ITEM_ZH[TOP_ITEM]],
   rows=[{"name": ITEM_ZH[n], "a": round(pr * 10), "b": item_cups[n]} for n, _, _, pr in ITEMS])
zc(17, "table", "6 家店 2025 年成绩单", "销售额和杯数按 2025 全年算", columns=["销售额", "同比", "杯数", "目标完成率"],
   units=["万", "", "千杯", ""], rows=[dict(r, name=STORE_ZH[r["name"]]) for r in Z[17]["rows"]])
zc(18, "radar", "高新园量大，大学城涨得快", "每项按 6 家店里最好的那家算 100 分", series=["高新园店", "大学城店"],
   rows=[dict(r, name=n) for r, n in zip(Z[18]["rows"], ["销售额", "同比增长", "杯数", "目标完成率", "外卖占比"])])

# 中文版里不该再有英文单词（图片、文件名、字段名除外）
def leftover(doc):
    out, SKIP = [], ("img", "file", "kind", "mode", "lang", "author", "stack", "formats")
    def walk(o, key=""):
        if isinstance(o, dict):
            for k, v in o.items():
                if k not in SKIP: walk(v, k)
        elif isinstance(o, list):
            for v in o: walk(v, key)
        elif isinstance(o, str) and re.search(r"[A-Za-z]{3,}", o):
            out.append((key, o[:40]))
    walk(doc)
    return out
for nm, doc in (("report/slides", DOC_ZH), ("demo", dz)):
    lo = leftover(doc)
    assert not lo, (nm, lo[:5])

tpl = (root / "skills/data-report/template.html").read_text(encoding="utf-8")
def put(name, title, doc):
    """写一个示例：已有文件就只换 DOC；没有就从模板生成（只换 <title> 和 DOC 那一行）"""
    p = root / "examples" / name
    js = json.dumps(doc, ensure_ascii=False, indent=1)
    if p.exists():
        h = p.read_text(encoding="utf-8")
        m = re.search(r"var DOC = (\{.*?\n\});", h, re.S)
        h2 = h[:m.start(1)] + js + h[m.end(1):]
    else:
        h = ""
        t = re.search(r"<title>(.*?)</title>", tpl, re.S).group(1)
        h2 = tpl.replace("<title>" + t + "</title>", "<title>" + title + "</title>", 1).replace("var DOC = {};", "var DOC = " + js + ";", 1)
    if h2 == h:
        print(name, "DOC unchanged"); return
    p.write_text(h2, encoding="utf-8")
    print(name, "DOC updated (%d bytes)" % len(js))

# ================= 报告和幻灯片：一节几张图 =================
# 日常的报告一页常有好几张图：一节先写结论，再用两三张图从不同角度支撑它。
WEEKDAY_EN = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
WEEKDAY_FULL = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
WEEKDAY_ZH = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
by_wd = [[] for _ in range(7)]
for d, v in daily:
    by_wd[datetime.date.fromisoformat(d).weekday()].append(v)
wd_avg = [round(sum(x) / len(x)) for x in by_wd]          # 每个星期几的平均日销售额（美元）
BUSY = wd_avg.index(max(wd_avg))
ch_cups = split_n(round(sum(dine) + sum(dlv) + sum(pick), 1), [sum(dine), sum(dlv), sum(pick)])   # 全年各渠道杯数（千杯）
missed = sum(1 for st in STORES if hit[st] < 1)
GROW = max(store_g, key=store_g.get)
top_items = sorted(ITEMS, key=lambda x: -item_sales[x[0]])
items_share = sum(item_sales.values()) / SALES_2025 * 100
dlv_top_pct = dlv_share[DLV_TOP] * 100
assert abs(sum(ch_cups) - CUPS_2025 / 1000) < 0.05

# 报告里每张图自己带一句结论（note），写在图的标题下面；KPI 的结论写进对应的卡片。一节不再另列一串要点。
# 幻灯片用同一份数据：没有 points 的一页，把这页上几张图的 note 当要点。
BUSY_DAY = max(daily, key=lambda x: x[1])
DINE_SH = (dine[0] / (dine[0] + dlv[0] + pick[0]) * 100, dine[-1] / (dine[-1] + dlv[-1] + pick[-1]) * 100)

# 几句不带数字的结论，数据变了也要成立
assert ch_cups[0] == max(ch_cups), "donut note: dine-in is no longer the largest channel"
assert sum(r["a"] for r in cats[1:]) / SALES_2025 < 0.3, "donut note: other categories are no longer under 30%"

NEW_MENU = dict(wf)["New menu"]

# 利润桥只有一张图：报告里结论写成一段话，和图左右并排；幻灯片还是要点
def wf_as_text(sec, text):
    sec = {k: v for k, v in sec.items() if k != "points"}
    sec["text"] = text
    return sec

def kpi_with_notes(sec, notes):
    sec = {k: v for k, v in sec.items() if k != "points"}
    sec["rows"] = [dict(r, note=n) for r, n in zip(sec["rows"], notes)]
    return sec

def sections_en():
    kpi, wf = DOC["sections"][0], DOC["sections"][-1]
    bd = datetime.date.fromisoformat(BUSY_DAY[0])
    return [kpi_with_notes(kpi, [
        "$%.1fk more than in 2024" % (SALES_2025 - SALES_2024),
        "Rose faster than sales",
        "Down from $%.2f to $%.2f" % (AVG_2024, AVG_2025),
        "Up %.1f points" % (REPEAT_2025 - REPEAT_2024)]),
     {"title": "%s was the best month" % MONTH_FULL[BEST_M], "subtitle": "Sales in 2025",
      "charts": [
        {"kind": "column", "title": "Monthly sales", "subtitle": "$ thousands", "highlight": MONTHS[BEST_M], "rows": months(SALES_M2025), "size": "l",
         "note": "$%.1fk in %s, the highest of the year; %s was the low point at $%.1fk. The 12 months add up to $%.1fk." % (SALES_M2025[BEST_M], MONTH_FULL[BEST_M], MONTH_FULL[LOW_M], SALES_M2025[LOW_M], SALES_2025)},
        {"kind": "column", "title": "An average day", "subtitle": "Sales by weekday, $", "highlight": WEEKDAY_EN[BUSY],
         "rows": [{"name": w, "a": v} for w, v in zip(WEEKDAY_EN, wd_avg)], "size": "s",
         "note": "%ss are the busiest, at $%d a day." % (WEEKDAY_FULL[BUSY], wd_avg[BUSY])},
        {"kind": "calendar", "title": "Every day of 2025", "subtitle": "Darker means a busier day", "rows": [{"name": d, "a": v} for d, v in daily],
         "note": "The busiest single day was %s %d, at $%s." % (MONTH_FULL[bd.month - 1], bd.day, format(BUSY_DAY[1], ","))}]},
     {"title": "%s and %s lead" % (top2_st[0], top2_st[1]), "subtitle": "Sales by store, 2025",
      "charts": [
        {"kind": "bar", "title": "Sales by store", "subtitle": "$ thousands", "rows": [{"name": st, "a": store_sales[st]} for st in by_sales], "size": "s",
         "note": "The top 2 stores bring in %.0f%% of sales." % top2_share},
        {"kind": "bullet", "title": "Against target", "subtitle": "$ thousands", "rows": [{"name": st, "a": store_sales[st], "b": TARGET[st]} for st in STORES], "size": "s",
         "note": "%d of the 6 stores missed their target." % missed},
        {"kind": "dumbbell", "title": "2024 and 2025", "subtitle": "$ thousands", "labelA": "2024", "labelB": "2025",
         "rows": [{"name": st, "a": store_24[st], "b": store_sales[st]} for st in STORES], "size": "s",
         "note": "%s grew fastest, up %.1f%% on 2024." % (GROW, store_g[GROW] * 100)}]},
     {"title": "Delivery is catching up with dine-in", "subtitle": "Cups and sales by channel",
      "charts": [
        {"kind": "line", "title": "Cups per month", "subtitle": "Thousands", "series": CH, "rows": line_rows, "size": "l",
         "note": "Delivery rose from %.1fk to %.1fk cups a month; dine-in's share of cups fell from %.0f%% to %.0f%%." % (dlv[0], dlv[-1], DINE_SH[0], DINE_SH[1])},
        {"kind": "donut", "title": "Cups by channel, 2025", "subtitle": "Thousands", "unit": "k", "rows": [{"name": c, "a": v} for c, v in zip(CH, ch_cups)], "size": "s",
         "note": "Over the year, dine-in is still the largest channel."},
        {"kind": "bar", "stack": "percent", "title": "Channel mix by store", "subtitle": "Share of each store's sales", "series": ["Delivery", "Dine-in", "Pickup"],
         "rows": [{"name": st, "v": [store_ch[st][1], store_ch[st][0], store_ch[st][2]]} for st in STORES],
         "note": "%s relies most on delivery: %.0f%% of its sales." % (DLV_TOP, dlv_top_pct)}]},
     {"title": "Coffee is about seven tenths of sales", "subtitle": "Sales by category and item, 2025",
      "charts": [
        {"kind": "donut", "title": "Sales by category", "subtitle": "$ thousands", "unit": "k", "rows": cats, "size": "s",
         "note": "Tea, bakery and desserts together are under a third."},
        {"kind": "bar", "title": "Best sellers", "subtitle": "$ thousands", "rows": [{"name": n, "a": item_sales[n]} for n, _, _, _ in top_items], "size": "l",
         "note": "The 10 best sellers bring in %.0f%% of sales; %s alone sells $%.1fk." % (items_share, top_items[0][0], item_sales[top_items[0][0]])}]},
     wf_as_text(wf, "Higher sales added $%.1fk, but beans, rent, staff and delivery fees took away $%.1fk. The new menu brought in $%.1fk, so profit ended at $%.1fk, up $%.1fk on 2024." % (sales_up, abs(neg_total), NEW_MENU, PROFIT_2025, PROFIT_2025 - PROFIT_2024))]

def sections_zh():
    kpi, wf = DOC_ZH["sections"][0], DOC_ZH["sections"][-1]
    bd = datetime.date.fromisoformat(BUSY_DAY[0])
    return [kpi_with_notes(kpi, [
        "比 2024 年多 %.1f 万元" % (SALES_2025 - SALES_2024),
        "比销售额涨得多",
        "从 %.1f 元降到 %.1f 元" % (AVG_ZH_24, AVG_ZH_25),
        "提高 %.1f 个百分点" % (REPEAT_2025 - REPEAT_2024)]),
     {"title": "%d 月卖得最好" % BEST_ZH, "subtitle": "2025 年的销售额",
      "charts": [
        {"kind": "column", "title": "每月销售额", "subtitle": "万元", "highlight": MONTH_ZH[BEST_M], "rows": mz(SALES_M2025), "size": "l",
         "note": "%d 月 %.1f 万元，全年最高；%d 月最低，%.1f 万元。12 个月加起来 %.1f 万元。" % (BEST_ZH, SALES_M2025[BEST_M], LOW_ZH, SALES_M2025[LOW_M], SALES_2025)},
        {"kind": "column", "title": "平均一天", "subtitle": "按星期几，元", "highlight": WEEKDAY_ZH[BUSY],
         "rows": [{"name": w, "a": v * 10} for w, v in zip(WEEKDAY_ZH, wd_avg)], "size": "s",
         "note": "%s生意最好，平均一天 %d 元。" % (WEEKDAY_ZH[BUSY], wd_avg[BUSY] * 10)},
        {"kind": "calendar", "title": "2025 年的每一天", "subtitle": "颜色越深，那天卖得越多", "rows": [{"name": d, "a": v * 10} for d, v in daily],
         "note": "全年卖得最多的一天是 %d 月 %d 日，%s 元。" % (bd.month, bd.day, format(BUSY_DAY[1] * 10, ","))}]},
     {"title": "%s和%s领先" % (STORE_ZH[top2_st[0]], STORE_ZH[top2_st[1]]), "subtitle": "2025 年各门店的销售额",
      "charts": [
        {"kind": "bar", "title": "各门店销售额", "subtitle": "万元", "rows": by_sales_zh, "size": "s",
         "note": "前两家店占了 %.0f%% 的销售额。" % top2_share},
        {"kind": "bullet", "title": "和目标比", "subtitle": "万元", "rows": [{"name": STORE_ZH[st], "a": store_sales[st], "b": TARGET[st]} for st in STORES], "size": "s",
         "note": "6 家店里有 %d 家没完成目标。" % missed},
        {"kind": "dumbbell", "title": "2024 年和 2025 年", "subtitle": "万元", "labelA": "2024", "labelB": "2025",
         "rows": [{"name": STORE_ZH[st], "a": store_24[st], "b": store_sales[st]} for st in STORES], "size": "s",
         "note": "%s涨得最快，比 2024 年多了 %.1f%%。" % (STORE_ZH[GROW], store_g[GROW] * 100)}]},
     {"title": "外卖正在追上堂食", "subtitle": "各渠道的杯数和销售额",
      "charts": [
        {"kind": "line", "title": "每月杯数", "subtitle": "千杯", "series": CHS_ZH, "rows": line_zh, "size": "l",
         "note": "外卖每月杯数从 %.1f 千涨到 %.1f 千；堂食占杯数的比例从 %.0f%% 降到 %.0f%%。" % (dlv[0], dlv[-1], DINE_SH[0], DINE_SH[1])},
        {"kind": "donut", "title": "2025 年各渠道杯数", "subtitle": "千杯", "unit": "千", "rows": [{"name": CH_ZH[c], "a": v} for c, v in zip(CH, ch_cups)], "size": "s",
         "note": "全年看，堂食还是最大的渠道。"},
        {"kind": "bar", "stack": "percent", "title": "各门店的渠道结构", "subtitle": "占各店销售额的比例", "series": ["外卖", "堂食", "自提"],
         "rows": [{"name": STORE_ZH[st], "v": [store_ch[st][1], store_ch[st][0], store_ch[st][2]]} for st in STORES],
         "note": "%s最靠外卖：外卖占它销售额的 %.0f%%。" % (STORE_ZH[DLV_TOP], dlv_top_pct)}]},
     {"title": "咖啡占了大约七成销售额", "subtitle": "2025 年各品类和单品的销售额",
      "charts": [
        {"kind": "donut", "title": "各品类销售额", "subtitle": "万元", "unit": "万", "rows": cats_zh, "size": "s",
         "note": "茶饮、烘焙、甜点加起来不到三成。"},
        {"kind": "bar", "title": "畅销单品", "subtitle": "万元", "rows": [{"name": ITEM_ZH[n], "a": item_sales[n]} for n, _, _, _ in top_items], "size": "l",
         "note": "卖得最好的 10 款占了 %.0f%% 的销售额；光%s一款就卖了 %.1f 万元。" % (items_share, ITEM_ZH[top_items[0][0]], item_sales[top_items[0][0]])}]},
     wf_as_text(wf, "销售额增加带来 %.1f 万元，原料、房租、人工和外卖抽成一共花掉 %.1f 万元；新品又多赚了 %.1f 万元，利润最后是 %.1f 万元，比 2024 年多了 %.1f 万元。" % (sales_up, abs(neg_total), NEW_MENU, PROFIT_2025, PROFIT_2025 - PROFIT_2024))]

# 幻灯片一页放两三张：从报告的每一节里挑；日历热力图太宽，只在报告里
def slide_sections(secs):
    keep = {1: [0, 1], 2: [0, 1, 2], 3: [0, 2], 4: [0, 1]}   # 正文提到的数字，这一页上要有图能看到
    out = []
    for i, sec in enumerate(secs):
        if i in keep:
            sec = dict(sec, charts=[sec["charts"][j] for j in keep[i]])
        out.append(sec)
    return out

WF_EN, WF_ZH = DOC["sections"][-1], DOC_ZH["sections"][-1]
DOC["sections"] = sections_en()
DOC["notes"].insert(2, "An average day is the year's daily sales averaged for each weekday")
DOC_ZH["sections"] = sections_zh()
DOC_ZH["notes"].insert(2, "“平均一天”是把全年每天的销售额按星期几分别取平均")
SLIDES = dict(DOC, mode="slides", kicker="Annual review", sections=slide_sections(DOC["sections"][:-1] + [WF_EN]))
SLIDES_ZH = dict(DOC_ZH, mode="slides", kicker="年度复盘", sections=slide_sections(DOC_ZH["sections"][:-1] + [WF_ZH]))
for nm, doc in (("report/slides zh", DOC_ZH),):
    lo = leftover(doc)
    assert not lo, (nm, lo[:5])

put("report.html", "AI Data Report Skill · report example", DOC)
put("slides.html", "AI Data Report Skill · slides example", SLIDES)
put("report.zh-CN.html", "AI Data Report Skill · 报告示例", DOC_ZH)
put("slides.zh-CN.html", "AI Data Report Skill · 幻灯片示例", SLIDES_ZH)
put("demo.zh-CN.html", "AI Data Report Skill · 图表和看板示例", dz)
