"""Agent değerlendirmesi: her sorunun doğru cevabını SQL ile hesaplar, agent'ın cevabında arar.

Kullanım: python eval_agent.py   (ANTHROPIC_API_KEY ve çalışan veritabanı gerekir; küçük bir API maliyeti vardır)
"""
import json
import re
import sys
from pathlib import Path

from agent import ask_agent
from db import run_query

QUESTIONS = Path(__file__).parent / "evals" / "questions.json"


def norm(text: str) -> str:
    """Boşluk, nokta ve virgülü atar: '72.800.000' ile '72800000' eşleşsin."""
    return re.sub(r"[\s.,]", "", text.lower())


def expected_tokens(rows) -> list[str]:
    tokens = []
    for row in rows:
        for value in row:
            if isinstance(value, (int, float)):
                tokens.append(str(int(value)))
            elif value is not None:
                tokens.append(norm(str(value)))
    return tokens


def main() -> int:
    questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    passed = 0
    for i, item in enumerate(questions, 1):
        truth = run_query(item["truth_sql"])
        if item.get("expect") == "no_data":
            if "error" in truth or truth["rows"][0][0] != 0:
                print(f"[{i}] ATLANDI (verinin gerçekten olmadığı doğrulanamadı): {item['question']}")
                continue
            answer = ask_agent(item["question"])["answer"]
            says_none = any(w in answer.lower() for w in ("bulunam", "yok", "mevcut değil", "kayıt"))
            invented = re.search(r"\d{6,}", norm(answer))
            if says_none and not invented:
                passed += 1
                print(f"[{i}] DOĞRU:  {item['question']}  (veri yok denildi)")
            else:
                print(f"[{i}] HATALI: {item['question']}\n     cevap: {answer[:200]!r}")
            continue
        if "error" in truth or not truth["rows"]:
            print(f"[{i}] ATLANDI (doğru cevap hesaplanamadı): {item['question']}")
            continue
        tokens = expected_tokens(truth["rows"])
        answer = ask_agent(item["question"])["answer"]
        missing = [t for t in tokens if t not in norm(answer)]
        if missing:
            print(f"[{i}] HATALI: {item['question']}\n     eksik: {missing}\n     cevap: {answer[:200]!r}")
        else:
            passed += 1
            print(f"[{i}] DOĞRU:  {item['question']}")
    print(f"\nSonuç: {passed}/{len(questions)} doğru")
    return 0 if passed == len(questions) else 1


if __name__ == "__main__":
    sys.exit(main())
