"""Haftalık rapor: SQL + kural tabanlı Türkçe özetler (LLM kullanmaz)."""
from db import run_query


def _rows(sql: str) -> list[dict]:
    result = run_query(sql)
    if "error" in result:
        raise RuntimeError(result["error"])
    return [dict(zip(result["columns"], row)) for row in result["rows"]]


def tl(value: float) -> str:
    return f"{value:,.0f}".replace(",", ".")


def build_report() -> dict:
    kpi = _rows("""
        SELECT (SELECT count(*) FROM projects WHERE status = 'aktif') AS aktif_proje,
               (SELECT round(sum(amount)) FROM expenses) AS toplam_harcama,
               (SELECT count(*) FROM quotes WHERE status = 'beklemede') AS bekleyen_teklif,
               (SELECT max(expense_date) FROM expenses) AS veri_tarihi""")[0]

    risk = _rows("""
        SELECT p.name AS proje, p.budget AS butce, round(sum(e.amount)) AS harcanan,
               round(100 * sum(e.amount) / p.budget, 1) AS yuzde
        FROM projects p JOIN expenses e ON e.project_id = p.id
        WHERE p.status = 'aktif'
        GROUP BY p.id HAVING sum(e.amount) >= 0.95 * p.budget
        ORDER BY yuzde DESC""")

    suppliers = _rows("""
        SELECT s.name AS tedarikci, round(sum(e.amount)) AS toplam
        FROM expenses e JOIN suppliers s ON s.id = e.supplier_id
        WHERE e.expense_date > (SELECT max(expense_date) FROM expenses) - 30
        GROUP BY s.name ORDER BY toplam DESC LIMIT 3""")

    pending = _rows("""
        SELECT DISTINCT ON (q.project_id, q.material_id)
               p.name AS proje, m.name AS malzeme, s.name AS en_ucuz_tedarikci,
               q.unit_price AS fiyat, q.delivery_days AS gun
        FROM quotes q JOIN projects p ON p.id = q.project_id
        JOIN materials m ON m.id = q.material_id
        JOIN suppliers s ON s.id = q.supplier_id
        WHERE q.status = 'beklemede'
        ORDER BY q.project_id, q.material_id, q.unit_price""")

    insights = []
    for r in risk:
        if r["yuzde"] > 100:
            fazla = r["harcanan"] - r["butce"]
            insights.append(
                f"{r['proje']} bütçeyi %{round(r['yuzde'] - 100, 1)} aştı ({tl(fazla)} TL fazla harcama).")
        else:
            insights.append(
                f"{r['proje']} bütçenin %{r['yuzde']}'ini kullandı, aşım riski var.")
    if suppliers:
        top = suppliers[0]
        insights.append(
            f"Son 30 günde en çok harcama {top['tedarikci']} ile yapıldı ({tl(top['toplam'])} TL).")
    if pending:
        insights.append(f"{len(pending)} malzeme kalemi için karar bekleyen teklif var.")

    return {"kpi": kpi, "risk": risk, "suppliers": suppliers,
            "pending": pending, "insights": insights}
