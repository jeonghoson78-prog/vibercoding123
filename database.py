"""아파트 업무일지 데이터베이스 모듈"""

import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).parent / "data" / "apartment_log.db"


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _migrate(conn: sqlite3.Connection) -> None:
    cols = {row[1] for row in conn.execute("PRAGMA table_info(daily_logs)").fetchall()}
    if "created_by_id" not in cols:
        conn.execute("ALTER TABLE daily_logs ADD COLUMN created_by_id INTEGER")

    cols = {row[1] for row in conn.execute("PRAGMA table_info(household_visits)").fetchall()}
    if "created_by_id" not in cols:
        conn.execute("ALTER TABLE household_visits ADD COLUMN created_by_id INTEGER")


def init_db() -> None:
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                display_name TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'staff',
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS daily_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                log_date TEXT NOT NULL UNIQUE,
                common_work TEXT,
                staff_education TEXT,
                director_instructions TEXT,
                writer TEXT,
                created_by_id INTEGER,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS household_visits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dong TEXT NOT NULL,
                ho TEXT NOT NULL,
                visit_date TEXT NOT NULL,
                visit_type TEXT,
                content TEXT NOT NULL,
                visitor_name TEXT,
                notes TEXT,
                created_by_id INTEGER,
                created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_visits_dong_ho
                ON household_visits(dong, ho);
            CREATE INDEX IF NOT EXISTS idx_visits_date
                ON household_visits(visit_date);
            """
        )
        _migrate(conn)


def save_daily_log(
    log_date: date,
    common_work: str,
    staff_education: str,
    director_instructions: str,
    writer: str = "",
    created_by_id: Optional[int] = None,
) -> None:
    date_str = log_date.isoformat()
    now = _now()
    with get_connection() as conn:
        existing = conn.execute(
            "SELECT id FROM daily_logs WHERE log_date = ?", (date_str,)
        ).fetchone()
        if existing:
            conn.execute(
                """
                UPDATE daily_logs
                SET common_work = ?, staff_education = ?,
                    director_instructions = ?, writer = ?, updated_at = ?
                WHERE log_date = ?
                """,
                (
                    common_work,
                    staff_education,
                    director_instructions,
                    writer,
                    now,
                    date_str,
                ),
            )
        else:
            conn.execute(
                """
                INSERT INTO daily_logs
                    (log_date, common_work, staff_education,
                     director_instructions, writer, created_by_id,
                     created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    date_str,
                    common_work,
                    staff_education,
                    director_instructions,
                    writer,
                    created_by_id,
                    now,
                    now,
                ),
            )


def get_daily_log(log_date: date) -> Optional[dict]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM daily_logs WHERE log_date = ?",
            (log_date.isoformat(),),
        ).fetchone()
        return dict(row) if row else None


def list_daily_logs(
    limit: int = 30,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> list[dict]:
    query = "SELECT * FROM daily_logs WHERE 1=1"
    params: list = []

    if start_date:
        query += " AND log_date >= ?"
        params.append(start_date.isoformat())
    if end_date:
        query += " AND log_date <= ?"
        params.append(end_date.isoformat())

    query += " ORDER BY log_date DESC LIMIT ?"
    params.append(limit)

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]


def add_household_visit(
    dong: str,
    ho: str,
    visit_date: date,
    visit_type: str,
    content: str,
    visitor_name: str = "",
    notes: str = "",
    created_by_id: Optional[int] = None,
) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO household_visits
                (dong, ho, visit_date, visit_type, content,
                 visitor_name, notes, created_by_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                dong.strip(),
                ho.strip(),
                visit_date.isoformat(),
                visit_type,
                content,
                visitor_name,
                notes,
                created_by_id,
                _now(),
            ),
        )


def get_visits_by_household(dong: str, ho: str) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM household_visits
            WHERE dong = ? AND ho = ?
            ORDER BY visit_date DESC, id DESC
            """,
            (dong.strip(), ho.strip()),
        ).fetchall()
        return [dict(r) for r in rows]


def get_visits_by_date(visit_date: date) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM household_visits
            WHERE visit_date = ?
            ORDER BY dong, ho
            """,
            (visit_date.isoformat(),),
        ).fetchall()
        return [dict(r) for r in rows]


def list_all_households() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT dong, ho, COUNT(*) as visit_count,
                   MAX(visit_date) as last_visit
            FROM household_visits
            GROUP BY dong, ho
            ORDER BY CAST(dong AS INTEGER), CAST(ho AS INTEGER)
            """
        ).fetchall()
        return [dict(r) for r in rows]


def search_visits(
    dong: str = "",
    ho: str = "",
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> list[dict]:
    query = "SELECT * FROM household_visits WHERE 1=1"
    params: list = []

    if dong:
        query += " AND dong = ?"
        params.append(dong.strip())
    if ho:
        query += " AND ho = ?"
        params.append(ho.strip())
    if start_date:
        query += " AND visit_date >= ?"
        params.append(start_date.isoformat())
    if end_date:
        query += " AND visit_date <= ?"
        params.append(end_date.isoformat())

    query += " ORDER BY visit_date DESC, dong, ho"

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]
