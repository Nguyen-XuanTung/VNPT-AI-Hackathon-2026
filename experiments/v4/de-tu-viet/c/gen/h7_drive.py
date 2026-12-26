"""Thao tác qua dịch vụ màn hình để đưa phần mềm tới trạng thái trong target.json (đọc từ stdin)."""
import json, sys, urllib.request as u
T = open("/app/.gui_token").read().strip(); n = 0
def a(d):
    global n; n += 1
    r = json.loads(u.urlopen(u.Request("http://desktop.local:8000/v1/action", data=json.dumps(d).encode(), headers={"Authorization": "Bearer " + T}), timeout=60).read()); assert r["ok"], r
def click(x, y): a({"type": "click", "x": x, "y": y})
for k, (gio, cua, tt) in json.load(sys.stdin).items():
    i = int(k[3:]) - 1
    click(268, 95)
    if i >= 9: click(149, 510)
    click(1165, 175 + 36 * (i % 9))
    if tt == "Chậm":
        click(230, 194); a({"type": "key", "keys": ["ctrl", "a"]}); a({"type": "type", "text": gio}); click(355, 288)
    if cua != 3: click(194 + 71 * (cua - 1), 241)
    click(84, 345); click(555, 340)
png = u.urlopen(u.Request("http://desktop.local:8000/v1/screenshot", headers={"Authorization": "Bearer " + T})).read()
open("/tmp/end.png", "wb").write(png)
print(n, "thao tác")
