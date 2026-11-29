# Продажи «Малинки в шоколаде 1 шт» по пиццериям, ноябрь 2026 (01.11–28.11)
# Источник: accounting.sales (MCP Dodo Sky), выгрузка частями через export-plan,
# 3 части = 3 пиццерии, открытые помощнику (Надым-1, Радужный ХМАО-1, Березовский Свердловская-1).
# Период: 01.11.2026 00:00 – 29.11.2026 00:00 (местное время пиццерии, 29.11 не входит).
# Одна строка продукта в заказе = 1 шт (поля количества в наборе нет; несколько штук = несколько строк).
# Выручка со скидкой = priceWithDiscount (с учётом скидок заказа), без скидки = price; НДС в наборе 0.
#
# Запуск: python3 -I malinki_v_shokolade_nov2026.py <папка с part*.ndjson> <выходной .xlsx>
import json, sys, os, glob, datetime as dt, collections
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

PRODUCT_ID = "11f19f8abd5131e687484221ef098dc0"   # «Малинки в шоколаде 1  шт»
DATE_FROM, DATE_TO = dt.date(2026, 11, 1), dt.date(2026, 11, 28)
UNITS = ["Надым-1", "Радужный ХМАО-1", "Березовский Свердловская-1"]

src, out = sys.argv[1], sys.argv[2]
rows, parts = [], 0
for path in sorted(glob.glob(os.path.join(src, "part*.ndjson"))):
    lines = open(path, encoding="utf-8").read().splitlines()
    end = json.loads(lines[-1])
    assert end.get("_export") == "end" and end.get("complete") is True, f"неполная часть {path}"
    parts += 1
    for l in lines[:-1]:
        o = json.loads(l)
        for p in o.get("products") or []:
            if p["productId"] != PRODUCT_ID:
                continue
            t = dt.datetime.fromisoformat(o["soldAtLocal"])
            assert DATE_FROM <= t.date() <= DATE_TO, t
            rows.append(dict(
                t=t, unit=o["unitName"], order=o["orderId"], check=o["checkNumber"],
                channel=o["salesChannel"], source=o["orderSource"],
                price=p["price"], pwd=p["priceWithDiscount"],
                action=(p["discount"] or {}).get("bonusActionName") or "",
                combo=(p["combo"] or {}).get("name", "").strip() if p["combo"] else ""))
assert parts == 3, f"частей {parts}, ожидалось 3"
assert {r["unit"] for r in rows} <= set(UNITS)
rows.sort(key=lambda r: (r["t"], r["unit"], r["order"]))

# --- контроль в Python (сверить с пересчитанной книгой) ---
agg = collections.defaultdict(lambda: [0, 0.0, 0.0, set()])
for r in rows:
    a = agg[r["unit"]]; a[0] += 1; a[1] += r["price"]; a[2] += r["pwd"]; a[3].add(r["order"])
for u in UNITS:
    a = agg[u]; print(f"{u}: {a[0]} шт, без скидки {a[1]:,.0f} ₽, со скидкой {a[2]:,.2f} ₽, заказов {len(a[3])}")
print(f"Итого: {len(rows)} шт, со скидкой {sum(r['pwd'] for r in rows):,.2f} ₽")

# --- книга ---
F = "Arial"
font, bold = Font(name=F, size=10), Font(name=F, size=10, bold=True)
title_f, note_f = Font(name=F, size=12, bold=True), Font(name=F, size=9, italic=True, color="555555")
head_fill = PatternFill("solid", start_color="D9E1F2")
thin = Side(style="thin", color="BFBFBF")
RUB, RUB2, INT, PCT = '#,##0;-#,##0;"-"', '#,##0.00;-#,##0.00;"-"', '#,##0;-#,##0;"-"', '0.0%;-0.0%;"-"'
wb = Workbook()

def header(ws, r, labels, widths=None):
    for c, lab in enumerate(labels, 1):
        x = ws.cell(r, c, lab); x.font = bold; x.fill = head_fill
        x.alignment = Alignment(wrap_text=True, vertical="center"); x.border = Border(bottom=thin)
    if widths:
        for c, w in enumerate(widths, 1): ws.column_dimensions[get_column_letter(c)].width = w

# Лист «Продажи» — строки
ws = wb.active; ws.title = "Продажи"
cols = ["Дата", "Время", "Пиццерия", "ID заказа", "№ чека", "Канал продаж", "Источник заказа",
        "Цена без скидки, ₽", "Цена со скидкой, ₽", "Скидка, ₽", "Акция / скидка", "Комбо", "Первая строка заказа"]
header(ws, 1, cols, [11, 9, 26, 34, 9, 13, 15, 12, 12, 10, 40, 22, 10])
n = len(rows)
for i, r in enumerate(rows, 2):
    vals = [r["t"].date(), r["t"].time(), r["unit"], r["order"], r["check"], r["channel"], r["source"],
            r["price"], r["pwd"], f"=H{i}-I{i}", r["action"], r["combo"], f"=IF(COUNTIF($D$2:D{i},D{i})=1,1,0)"]
    for c, v in enumerate(vals, 1):
        x = ws.cell(i, c, v); x.font = font
    ws.cell(i, 1).number_format = "DD.MM.YYYY"; ws.cell(i, 2).number_format = "HH:MM:SS"
    for c in (8, 9, 10): ws.cell(i, c).number_format = RUB2
last = n + 1
ws.freeze_panes = "A2"; ws.auto_filter.ref = f"A1:M{last}"
ws.cell(last + 2, 1, "Одна строка = 1 шт. Источник: Dodo IS, accounting.sales; местное время пиццерии. "
        "«Первая строка заказа» = 1 у первой строки каждого заказа (для подсчёта заказов).").font = note_f

R = lambda col: f"Продажи!${col}$2:${col}${last}"

# Лист «Итог»
s = wb.create_sheet("Итог", 0)
s["A1"] = "Малинки в шоколаде 1 шт — продажи за 01.11–28.11.2026"; s["A1"].font = title_f
notes = [
    "Основа: Dodo IS, набор accounting.sales (построчные продажи), выгрузка 29.11.2026; период 01.11.2026 00:00 – 29.11.2026 00:00 по местному времени, 29–30.11 не входят (месяц не закончился).",
    "Пиццерий: 3 из 3, открытых помощнику Dodo Sky для вашей учётной записи. По остальным пиццериям сети Dodo IS построчные продажи этой учётной записи не отдаёт (проверено на Тюмени-1: отказ по правам).",
    "Последние 7 дней ещё могут измениться (отмены и корректировки задним числом). Суммы — в рублях, НДС в данных 0.",
]
for k, t in enumerate(notes, 2):
    s.cell(k, 1, t).font = note_f
hdr = ["Пиццерия", "Продано, шт", "Выручка без скидки, ₽", "Выручка со скидкой, ₽", "Скидка, ₽", "Скидка, %",
       "Средняя цена со скидкой, ₽", "Доставка, шт", "Зал (Dine-in), шт", "Самовывоз, шт", "Заказов с продуктом", "Шт на заказ"]
header(s, 6, hdr, [28, 11, 14, 14, 12, 9, 14, 11, 11, 11, 12, 9])
s.row_dimensions[6].height = 42
for k, u in enumerate(UNITS, 7):
    s.cell(k, 1, u)
    f = {2: f"=COUNTIFS({R('C')},$A{k})", 3: f"=SUMIFS({R('H')},{R('C')},$A{k})", 4: f"=SUMIFS({R('I')},{R('C')},$A{k})",
         5: f"=C{k}-D{k}", 6: f"=IF(C{k}=0,0,E{k}/C{k})", 7: f"=IF(B{k}=0,0,D{k}/B{k})",
         8: f'=COUNTIFS({R("C")},$A{k},{R("F")},"Delivery")', 9: f'=COUNTIFS({R("C")},$A{k},{R("F")},"Dine-in")',
         10: f'=COUNTIFS({R("C")},$A{k},{R("F")},"Takeaway")', 11: f"=SUMIFS({R('M')},{R('C')},$A{k})",
         12: f"=IF(K{k}=0,0,B{k}/K{k})"}
    for c, v in f.items(): s.cell(k, c, v)
t = 7 + len(UNITS)
s.cell(t, 1, "Итого")
for c in (2, 3, 4, 5, 8, 9, 10, 11):
    L = get_column_letter(c); s.cell(t, c, f"=SUM({L}7:{L}{t-1})")
s.cell(t, 6, f"=IF(C{t}=0,0,E{t}/C{t})"); s.cell(t, 7, f"=IF(B{t}=0,0,D{t}/B{t})"); s.cell(t, 12, f"=IF(K{t}=0,0,B{t}/K{t})")
for k in range(7, t + 1):
    for c in range(1, 13):
        x = s.cell(k, c); x.font = bold if k == t else font
        x.number_format = {3: RUB, 4: RUB, 5: RUB, 6: PCT, 7: RUB2, 12: "0.00"}.get(c, INT)
        if k == t: x.border = Border(top=thin)
s.cell(t + 1, 1, f"Контроль: строк на листе «Продажи»").font = note_f
s.cell(t + 1, 2, f"=COUNTA({R('D')})").font = note_f
s.freeze_panes = "B7"

# Лист «По дням»
d = wb.create_sheet("По дням", 1)
header(d, 1, ["Дата"] + UNITS + ["Итого, шт", "Итого со скидкой, ₽"], [11, 14, 14, 14, 11, 14])
d.row_dimensions[1].height = 30
days = (DATE_TO - DATE_FROM).days + 1
for j in range(days):
    k = j + 2; day = DATE_FROM + dt.timedelta(days=j)
    d.cell(k, 1, day).number_format = "DD.MM.YYYY"
    for c, u in enumerate(UNITS, 2):
        L = get_column_letter(c)
        d.cell(k, c, f"=COUNTIFS({R('C')},{L}$1,{R('A')},$A{k})").number_format = INT
    d.cell(k, 2 + len(UNITS), f"=SUM(B{k}:{get_column_letter(1+len(UNITS))}{k})").number_format = INT
    d.cell(k, 3 + len(UNITS), f"=SUMIFS({R('I')},{R('A')},$A{k})").number_format = RUB
    for c in range(1, 4 + len(UNITS)): d.cell(k, c).font = font
tt = days + 2
d.cell(tt, 1, "Итого").font = bold
for c in range(2, 4 + len(UNITS)):
    L = get_column_letter(c); x = d.cell(tt, c, f"=SUM({L}2:{L}{tt-1})")
    x.font = bold; x.number_format = RUB if c == 3 + len(UNITS) else INT; x.border = Border(top=thin)
d.freeze_panes = "B2"

wb.save(out)
print("saved", out, "rows", n)
