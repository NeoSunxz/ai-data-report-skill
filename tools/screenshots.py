# -*- coding: utf-8 -*-
"""重新截示例图：README 和 Pages 首页用的 PNG 都是示例页面的截图，示例的数字一变就要重截。
   英文和中文各一套，中文文件名带 .zh-CN。
     report.png      报告页顶部，1100 宽
     slides.png      第 4 页大图 + 封面和 KPI 两页小图
     dashboard-16x9.png / dashboard-phone.png   demo 的看板（chart-1-16x9 / chart-1-long）
     all-charts.png  demo 的 18 张图，3:4，9 列 2 行"""
import base64, pathlib
from playwright.sync_api import sync_playwright

ex = pathlib.Path(__file__).resolve().parent.parent / "examples"

def shoot(b, suffix):
    page = lambda name: (ex / (name + suffix + ".html")).as_uri()
    out = lambda name: str(ex / (name + suffix + ".png"))

    pg = b.new_page(viewport={"width": 1100, "height": 1500})
    pg.goto(page("report")); pg.wait_for_timeout(1500)
    pg.screenshot(path=out("report"))
    pg.close()

    pg = b.new_page(viewport={"width": 1920, "height": 1080})
    shots = {}
    for n in (1, 3, 4):
        pg.goto(page("slides") + "#%d" % n); pg.reload(); pg.wait_for_timeout(1500)
        pg.evaluate("document.querySelector('.hint') && (document.querySelector('.hint').style.display = 'none')")
        shots[n] = base64.b64encode(pg.screenshot()).decode()
    pg.set_viewport_size({"width": 1928, "height": 720})
    pg.set_content('<body style="margin:0;background:#E4DDD3;width:1928px;height:720px;position:relative">'
                   '<img src="data:image/png;base64,%s" style="position:absolute;left:0;top:0;width:1280px;height:720px">'
                   '<img src="data:image/png;base64,%s" style="position:absolute;left:1304px;top:0;width:624px;height:351px">'
                   '<img src="data:image/png;base64,%s" style="position:absolute;left:1304px;top:369px;width:624px;height:351px">'
                   '</body>' % (shots[4], shots[1], shots[3]))
    pg.wait_for_timeout(300)
    pg.screenshot(path=out("slides"))
    pg.close()

    pg = b.new_page(viewport={"width": 1400, "height": 1000})
    pg.goto(page("demo")); pg.wait_for_timeout(2500)
    png = lambda cid: base64.b64decode(pg.evaluate("id => document.getElementById(id).toDataURL('image/png').split(',')[1]", cid))
    pathlib.Path(out("dashboard-16x9")).write_bytes(png("chart-1-16x9"))
    pathlib.Path(out("dashboard-phone")).write_bytes(png("chart-1-long"))
    thumbs = [base64.b64encode(png("chart-%d-3x4" % n)).decode() for n in range(2, 20)]
    pg.set_viewport_size({"width": 3240, "height": 960})
    pg.set_content('<body style="margin:0;position:relative;width:3240px;height:960px">' + "".join(
        '<img src="data:image/png;base64,%s" style="position:absolute;left:%dpx;top:%dpx;width:360px;height:480px">'
        % (t, (i % 9) * 360, (i // 9) * 480) for i, t in enumerate(thumbs)) + "</body>")
    pg.wait_for_timeout(500)
    pg.screenshot(path=out("all-charts"))
    pg.close()
    print("screenshots%s done" % (suffix or " (en)"))

with sync_playwright() as p:
    b = p.chromium.launch()
    shoot(b, "")
    shoot(b, ".zh-CN")
    b.close()
