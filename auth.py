"""사용자 인증 및 계정 관리"""

import hashlib
import secrets
from typing import Optional

import database as db

ROLE_ADMIN = "admin"
ROLE_STAFF = "staff"
ROLE_LABELS = {ROLE_ADMIN: "관리소장", ROLE_STAFF: "관리직원"}


def _hash_password(password: str, salt: str) -> str:
    return hashlib.sha256(f"{salt}{password}".encode()).hexdigest()


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    return f"{salt}${_hash_password(password, salt)}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, digest = stored.split("$", 1)
    except ValueError:
        return False
    return secrets.compare_digest(_hash_password(password, salt), digest)


def ensure_default_admin() -> None:
    with db.get_connection() as conn:
        count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if count == 0:
            now = db._now()
            conn.execute(
                """
                INSERT INTO users
                    (username, password_hash, display_name, role, is_active, created_at)
                VALUES (?, ?, ?, ?, 1, ?)
                """,
                ("admin", hash_password("admin123"), "관리소장", ROLE_ADMIN, now),
            )


def authenticate(username: str, password: str) -> Optional[dict]:
    with db.get_connection() as conn:
        row = conn.execute(
            """
            SELECT * FROM users
            WHERE username = ? AND is_active = 1
            """,
            (username.strip(),),
        ).fetchone()
        if row and verify_password(password, row["password_hash"]):
            return dict(row)
    return None


def list_users() -> list[dict]:
    with db.get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, username, display_name, role, is_active, created_at
            FROM users
            ORDER BY role DESC, display_name
            """
        ).fetchall()
        return [dict(r) for r in rows]


def create_user(
    username: str,
    password: str,
    display_name: str,
    role: str = ROLE_STAFF,
) -> tuple[bool, str]:
    username = username.strip()
    display_name = display_name.strip()
    if not username or not password or not display_name:
        return False, "모든 항목을 입력해 주세요."
    if len(password) < 4:
        return False, "비밀번호는 4자 이상이어야 합니다."
    try:
        with db.get_connection() as conn:
            conn.execute(
                """
                INSERT INTO users
                    (username, password_hash, display_name, role, is_active, created_at)
                VALUES (?, ?, ?, ?, 1, ?)
                """,
                (username, hash_password(password), display_name, role, db._now()),
            )
        return True, f"'{display_name}' 계정이 생성되었습니다."
    except Exception:
        return False, "이미 사용 중인 아이디입니다."


def update_user(
    user_id: int,
    display_name: str,
    role: str,
    is_active: bool,
    new_password: str = "",
) -> tuple[bool, str]:
    display_name = display_name.strip()
    if not display_name:
        return False, "이름을 입력해 주세요."
    with db.get_connection() as conn:
        if new_password:
            if len(new_password) < 4:
                return False, "비밀번호는 4자 이상이어야 합니다."
            conn.execute(
                """
                UPDATE users
                SET display_name = ?, role = ?, is_active = ?, password_hash = ?
                WHERE id = ?
                """,
                (
                    display_name,
                    role,
                    1 if is_active else 0,
                    hash_password(new_password),
                    user_id,
                ),
            )
        else:
            conn.execute(
                """
                UPDATE users
                SET display_name = ?, role = ?, is_active = ?
                WHERE id = ?
                """,
                (display_name, role, 1 if is_active else 0, user_id),
            )
    return True, "계정 정보가 수정되었습니다."


def change_password(user_id: int, old_password: str, new_password: str) -> tuple[bool, str]:
    if len(new_password) < 4:
        return False, "새 비밀번호는 4자 이상이어야 합니다."
    with db.get_connection() as conn:
        row = conn.execute("SELECT password_hash FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row or not verify_password(old_password, row["password_hash"]):
            return False, "현재 비밀번호가 올바르지 않습니다."
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (hash_password(new_password), user_id),
        )
    return True, "비밀번호가 변경되었습니다."


def is_admin(user: dict) -> bool:
    return user.get("role") == ROLE_ADMIN
