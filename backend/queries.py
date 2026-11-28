"""Hazır sorular: her biri gerçek veritabanında çalışan bir SELECT sorgusu."""

PRESETS = {
    "budget": {
        "title": "Bütçe durumu",
        "description": "Projelerin bütçeye göre harcama oranı (en yüksekten düşüğe).",
        "sql": """
            SELECT p.name AS proje, p.status AS durum, p.budget AS butce,
                   round(sum(e.amount)) AS harcanan,
                   round(100 * sum(e.amount) / p.budget, 1) AS yuzde
            FROM projects p JOIN expenses e ON e.project_id = p.id
            GROUP BY p.id ORDER BY yuzde DESC""",
    },
    "cement": {
        "title": "Çimento: fiyat ve teslimat karşılaştırması",
        "description": "Tedarikçilerin ortalama teklif fiyatı ve teslimat süresi.",
        "sql": """
            SELECT s.name AS tedarikci, round(avg(q.unit_price)) AS ort_fiyat,
                   round(avg(q.delivery_days), 1) AS ort_teslim_gun, count(*) AS teklif_sayisi
            FROM quotes q JOIN suppliers s ON s.id = q.supplier_id
            JOIN materials m ON m.id = q.material_id
            WHERE m.name = 'Çimento' GROUP BY s.name ORDER BY ort_fiyat""",
    },
    "top_suppliers": {
        "title": "En çok harcama yapılan tedarikçiler",
        "description": "Toplam harcamaya göre ilk 5 tedarikçi.",
        "sql": """
            SELECT s.name AS tedarikci, round(sum(e.amount)) AS toplam_harcama,
                   count(*) AS fatura_sayisi
            FROM expenses e JOIN suppliers s ON s.id = e.supplier_id
            GROUP BY s.name ORDER BY toplam_harcama DESC LIMIT 5""",
    },
    "monthly": {
        "title": "Aylık harcama trendi",
        "description": "Tüm projelerin ay bazında toplam harcaması.",
        "sql": """
            SELECT to_char(date_trunc('month', expense_date), 'YYYY-MM') AS ay,
                   round(sum(amount)) AS toplam
            FROM expenses GROUP BY 1 ORDER BY 1""",
    },
    "pending_quotes": {
        "title": "Bekleyen teklifler",
        "description": "Henüz karara bağlanmamış teklifler (en yeniden eskiye).",
        "sql": """
            SELECT p.name AS proje, m.name AS malzeme, s.name AS tedarikci,
                   q.unit_price AS birim_fiyat, q.delivery_days AS teslim_gun,
                   q.quote_date AS tarih
            FROM quotes q JOIN projects p ON p.id = q.project_id
            JOIN materials m ON m.id = q.material_id
            JOIN suppliers s ON s.id = q.supplier_id
            WHERE q.status = 'beklemede' ORDER BY q.quote_date DESC LIMIT 20""",
    },
}
