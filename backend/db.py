"""Agent'ın veritabanına eriştiği tek nokta: tüm sorgular buradan geçer."""
import json
import os
import re
import time
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

MAX_ROWS = 100
LOG_FILE = ROOT / "logs" / "queries.jsonl"
FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|truncate|grant|revoke|copy|into)\b", re.I
)


class UnsafeQuery(ValueError):
    """Sorgu çalıştırılmadan önce reddedildi."""


def validate(sql: str) -> str:
    cleaned = sql.strip().rstrip(";").strip()
    if ";" in cleaned:
        raise UnsafeQuery("Tek seferde yalnızca bir sorgu çalıştırılabilir.")
    if not re.match(r"(select|with)\b", cleaned, re.I):
        raise UnsafeQuery("Yalnızca SELECT sorgularına izin verilir.")
    match = FORBIDDEN.search(cleaned)
    if match:
        raise UnsafeQuery(f"Yasak ifade bulundu: {match.group(0).upper()}")
    return cleaned


def _jsonable(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


def _log(entry: dict) -> None:
    LOG_FILE.parent.mkdir(exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def run_query(sql: str) -> dict:
    """Sorguyu doğrular, salt-okunur kullanıcıyla çalıştırır, sonucu sınırlar."""
    started = time.perf_counter()
    entry = {"time": datetime.now().isoformat(timespec="seconds"), "sql": sql}
    try:
        cleaned = validate(sql)
        with psycopg.connect(
            host="localhost",
            port=int(os.getenv("DB_PORT", "5433")),
            dbname="procurement",
            user="agent_ro",
            password=os.environ["READONLY_PASSWORD"],
            connect_timeout=5,
        ) as conn:
            conn.read_only = True
            with conn.cursor() as cur:
                cur.execute(cleaned)
                columns = [d.name for d in cur.description]
                rows = cur.fetchmany(MAX_ROWS + 1)

        truncated = len(rows) > MAX_ROWS
        rows = rows[:MAX_ROWS]
        entry.update(ok=True, row_count=len(rows), truncated=truncated)
        return {
            "columns": columns,
            "rows": [[_jsonable(v) for v in row] for row in rows],
            "truncated": truncated,
        }
    except (UnsafeQuery, psycopg.Error) as exc:
        message = str(exc).strip().splitlines()[0]
        entry.update(ok=False, error=message)
        return {"error": message}
    finally:
        entry["ms"] = round((time.perf_counter() - started) * 1000)
        _log(entry)
