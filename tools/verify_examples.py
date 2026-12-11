# -*- coding: utf-8 -*-
"""校验示例：图里的数据、正文里写的数字、KPI 三者是否自洽。
   直接读 DOC，不硬编码任何期望值。英文示例和中文示例（*.zh-CN.html）都查，
   中英两版的数据也必须一样（只允许约定好的单位换算）。"""
import re, json, pathlib

root = pathlib.Path(__file__).resolve().parent.parent / "examples"
ok = True

def fail(msg):
    global ok
    ok = False
    print("   FAIL " + msg)

def load(name):
    h = (root / name).read_text(encoding="utf-8")
    return json.loads(re.search(r"var DOC = (\{.*?\n\});", h, re.S).group(1))

# 语言相关的说法。金额：英文 $k、中文万元，数字相同；每日销售额英文是美元、中文是元（×10）；
# 杯数：KPI 英文 k、中文万杯，图里都是千杯
WORDS = {
    "en": dict(sales="sales", cups="cups", avg=("price", "avg"), ticket="ticket", money=1000, daily=1000,
               cups_k=lambda r: r["a"], top2="top 2", share=("of cups", "share"),
               end=r"ended at \$([\d.]+)k", up=r"up \$([\d.]+)k",
               red=["driven by", "because", "due to", "caused", "significant", "sharply", "dramatically"]),
    "zh": dict(sales="销售额", cups="杯数", avg=("均价",), ticket="客单价", money=10000, daily=10000,
               cups_k=lambda r: r["a"] * 10 if r.get("unit") == "万杯" else r["a"], top2="前两家", share=("比例", "占比"),
               end=r"利润最后是 ([\d.]+) 万元", up=r"多了 ([\d.]+) 万元",
               red=["因为", "由于", "导致", "显著", "大幅", "急剧"]),
}

def kpi_rows(kpi, W):
    sales = next(r for r in kpi["rows"] if W["sales"] in r["name"].lower())
    cups = next(r for r in kpi["rows"] if W["cups"] in r["name"].lower())
    avg = next((r for r in kpi["rows"] if any(w in r["name"].lower() for w in W["avg"])), None)
    return sales, W["cups_k"](cups), avg

def check_avg(label, avg, sales, cups_k, W):
    derived = sales * W["money"] / (cups_k * 1000)
    if abs(avg["a"] - derived) > derived * 0.006:
        fail("%s 每杯均价 %.2f ≠ 销售额÷杯数 %.2f" % (label, avg["a"], derived))
    else:
        print("   OK %s 每杯均价 %.2f = 销售额÷杯数" % (label, avg["a"]))

# 一节可以有几张图（charts: [...]）：核对时摊平成一张张图
def flat(secs):
    out = []
    for s in secs:
        out += s["charts"] if s.get("charts") else [s]
    return out

# 按行的名字认出「月度 / 门店 / 品类 / 渠道」这几组图，它们的合计必须对得上 KPI
MONTHS = {"Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"} | {"%d月" % i for i in range(1, 13)}
STORES = {"Tech Park", "Riverside", "Main St", "Airport", "Old Town", "Campus", "高新园店", "滨江店", "人民路店", "机场店", "老城店", "大学城店"}
CATS = {"Coffee", "Tea", "Bakery", "Desserts", "咖啡", "茶饮", "烘焙", "甜点"}
CHANNELS = {"Dine-in", "Delivery", "Pickup", "堂食", "外卖", "自提"}
def names(c): return {r["name"] for r in c.get("rows") or []}
def find(charts, kind, group):
    return next((c for c in charts if c["kind"] == kind and c.get("rows") and "a" in c["rows"][0] and names(c) <= group), None)

def check(name):
    print("\n" + "=" * 66)
    print(name)
    print("=" * 66)
    d = load(name)
    W = WORDS[d.get("lang", "en")]
    secs = d["sections"]
    charts = flat(secs)

    kpi = next((s for s in charts if s["kind"] == "kpi"), None)
    col = find(charts, "column", MONTHS)
    bar = find(charts, "bar", STORES)
    line = next((s for s in charts if s["kind"] == "line"), None)
    don = find(charts, "donut", CATS)
    wf = next((s for s in charts if s["kind"] == "waterfall"), None)
    don_ch = find(charts, "donut", CHANNELS)

    # 1. 销售额：KPI / 月度 / 门店 / 品类 必须一致
    sales, cups_kpi, avg = kpi_rows(kpi, W)
    sales_kpi = sales["a"]
    groups = {
        "monthly": sum(r["a"] for r in col["rows"]) if col else None,
        "stores": sum(r["a"] for r in bar["rows"]) if bar else None,
        "categories": sum(r["a"] for r in don["rows"]) if don else None,
    }
    print("销售额 KPI = %.1f" % sales_kpi)
    for k, v in groups.items():
        if v is None:
            continue
        if abs(v - sales_kpi) > 0.15:
            fail("%s 合计 %.1f ≠ KPI %.1f（差 %+.1f）" % (k, v, sales_kpi, v - sales_kpi))
        else:
            print("   OK %s 合计 %.1f" % (k, v))

    # 2. 杯数：各渠道逐月相加 = KPI
    if line:
        n_series = len(line["rows"][0]["v"])
        tot = sum(sum(r["v"]) for r in line["rows"])
        print("杯数 KPI = %.1fk，折线图 %d 条线逐月相加 = %.1fk" % (cups_kpi, n_series, tot))
        if abs(tot - cups_kpi) > 0.15:
            fail("折线合计 %.1f ≠ KPI %.1f（差 %+.1f）" % (tot, cups_kpi, tot - cups_kpi))
        else:
            print("   OK 折线合计与 KPI 一致")

    # 2b. 各渠道杯数的环形图：合计 = 全年杯数
    if don_ch:
        tot = sum(r["a"] for r in don_ch["rows"])
        if abs(tot - cups_kpi) > 0.15:
            fail("渠道杯数合计 %.1f ≠ KPI %.1f" % (tot, cups_kpi))
        else:
            print("   OK 渠道杯数合计与 KPI 一致")

    # 3. 平均单价 = 销售额 / 杯数；没有订单数就不能写客单价
    if avg:
        check_avg("KPI", avg, sales_kpi, cups_kpi, W)
    for r in kpi["rows"]:
        if W["ticket"] in r["name"].lower():
            fail("用了 %s，但数据里没有订单数" % r["name"])

    # 3b. 柱形图高亮的必须真是最大的那个月，"最好" 写在标题里就得对
    if col and col.get("highlight"):
        best = max(col["rows"], key=lambda r: r["a"])
        if col["highlight"] != best["name"]:
            fail("高亮 %s，但最高的是 %s（%.1f）" % (col["highlight"], best["name"], best["a"]))
        else:
            print("   OK 高亮的 %s 是最高的月份" % best["name"])

    # 4. 正文里出现的每个百分数，要能在数据里找到出处
    allpts = []
    for s in secs:
        allpts += (s.get("points") or []) + ([s["text"]] if s.get("text") else [])
        # 结论也可以写在图上：每张图的 note、KPI 卡片的 note
        for c in s.get("charts") or [s]:
            allpts += [c["note"]] if isinstance(c.get("note"), str) else c.get("note") or []
            allpts += [r["note"] for r in c.get("rows") or [] if isinstance(r, dict) and r.get("note")]
    allpts += d.get("summary") or []
    for p in allpts:
        for m in re.finditer(r"(\d+(?:\.\d+)?)\s*%", p):
            v = float(m.group(1))
            lo, hi = v - 0.6, v + 0.6
            cands = []
            if bar and W["top2"] in p:
                top2 = sum(sorted((r["a"] for r in bar["rows"]), reverse=True)[:2])
                cands.append(top2 / sales_kpi * 100)
            if kpi:
                for r in kpi["rows"]:
                    if isinstance(r.get("b"), (int, float)) and r["b"]:
                        cands.append((r["a"] - r["b"]) / abs(r["b"]) * 100)
            # 门店增长（哑铃图）、某店外卖占比（百分比条形图）、单品占总销售额
            for c in charts:
                if c["kind"] == "dumbbell":
                    cands += [(r["b"] - r["a"]) / r["a"] * 100 for r in c["rows"]]
                if c["kind"] == "bar" and c.get("stack") == "percent":
                    cands += [v / sum(r["v"]) * 100 for r in c["rows"] for v in r["v"]]
                if c["kind"] == "bar" and c is not bar and c.get("rows") and "a" in c["rows"][0]:
                    cands.append(sum(r["a"] for r in c["rows"]) / sales_kpi * 100)
            if line and any(w in p.lower() for w in W["share"]):
                # 首月和末月各渠道的占比都要算
                for ri in (0, -1):
                    row_i = line["rows"][ri]
                    tot_m = sum(row_i["v"])
                    if tot_m:
                        for v in row_i["v"]:
                            cands.append(v / tot_m * 100)
            if not cands:
                print("   ?  百分数 %s%% 无法自动核对：%s" % (m.group(1), p[:56]))
            elif not any(lo <= c <= hi for c in cands):
                fail("百分数 %s%% 在数据里找不到出处：%s" % (m.group(1), p[:60]))

    # 5. 利润桥：终点 = 起点 + 各项之和
    if wf:
        cum = wf["rows"][0]["a"] + sum(r["a"] for r in wf["rows"][1:])
        print("利润桥 终点 = %.1f" % cum)
        for p in (wf.get("points") or []) + ([wf["text"]] if wf.get("text") else []):
            m = re.search(W["end"], p)
            if m and abs(float(m.group(1)) - cum) > 0.15:
                fail("正文写 %.1f，利润桥算出来 %.1f" % (float(m.group(1)), cum))
            m = re.search(W["up"], p)
            if m:
                delta = cum - wf["rows"][0]["a"]
                if abs(float(m.group(1)) - delta) > 0.15:
                    fail("正文写涨 %.1f，实际 %+.1f" % (float(m.group(1)), delta))
        print("   OK 终点与正文一致" if ok else "")

    # 6. 红词
    blob = json.dumps({k: v for k, v in d.items() if k != "notes"}, ensure_ascii=False).lower()
    for w in W["red"]:
        if w in blob:
            fail("出现因果/夸张词：%r" % w)

def check_demo(name):
    """demo 是图表目录：每张图单独画，但讲的是同一家咖啡店，合计必须对得上 KPI"""
    print("\n" + "=" * 66 + "\n" + name + "\n" + "=" * 66)
    d = load(name)
    W = WORDS[d.get("lang", "en")]
    charts = d["charts"]
    dash = next(c for c in charts if c["kind"] == "dashboard")
    every = dash["panels"] + [c for c in charts if c["kind"] != "dashboard"]
    kpi = next(c for c in every if c["kind"] == "kpi")
    sales, cups, _ = kpi_rows(kpi, W)
    print("销售额 KPI = %.1f（去年 %.1f），杯数 KPI = %.1fk" % (sales["a"], sales["b"], cups))

    def same(label, v, want, tol=0.15):
        if abs(v - want) > tol:
            fail("%s = %.1f，应为 %.1f（差 %+.1f）" % (label, v, want, v - want))
        else:
            print("   OK %s = %.1f" % (label, v))

    for c in every:
        k, t, rows = c["kind"], c.get("title") or "(dashboard KPI)", c.get("rows") or []
        sa = lambda key="a": sum(float(r[key]) for r in rows)
        if k == "kpi":
            for r in c["rows"]:
                if W["ticket"] in r["name"].lower():
                    fail("%s：用了 %s，但数据里没有订单数" % (t, r["name"]))
            _, cups_c, avg = kpi_rows(c, W)
            if avg: check_avg(t, avg, sales["a"], cups_c, W)
        elif k in ("bar", "column", "donut", "waffle", "bullet") and rows and "a" in rows[0]:
            if W["sales"] in ((c.get("subtitle") or "") + " " + t).lower() or k in ("donut", "waffle", "bullet"):
                same(t, sa(), sales["a"])
        elif k == "bar" and c.get("stack") == "percent":
            same(t, sum(sum(r["v"]) for r in rows), sales["a"], 0.3)
        elif k == "stacked":
            same(t, sum(sum(r["v"]) for r in rows), sales["a"])
        elif k == "line":
            same(t, sum(sum(r["v"]) for r in rows), cups)
        elif k == "dumbbell":
            same(t + "（2024）", sa("a"), sales["b"]); same(t + "（2025）", sa("b"), sales["a"])
        elif k in ("calendar", "calendarMonths"):
            same(t + "（换算成 KPI 单位）", sa() / W["daily"], sales["a"], 0.01)
        elif k == "imageCards" and sa() > sales["a"]:
            fail("%s：上榜单品合计 %.1f 超过全年 %.1f" % (t, sa(), sales["a"]))
        elif k == "scatter" and sa("b") > cups:
            fail("%s：单品杯数合计 %.1f 超过全年 %.1f" % (t, sa("b"), cups))
        elif k == "table":
            same(t + "（销售额列）", sum(r["v"][0] for r in rows), sales["a"])
            same(t + "（杯数列）", sum(r["v"][2] for r in rows), cups)
        if k == "column" and c.get("highlight"):
            best = max(rows, key=lambda r: r["a"])["name"]
            if c["highlight"] != best:
                fail("%s：高亮 %s，但最高的是 %s" % (t, c["highlight"], best))

def nums(rows, scale=1.0):
    out = []
    for r in rows:
        for key in ("a", "b"):
            if isinstance(r.get(key), (int, float, str)) and re.fullmatch(r"-?[\d.]+", str(r.get(key))):
                out.append(round(float(r[key]) * scale, 3))
        out += [round(float(v) * scale, 3) for v in r.get("v") or []]
    return out

def check_pair(en_name, zh_name):
    """中文版和英文版是同一份数据：除了约定的单位换算，每个数字都要一样"""
    print("\n" + "=" * 66 + "\n%s ↔ %s\n" % (en_name, zh_name) + "=" * 66)
    en, zh = load(en_name), load(zh_name)
    a = flat(en["sections"]) if en.get("sections") else en["charts"]
    b = flat(zh["sections"]) if zh.get("sections") else zh["charts"]
    if [c["kind"] for c in a] != [c["kind"] for c in b]:
        fail("图的种类或顺序不一样"); return
    bad = 0
    for x, y in zip(a, b):
        pairs = [(x, y)] if x["kind"] != "dashboard" else list(zip(x["panels"], y["panels"]))
        for p, q in pairs:
            k = p["kind"]
            if k == "kpi":
                # 单位不同（k / 万杯、$ / 元），比同比变化
                ch = lambda r: round((r["a"] - r["b"]) / abs(r["b"]) * 100, 1) if r.get("b") else None
                ea, za = [ch(r) for r in p["rows"]], [ch(r) for r in q["rows"]]
                if any(e is not None and z is not None and abs(e - z) > 0.15 for e, z in zip(ea, za)):
                    fail("%s：KPI 同比变化中英文不一样 %s vs %s" % (q.get("title"), ea, za)); bad += 1
                continue
            if k in ("calendar", "calendarMonths"):
                e, z = nums(p["rows"], 10), nums(q["rows"])
            elif k == "tileMap":
                # 英文是美国各州、中文是各省，地区不同，只比合计
                e, z = [round(sum(nums(p["rows"])), 1)], [round(sum(nums(q["rows"])), 1)]
            elif k == "scatter":
                e = [x2 for r in p["rows"] for x2 in (round(r["a"] * 10), r["b"])]
                z = [x2 for r in q["rows"] for x2 in (r["a"], r["b"])]
            else:
                e, z = nums(p.get("rows") or []), nums(q.get("rows") or [])
            # 每杯、每天的金额中文用元，是英文美元数字的 10 倍
            if e != z and [round(x * 10, 3) for x in e] != z:
                fail("%s / %s：中英文数据不一样" % (p.get("title"), q.get("title"))); bad += 1
    if not bad:
        print("   OK 中英文每张图的数据一致")

for n in ["demo.html", "demo.zh-CN.html"]:
    check_demo(n)
for n in ["report.html", "slides.html", "report.zh-CN.html", "slides.zh-CN.html"]:
    check(n)
for base in ["demo", "report", "slides"]:
    check_pair(base + ".html", base + ".zh-CN.html")

print("\n" + ("全部通过 OK" if ok else "有问题 FAIL"))
