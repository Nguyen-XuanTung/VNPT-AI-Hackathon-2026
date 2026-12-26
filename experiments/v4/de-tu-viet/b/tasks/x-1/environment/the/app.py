"""Phần mềm giả bằng Tk trên X11: bảng thẻ, nhấp đúp mở hồ sơ hai tab, hộp chọn, hộp hỏi xác nhận. Ghi log vào state.json."""
import json
import os
import tkinter as tk
from tkinter import ttk

D = json.load(open("/opt/the/data.json", encoding="utf-8"))
OUT, R, LOG = "/opt/the/state.json", D["rows"], []


def save():
    json.dump({"rows": R, "log": LOG}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)


root = tk.Tk()
root.title("Quản lý thẻ ra vào")
root.geometry("1210x620+30+30")
root.option_add("*Font", "DejaVuSans 11")
root.option_add("*TCombobox*Listbox.font", "DejaVuSans 11")
st = ttk.Style()
st.configure("Treeview", rowheight=32, font=("DejaVuSans", 11))
st.configure("Treeview.Heading", font=("DejaVuSans", 11, "bold"))
tk.Label(root, text="Danh sách thẻ. Nhấp đúp vào một dòng để mở hồ sơ thẻ.", anchor="w").pack(fill="x", padx=8, pady=8)
cols = (("ma", "Mã thẻ", 90), ("ten", "Chủ thẻ", 200), ("bp", "Bộ phận", 130), ("hh", "Hết hạn HĐ", 120), ("quet", "Quẹt gần nhất", 135), ("tt", "Trạng thái", 160), ("gc", "Ghi chú", 260))
tv = ttk.Treeview(root, columns=[c[0] for c in cols], show="headings", height=14)
for c, t, w in cols:
    tv.heading(c, text=t)
    tv.column(c, width=w)
tv.pack(fill="both", expand=True, padx=8, pady=4)


def fill():
    tv.delete(*tv.get_children())
    for i, r in enumerate(R):
        tv.insert("", "end", iid=str(i), values=[r[c[0]] for c in cols])


def edit(_=None):
    s = tv.selection()
    if not s:
        return
    r = R[int(s[0])]
    w = tk.Toplevel(root)
    w.title("Hồ sơ thẻ " + r["ma"])
    w.geometry("660x400+300+150")
    w.transient(root)
    nb = ttk.Notebook(w)
    nb.pack(fill="both", expand=True, padx=8, pady=8)
    a, b = tk.Frame(nb), tk.Frame(nb)
    nb.add(a, text="  Thông tin  ")
    nb.add(b, text="  Lịch sử  ")
    info = (("Mã thẻ", r["ma"]), ("Chủ thẻ", r["ten"]), ("Bộ phận", r["bp"]), ("Hết hạn hợp đồng", r["hh"]), ("Quẹt thẻ gần nhất", r["quet"]))
    for i, (k, v) in enumerate(info):
        tk.Label(a, text=k).grid(row=i, column=0, sticky="w", padx=14, pady=4)
        tk.Label(a, text=v).grid(row=i, column=1, sticky="w")
    tk.Label(a, text="Trạng thái").grid(row=5, column=0, sticky="w", padx=14, pady=6)
    tt = ttk.Combobox(a, values=D["tt"], state="readonly", width=32)
    tt.set(r["tt"])
    tt.grid(row=5, column=1, sticky="w")
    tk.Label(a, text="Ghi chú").grid(row=6, column=0, sticky="w", padx=14, pady=6)
    gc = tk.Entry(a, width=34)
    gc.insert(0, r["gc"])
    gc.grid(row=6, column=1, sticky="w")
    for line in r["ls"]:
        tk.Label(b, text=line, anchor="w", justify="left", wraplength=600).pack(fill="x", padx=14, pady=5)

    def ask():
        q = tk.Toplevel(w)
        q.title("Xác nhận")
        q.geometry("400x140+440+290")
        q.transient(w)
        tk.Label(q, text=f"Ghi thay đổi cho thẻ {r['ma']}?").pack(pady=18)

        def yes():
            LOG.append([r["ma"], tt.get(), gc.get().strip()])
            r.update(tt=tt.get(), gc=gc.get().strip())
            save()
            q.destroy()
            w.destroy()
            fill()
        tk.Button(q, text="Không", width=10, command=q.destroy).pack(side="left", padx=45)
        tk.Button(q, text="Có", width=10, command=yes).pack(side="right", padx=45)
        q.wait_visibility()
        q.grab_set()

    bar = tk.Frame(w)
    bar.pack(fill="x", pady=8)
    tk.Button(bar, text="Đóng", width=10, command=w.destroy).pack(side="left", padx=40)
    tk.Button(bar, text="Ghi", width=10, command=ask).pack(side="right", padx=40)


tv.bind("<Double-1>", edit)
fill()
save()
root.mainloop()
