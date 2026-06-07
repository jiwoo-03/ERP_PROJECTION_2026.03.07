import sqlite3
import pandas as pd
from pathlib import Path
from datetime import date, timedelta
import random

DB_PATH = Path(__file__).parent / "erp.db"


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def df_query(sql: str, params=None) -> pd.DataFrame:
    conn = get_conn()
    try:
        if params:
            return pd.read_sql_query(sql, conn, params=params)
        return pd.read_sql_query(sql, conn)
    finally:
        conn.close()


def execute(sql: str, params=None):
    conn = get_conn()
    try:
        if params:
            conn.execute(sql, params)
        else:
            conn.execute(sql)
        conn.commit()
    finally:
        conn.close()


def executemany(sql: str, params_list):
    conn = get_conn()
    try:
        conn.executemany(sql, params_list)
        conn.commit()
    finally:
        conn.close()


# ── 테이블 생성 ─────────────────────────────────────────────────────────────────
_DDL = """
CREATE TABLE IF NOT EXISTS vendors (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    company_name    TEXT NOT NULL,
    industry        TEXT,
    contact_person  TEXT,
    phone           TEXT,
    email           TEXT,
    supplied_items  TEXT,
    grade           TEXT CHECK(grade IN ('A','B','C')),
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS purchase_orders (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    po_number     TEXT UNIQUE NOT NULL,
    vendor_name   TEXT NOT NULL,
    item_name     TEXT NOT NULL,
    quantity      INTEGER NOT NULL,
    unit_price    REAL NOT NULL,
    total_amount  REAL NOT NULL,
    delivery_date DATE,
    manager       TEXT,
    status        TEXT DEFAULT '대기' CHECK(status IN ('대기','승인','완료','취소')),
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS inventory (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    item_code     TEXT UNIQUE NOT NULL,
    item_name     TEXT NOT NULL,
    category      TEXT,
    current_stock INTEGER DEFAULT 0,
    safety_stock  INTEGER DEFAULT 0,
    unit_price    REAL DEFAULT 0,
    unit          TEXT DEFAULT '개',
    last_updated  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS cost_history (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    item_name     TEXT NOT NULL,
    vendor_name   TEXT,
    unit_price    REAL NOT NULL,
    quantity      INTEGER,
    total_amount  REAL,
    purchase_date DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS stock_movements (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    movement_date       DATE NOT NULL,
    movement_type       TEXT CHECK(movement_type IN ('입고','출고')),
    item_name           TEXT NOT NULL,
    quantity            INTEGER NOT NULL,
    source_destination  TEXT,
    manager             TEXT,
    notes               TEXT,
    created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS bom (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    product_name          TEXT NOT NULL,
    material_name         TEXT NOT NULL,
    required_qty_per_unit REAL NOT NULL,
    current_stock         REAL DEFAULT 0,
    lead_time_days        INTEGER DEFAULT 0,
    unit                  TEXT DEFAULT '개'
);
"""


def _insert_sample_data(conn: sqlite3.Connection):
    c = conn.cursor()

    # ── 협력사 ──────────────────────────────────────────────────────────────────
    if c.execute("SELECT COUNT(*) FROM vendors").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO vendors (company_name,industry,contact_person,phone,email,supplied_items,grade) VALUES (?,?,?,?,?,?,?)",
            [
                ("(주)한국정밀",  "기계부품", "김철수", "02-1234-5678",  "ks@hanprecision.co.kr",  "볼트,너트,베어링",       "A"),
                ("(주)삼성부품",  "전자부품", "이영희", "031-234-5678", "yh@samsungparts.co.kr",  "PCB기판,센서,커넥터",     "A"),
                ("(주)대한전자",  "전자부품", "박민수", "032-345-6789", "ms@daehaneelect.co.kr",  "모터,제어기,배터리",      "B"),
                ("(주)현대소재",  "원소재",   "최지현", "051-456-7890", "jh@hdmaterial.co.kr",   "알루미늄,스틸,고무",      "B"),
                ("(주)LG부품",   "전자부품", "정상훈", "02-567-8901",  "sh@lgparts.co.kr",       "케이블,커넥터,스위치",    "C"),
            ],
        )

    # ── 재고 현황 ────────────────────────────────────────────────────────────────
    if c.execute("SELECT COUNT(*) FROM inventory").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO inventory (item_code,item_name,category,current_stock,safety_stock,unit_price,unit) VALUES (?,?,?,?,?,?,?)",
            [
                ("ITM-001", "볼트 M8",        "기계부품", 450,  200,  15,    "개"),
                ("ITM-002", "너트 M8",        "기계부품", 180,  300,   8,    "개"),   # 안전재고 미달
                ("ITM-003", "알루미늄 플레이트", "원소재",  35,   20,  5500,  "장"),
                ("ITM-004", "PCB 기판",       "전자부품", 80,   50,  12000,  "개"),
                ("ITM-005", "DC 모터 12V",    "전자부품", 15,   30,  25000,  "개"),   # 안전재고 미달
                ("ITM-006", "볼베어링 6205",  "기계부품", 120,  100,  3500,  "개"),
                ("ITM-007", "온도 센서",      "전자부품", 55,   40,   8000,  "개"),
                ("ITM-008", "USB 케이블",     "전자부품", 200,  100,  2500,  "개"),
                ("ITM-009", "압축 스프링",    "기계부품", 25,   50,   1200,  "개"),   # 안전재고 미달
                ("ITM-010", "고무 패킹",      "소모품",   300,  150,   500,  "개"),
            ],
        )

    # ── 구매 발주 ────────────────────────────────────────────────────────────────
    if c.execute("SELECT COUNT(*) FROM purchase_orders").fetchone()[0] == 0:
        today = date.today()
        conn.executemany(
            """INSERT INTO purchase_orders
               (po_number,vendor_name,item_name,quantity,unit_price,total_amount,delivery_date,manager,status)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            [
                ("PO-20260101-001", "(주)한국정밀", "볼트 M8",        500, 15,    7500,      today-timedelta(30), "홍길동", "완료"),
                ("PO-20260115-001", "(주)현대소재", "알루미늄 플레이트", 50, 5500, 275000,   today-timedelta(15), "김민준", "완료"),
                ("PO-20260201-001", "(주)삼성부품", "PCB 기판",       100, 12000, 1200000,  today-timedelta(10), "이수진", "승인"),
                ("PO-20260210-001", "(주)대한전자", "DC 모터 12V",     30, 25000, 750000,   today+timedelta(5),  "박지영", "승인"),
                ("PO-20260215-001", "(주)한국정밀", "너트 M8",         500, 8,    4000,      today+timedelta(3),  "홍길동", "대기"),
                ("PO-20260220-001", "(주)LG부품",  "USB 케이블",      100, 2500, 250000,   today+timedelta(7),  "최현우", "대기"),
                ("PO-20260220-002", "(주)한국정밀", "압축 스프링",     100, 1200, 120000,   today+timedelta(10), "김민준", "대기"),
                ("PO-20260101-002", "(주)현대소재", "고무 패킹",       200, 500,  100000,   today-timedelta(25), "이수진", "취소"),
            ],
        )

    # ── 단가 이력 ────────────────────────────────────────────────────────────────
    if c.execute("SELECT COUNT(*) FROM cost_history").fetchone()[0] == 0:
        today = date.today()
        base_prices = [
            ("볼트 M8",        "(주)한국정밀", 15),
            ("너트 M8",        "(주)한국정밀", 8),
            ("알루미늄 플레이트", "(주)현대소재", 5500),
            ("PCB 기판",       "(주)삼성부품", 12000),
            ("DC 모터 12V",    "(주)대한전자", 25000),
        ]
        rows = []
        random.seed(42)
        for i in range(12):
            purchase_date = (today - timedelta(days=30 * (11 - i))).strftime("%Y-%m-%d")
            for item, vendor, base in base_prices:
                price = round(base * (1 + random.uniform(-0.05, 0.08)))
                qty   = random.randint(50, 500)
                rows.append((item, vendor, price, qty, price * qty, purchase_date))
        conn.executemany(
            "INSERT INTO cost_history (item_name,vendor_name,unit_price,quantity,total_amount,purchase_date) VALUES (?,?,?,?,?,?)",
            rows,
        )

    # ── 입출고 기록 ──────────────────────────────────────────────────────────────
    if c.execute("SELECT COUNT(*) FROM stock_movements").fetchone()[0] == 0:
        today = date.today()
        items    = ["볼트 M8", "너트 M8", "알루미늄 플레이트", "PCB 기판", "DC 모터 12V", "볼베어링 6205"]
        managers = ["홍길동", "김민준", "이수진", "박지영"]
        rows = []
        random.seed(7)
        for i in range(30):
            day = (today - timedelta(days=i)).strftime("%Y-%m-%d")
            rows.append((day, "입고", random.choice(items), random.randint(20, 200), "(주)한국정밀", random.choice(managers), "정기 입고"))
            rows.append((day, "출고", random.choice(items), random.randint(5,  80),  "생산1팀",       random.choice(managers), "생산 출고"))
        conn.executemany(
            "INSERT INTO stock_movements (movement_date,movement_type,item_name,quantity,source_destination,manager,notes) VALUES (?,?,?,?,?,?,?)",
            rows,
        )

    # ── BOM ──────────────────────────────────────────────────────────────────────
    if c.execute("SELECT COUNT(*) FROM bom").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO bom (product_name,material_name,required_qty_per_unit,current_stock,lead_time_days,unit) VALUES (?,?,?,?,?,?)",
            [
                ("자동화 모듈 A", "볼트 M8",        8, 450, 3,  "개"),
                ("자동화 모듈 A", "너트 M8",        8, 180, 3,  "개"),
                ("자동화 모듈 A", "알루미늄 플레이트", 2, 35, 7,  "장"),
                ("자동화 모듈 A", "DC 모터 12V",    1,  15, 14, "개"),
                ("자동화 모듈 A", "볼베어링 6205",  2, 120, 5,  "개"),
                ("제어 패널 B",  "PCB 기판",       1,  80, 10, "개"),
                ("제어 패널 B",  "온도 센서",      2,  55, 7,  "개"),
                ("제어 패널 B",  "USB 케이블",     1, 200, 3,  "개"),
                ("제어 패널 B",  "고무 패킹",      4, 300, 2,  "개"),
            ],
        )

    conn.commit()


def init_db():
    conn = get_conn()
    try:
        conn.executescript(_DDL)
        _insert_sample_data(conn)
    finally:
        conn.close()
