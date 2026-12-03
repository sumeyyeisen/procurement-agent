"""validate() birim testleri: veritabanı gerekmez."""
import pytest

from db import UnsafeQuery, validate

VALID = [
    "SELECT 1",
    "select * from projects",
    "  \n SELECT 1 \n ",
    "WITH x AS (SELECT 1 AS a) SELECT * FROM x",
    "SELECT p.name, sum(e.amount) FROM projects p JOIN expenses e ON e.project_id = p.id GROUP BY p.name",
]

UNSAFE = [
    "DELETE FROM expenses",
    "delete from expenses",
    "INSERT INTO suppliers (name, city) VALUES ('x','y')",
    "UPDATE projects SET budget = 1",
    "DROP TABLE expenses",
    "TRUNCATE expenses",
    "SELECT 1; DROP TABLE expenses",
    "WITH x AS (DELETE FROM expenses RETURNING *) SELECT * FROM x",
    "SELECT * INTO yeni_tablo FROM expenses",
]


@pytest.mark.parametrize("sql", VALID)
def test_valid_queries_pass(sql):
    assert validate(sql)


@pytest.mark.parametrize("sql", UNSAFE)
def test_unsafe_queries_are_rejected(sql):
    with pytest.raises(UnsafeQuery):
        validate(sql)


def test_trailing_semicolon_is_stripped():
    assert validate("SELECT 1;") == "SELECT 1"


def test_known_limitation_keyword_inside_string_is_rejected():
    """Bilinen ödünleşim: zararsız bir metin değeri de reddedilir.
    Yanlış reddetmek, yanlış kabul etmekten iyidir; asıl garanti veritabanındadır."""
    with pytest.raises(UnsafeQuery):
        validate("SELECT * FROM projects WHERE name = 'update'")
