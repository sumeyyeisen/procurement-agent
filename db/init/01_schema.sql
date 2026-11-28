CREATE TABLE projects (
    id          INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name        TEXT NOT NULL,
    city        TEXT NOT NULL,
    budget      NUMERIC(14,2) NOT NULL CHECK (budget > 0),
    start_date  DATE NOT NULL,
    status      TEXT NOT NULL DEFAULT 'aktif'
                CHECK (status IN ('aktif', 'tamamlandi', 'durduruldu'))
);

CREATE TABLE suppliers (
    id      INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name    TEXT NOT NULL UNIQUE,
    city    TEXT NOT NULL,
    rating  NUMERIC(2,1) CHECK (rating BETWEEN 1 AND 5)
);

CREATE TABLE materials (
    id        INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name      TEXT NOT NULL UNIQUE,
    category  TEXT NOT NULL,
    unit      TEXT NOT NULL
);

CREATE TABLE quotes (
    id             INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    supplier_id    INT NOT NULL REFERENCES suppliers(id),
    material_id    INT NOT NULL REFERENCES materials(id),
    project_id     INT NOT NULL REFERENCES projects(id),
    unit_price     NUMERIC(12,2) NOT NULL CHECK (unit_price > 0),
    quantity       NUMERIC(12,2) NOT NULL CHECK (quantity > 0),
    delivery_days  INT NOT NULL CHECK (delivery_days >= 0),
    quote_date     DATE NOT NULL,
    status         TEXT NOT NULL DEFAULT 'beklemede'
                   CHECK (status IN ('beklemede', 'kabul', 'red'))
);

CREATE TABLE expenses (
    id            INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    project_id    INT NOT NULL REFERENCES projects(id),
    supplier_id   INT NOT NULL REFERENCES suppliers(id),
    material_id   INT NOT NULL REFERENCES materials(id),
    amount        NUMERIC(14,2) NOT NULL CHECK (amount > 0),
    expense_date  DATE NOT NULL,
    invoice_no    TEXT
);

CREATE INDEX idx_expenses_project_date ON expenses (project_id, expense_date);
CREATE INDEX idx_quotes_material ON quotes (material_id);
