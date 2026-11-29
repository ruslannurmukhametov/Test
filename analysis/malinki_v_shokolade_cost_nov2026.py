# Себестоимость «Малинки в шоколаде 1 шт», 01.11–28.11.2026, 3 пиццерии
# Продукт не производится на пиццерии: в составе одна позиция сырья «Малинки в шоколаде» (1 шт продукта = 1 шт сырья),
# см. accounting.products.by-id 11f19f8abd5131e687484221ef098dc0 -> stockItem 11f19ae2a93e5db1435a77e0382f5af0.
# Источники (MCP Dodo Sky, выгрузка частями через export-plan):
#   продажи  — accounting.sales,                        01.11 00:00 – 29.11 00:00
#   расход   — accounting.stock-consumptions-by-period, 01.11 00:00 – 28.11 23:59:59, тип Sale (факт себестоимости)
#   приходы  — accounting.incoming-stock-items,         01.10 00:00 – 28.11 23:59:59 (цена закупки)
# Если части расхода по пиццерии нет — себестоимость = средневзвешенная цена её приходов (оценка).
# Себестоимость — только сырьё (без труда, логистики, роялти). Выручка — priceWithDiscount, НДС в продажах 0.
#
# Запуск: python3 -I malinki_v_shokolade_cost_nov2026.py <папка продаж> <папка расхода> <папка приходов>
import json, sys, os, glob, collections

PRODUCT_ID, STOCK_ID = "11f19f8abd5131e687484221ef098dc0", "11f19ae2a93e5db1435a77e0382f5af0"
UNITS = ["Надым-1", "Радужный ХМАО-1", "Березовский Свердловская-1"]

def parts(d):
    for p in sorted(glob.glob(os.path.join(d, "part*.ndjson"))):
        lines = open(p, encoding="utf-8").read().splitlines()
        end = json.loads(lines[-1])
        assert end.get("_export") == "end" and end.get("complete") is True, f"неполная часть {p}"
        yield [json.loads(l) for l in lines[:-1]]

sales_dir, cons_dir, inc_dir = sys.argv[1:4]
sold = collections.defaultdict(lambda: [0, 0.0])           # шт, выручка со скидкой
for rows in parts(sales_dir):
    for o in rows:
        for p in o.get("products") or []:
            if p["productId"] == PRODUCT_ID:
                sold[o["unitName"]][0] += 1; sold[o["unitName"]][1] += p["priceWithDiscount"]

cons = {}                                                   # факт расхода на продажу
for rows in parts(cons_dir):
    for r in rows:
        if r["stockItemId"] == STOCK_ID and r["consumptionType"] == "Sale":
            assert r["unitName"] not in cons
            cons[r["unitName"]] = (r["quantity"], r["costWithoutVat"], r["costWithVat"])

inc = collections.defaultdict(lambda: [0, 0.0, 0.0])        # приходы: шт, сумма без НДС, с НДС
for rows in parts(inc_dir):
    for r in rows:
        if r["stockItemId"] == STOCK_ID:
            a = inc[r["unitName"]]; a[0] += r["quantity"]; a[1] += r["totalPriceWithoutVat"]; a[2] += r["totalPriceWithVat"]

print(f"{'Пиццерия':28} {'шт':>4} {'с/с шт б/НДС':>12} {'с НДС':>7} {'с/с итого б/НДС':>15} {'с НДС':>10} {'выручка':>10} {'фудкост б/НДС':>13} {'с НДС':>6}  основа")
T = [0, 0.0, 0.0, 0.0]
for u in UNITS:
    q, rev = sold[u]
    if u in cons:
        cq, c0, c1 = cons[u]
        assert cq == q, f"{u}: расход {cq} шт ≠ продано {q} шт"
        basis = "факт расхода (Sale)"
    else:
        iq, i0, i1 = inc[u]
        c0, c1 = q * i0 / iq, q * i1 / iq
        basis = f"оценка: цена приходов ({iq} шт)"
    if u in inc:   # контроль: цена расхода против цены закупки
        iq, i0, i1 = inc[u]; basis += f"; закупка {i0/iq:.2f}/{i1/iq:.2f}"
    T[0] += q; T[1] += c0; T[2] += c1; T[3] += rev
    print(f"{u:28} {q:4d} {c0/q:12.2f} {c1/q:7.2f} {c0:15,.2f} {c1:10,.2f} {rev:10,.2f} {c0/rev:13.1%} {c1/rev:6.1%}  {basis}")
q, c0, c1, rev = T
print(f"{'Итого':28} {q:4d} {c0/q:12.2f} {c1/q:7.2f} {c0:15,.2f} {c1:10,.2f} {rev:10,.2f} {c0/rev:13.1%} {c1/rev:6.1%}")
