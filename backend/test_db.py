from db import run_query

CASES = [
    ("1) Normal sorgu", "SELECT count(*) AS adet FROM expenses"),
    ("2) DELETE", "DELETE FROM expenses"),
    ("3) Çoklu sorgu", "SELECT 1; DROP TABLE expenses"),
    ("4) Gizli yazma (CTE)", "WITH x AS (DELETE FROM expenses RETURNING *) SELECT * FROM x"),
    ("5) Yavaş sorgu", "SELECT pg_sleep(10)"),
    ("6) Çok satır", "SELECT * FROM expenses"),
    ("7) Gerçek soru", """
        SELECT p.name, round(100 * sum(e.amount) / p.budget, 1) AS yuzde
        FROM projects p JOIN expenses e ON e.project_id = p.id
        GROUP BY p.id HAVING sum(e.amount) > p.budget ORDER BY yuzde DESC"""),
]

for title, sql in CASES:
    result = run_query(sql)
    if "error" in result:
        print(f"{title}: REDDEDİLDİ -> {result['error']}")
    else:
        print(f"{title}: OK, {len(result['rows'])} satır, truncated={result['truncated']}")
        if title.startswith("7"):
            print("   ", result["rows"])
