"""Kurgusal satın alma verisi üretir. Tüm firmalar ve rakamlar uydurmadır."""
import os
import random
from datetime import date, timedelta
from pathlib import Path

import psycopg
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
random.seed(42)  # her çalıştırmada aynı veri
TODAY = date(2026, 11, 20)

# ad, şehir, bütçe, başlangıç, durum, bitiş, hedef harcama oranı
PROJECTS = [
    ("Bursa Konut Sitesi A Blok", "Bursa", 42_000_000, date(2025, 9, 1), "aktif", TODAY, 0.78),
    ("İzmir Ofis Kampüsü", "İzmir", 65_000_000, date(2025, 6, 15), "aktif", TODAY, 1.12),
    ("Ankara Lojistik Deposu", "Ankara", 28_000_000, date(2025, 3, 10), "tamamlandi", date(2026, 8, 30), 0.97),
    ("İstanbul Karma Yaşam Projesi", "İstanbul", 120_000_000, date(2026, 1, 20), "aktif", TODAY, 0.41),
    ("Antalya Otel Yenileme", "Antalya", 18_500_000, date(2025, 11, 5), "aktif", TODAY, 1.05),
    ("Kocaeli Fabrika Genişletme", "Kocaeli", 36_000_000, date(2026, 3, 1), "durduruldu", date(2026, 5, 15), 0.22),
]

# ad, şehir, puan, fiyat çarpanı, ortalama teslim günü, kategoriler
SUPPLIERS = [
    ("Marmara Yapı Malzemeleri", "Bursa", 4.2, 1.00, 3, ("Kaba yapı", "İnce yapı")),
    ("Uludağ Çimento Ticaret", "Bursa", 3.6, 1.00, 10, ("Kaba yapı",)),
    ("Anadolu Demir Çelik", "Ankara", 4.5, 1.03, 5, ("Kaba yapı",)),
    ("Ege İnşaat Tedarik", "İzmir", 3.9, 0.97, 6, ("Kaba yapı", "İnce yapı", "Yalıtım")),
    ("Yıldız Hırdavat", "İstanbul", 3.4, 1.10, 2, ("İnce yapı", "Elektrik", "Tesisat")),
    ("Kuzey Boya ve Kimya", "Kocaeli", 4.1, 1.02, 4, ("İnce yapı",)),
    ("Başkent Elektrik Malzemeleri", "Ankara", 4.7, 1.05, 3, ("Elektrik",)),
    ("Doğu Tesisat Sanayi", "Ankara", 3.8, 0.95, 7, ("Tesisat", "Yalıtım")),
    ("Akdeniz Seramik", "Antalya", 4.4, 1.01, 5, ("İnce yapı",)),
    ("Sağlam Beton A.Ş.", "Bursa", 4.8, 1.06, 2, ("Kaba yapı",)),
    ("Mavi Yalıtım", "İstanbul", 4.0, 0.98, 4, ("Yalıtım",)),
    ("Öz Kereste", "Kocaeli", 3.7, 0.94, 8, ("Kaba yapı", "İnce yapı")),
]

# ad, kategori, birim, taban fiyat (TL), min miktar, max miktar
MATERIALS = [
    ("Çimento", "Kaba yapı", "ton", 4200, 20, 300),
    ("Hazır Beton", "Kaba yapı", "m3", 3100, 50, 800),
    ("İnşaat Demiri Ø12", "Kaba yapı", "ton", 28500, 5, 120),
    ("Tuğla", "Kaba yapı", "adet", 12.5, 5000, 60000),
    ("Kum", "Kaba yapı", "m3", 520, 100, 1500),
    ("Kereste", "Kaba yapı", "m3", 14500, 5, 80),
    ("Alçı Sıva", "İnce yapı", "ton", 2800, 10, 150),
    ("Seramik", "İnce yapı", "m2", 650, 200, 5000),
    ("Alçıpan Levha", "İnce yapı", "adet", 260, 300, 6000),
    ("İç Cephe Boyası 15L", "İnce yapı", "adet", 1900, 50, 800),
    ("Çift Cam", "İnce yapı", "m2", 1450, 50, 1200),
    ("NYM Kablo 3x2.5", "Elektrik", "metre", 48, 1000, 20000),
    ("PPR Boru", "Tesisat", "metre", 62, 500, 10000),
    ("XPS Yalıtım Levhası", "Yalıtım", "m2", 320, 300, 6000),
]

# (tedarikçi, malzeme) -> ekstra fiyat çarpanı: Uludağ çimentoda belirgin ucuz
SPECIAL = {("Uludağ Çimento Ticaret", "Çimento"): 0.86}


# Her tedarikçinin gerçekten sattığı malzemeler
SUPPLIES = {
    "Marmara Yapı Malzemeleri": {"Çimento", "İnşaat Demiri Ø12", "Tuğla", "Kum", "Alçı Sıva",
                                 "Seramik", "Alçıpan Levha", "İç Cephe Boyası 15L"},
    "Uludağ Çimento Ticaret": {"Çimento", "Kum", "Hazır Beton", "Tuğla"},
    "Anadolu Demir Çelik": {"İnşaat Demiri Ø12"},
    "Ege İnşaat Tedarik": {"Çimento", "Hazır Beton", "İnşaat Demiri Ø12", "Tuğla", "Kum", "Kereste",
                           "Alçı Sıva", "Seramik", "Alçıpan Levha", "Çift Cam", "NYM Kablo 3x2.5",
                           "PPR Boru", "XPS Yalıtım Levhası"},
    "Yıldız Hırdavat": {"Alçıpan Levha", "İç Cephe Boyası 15L", "NYM Kablo 3x2.5", "PPR Boru"},
    "Kuzey Boya ve Kimya": {"İç Cephe Boyası 15L", "Alçı Sıva"},
    "Başkent Elektrik Malzemeleri": {"NYM Kablo 3x2.5"},
    "Doğu Tesisat Sanayi": {"PPR Boru", "XPS Yalıtım Levhası"},
    "Akdeniz Seramik": {"Seramik", "Çift Cam"},
    "Sağlam Beton A.Ş.": {"Hazır Beton", "Çimento", "Kum"},
    "Mavi Yalıtım": {"XPS Yalıtım Levhası", "Çift Cam"},
    "Öz Kereste": {"Kereste"},
}


def noisy(value):
    return round(value * random.uniform(0.96, 1.07), 2)


def main():
    with psycopg.connect(
        host="localhost", port=5433, dbname="procurement", user="admin",
        password=os.environ["POSTGRES_PASSWORD"],
    ) as conn, conn.cursor() as cur:
        cur.execute("TRUNCATE expenses, quotes, materials, suppliers, projects RESTART IDENTITY CASCADE")

        project_id, supplier_id, material_id = {}, {}, {}
        for name, city, budget, start, status, _end, _ratio in PROJECTS:
            cur.execute(
                "INSERT INTO projects (name, city, budget, start_date, status) "
                "VALUES (%s, %s, %s, %s, %s) RETURNING id",
                (name, city, budget, start, status),
            )
            project_id[name] = cur.fetchone()[0]
        for name, city, rating, *_ in SUPPLIERS:
            cur.execute(
                "INSERT INTO suppliers (name, city, rating) VALUES (%s, %s, %s) RETURNING id",
                (name, city, rating),
            )
            supplier_id[name] = cur.fetchone()[0]
        for name, category, unit, *_ in MATERIALS:
            cur.execute(
                "INSERT INTO materials (name, category, unit) VALUES (%s, %s, %s) RETURNING id",
                (name, category, unit),
            )
            material_id[name] = cur.fetchone()[0]

        # --- Teklifler: her proje için 8 malzeme, her malzemeye 3-4 tedarikçi ---
        quotes = []
        for pname, _c, _b, start, _s, end, _r in PROJECTS:
            cement = next(m for m in MATERIALS if m[0] == "Çimento")
            others = [m for m in MATERIALS if m is not cement]
            picked = random.sample(others, k=6) + [cement, cement]
            for mname, cat, _u, base, qmin, qmax in picked:
                candidates = [s for s in SUPPLIERS if mname in SUPPLIES[s[0]]]
                chosen = random.sample(candidates, k=min(len(candidates), random.randint(3, 4)))
                group_date = start + timedelta(days=random.randint(0, max(1, (end - start).days - 10)))
                qty = round(random.uniform(qmin, qmax), 2)
                group = []
                for sname, _sc, _rt, factor, days, _cats in chosen:
                    group.append({
                        "supplier": sname,
                        "price": noisy(base * factor * SPECIAL.get((sname, mname), 1.0)),
                        "delivery": max(1, days + random.randint(-1, 3)),
                        "date": min(group_date + timedelta(days=random.randint(0, 7)), TODAY),
                    })
                cheapest = min(group, key=lambda g: g["price"])
                old = group_date < TODAY - timedelta(days=30)
                for g in group:
                    status = "beklemede" if not old else ("kabul" if g is cheapest else "red")
                    quotes.append((
                        supplier_id[g["supplier"]], material_id[mname], project_id[pname],
                        g["price"], qty, g["delivery"], g["date"], status,
                    ))
        cur.executemany(
            "INSERT INTO quotes (supplier_id, material_id, project_id, unit_price, quantity, "
            "delivery_days, quote_date, status) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
            quotes,
        )

        # --- Harcamalar: her projede hedef orana ulaşana kadar ---
        expenses, counter = [], 1
        for pname, _c, budget, start, _s, end, ratio in PROJECTS:
            target, spent, span = budget * ratio, 0.0, (end - start).days
            while spent < target:
                mname, cat, _u, base, qmin, qmax = random.choice(MATERIALS)
                sname, _sc, _rt, factor, _d, _cats = random.choice([s for s in SUPPLIERS if mname in SUPPLIES[s[0]]])
                amount = noisy(base * factor * SPECIAL.get((sname, mname), 1.0) * random.uniform(qmin, qmax) / 4)
                amount = min(amount, round(target - spent, 2))
                if amount < 1000:
                    break
                day = start + timedelta(days=random.randint(0, span))
                expenses.append((
                    project_id[pname], supplier_id[sname], material_id[mname],
                    amount, day, f"FT-{day.year}-{counter:05d}",
                ))
                counter += 1
                spent += amount
        cur.executemany(
            "INSERT INTO expenses (project_id, supplier_id, material_id, amount, expense_date, invoice_no) "
            "VALUES (%s,%s,%s,%s,%s,%s)",
            expenses,
        )
    print(f"Tamam: {len(PROJECTS)} proje, {len(SUPPLIERS)} tedarikçi, {len(MATERIALS)} malzeme, "
          f"{len(quotes)} teklif, {len(expenses)} harcama.")


if __name__ == "__main__":
    main()
