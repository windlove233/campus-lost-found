import argparse
import json
import os
from getpass import getpass
from pathlib import Path
from secrets import token_urlsafe

import mysql.connector
from werkzeug.security import check_password_hash, generate_password_hash


ROOT = Path(__file__).resolve().parent
TEST_ACCOUNTS = ROOT / "data" / "student-accounts.local.json"
DATABASE = "campus_lost_found"


def prepare_test_accounts(path: Path = TEST_ACCOUNTS) -> list[dict]:
    path.parent.mkdir(exist_ok=True, parents=True)
    try:
        with path.open("x", encoding="utf-8") as file:
            accounts = [
                {
                    "student_no": str(9900000000 + index),
                    "nickname": f"测试同学 {index:02d}",
                    "password": token_urlsafe(15),
                }
                for index in range(1, 11)
            ]
            json.dump(accounts, file, indent=2, ensure_ascii=False)
            file.write("\n")
            return accounts
    except FileExistsError:
        return json.loads(path.read_text(encoding="utf-8"))


def install_accounts(connection, accounts: list[dict]):
    schema = (ROOT / "schema.sql").read_text(encoding="utf-8")
    with connection.cursor() as cursor:
        for statement in schema.split(";"):
            if statement.strip():
                cursor.execute(statement)
        cursor.execute("""
            SELECT COUNT(*) FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE()
                AND TABLE_NAME = 'found_items' AND COLUMN_NAME = 'author_id'
        """)
        if not cursor.fetchone()[0]:
            cursor.execute("ALTER TABLE found_items ADD COLUMN author_id BIGINT UNSIGNED NULL")
        cursor.execute("""
            SELECT COUNT(*) FROM information_schema.KEY_COLUMN_USAGE
            WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'found_items'
                AND COLUMN_NAME = 'author_id' AND REFERENCED_TABLE_NAME = 'student_accounts'
                AND REFERENCED_COLUMN_NAME = 'id'
        """)
        if not cursor.fetchone()[0]:
            cursor.execute("""
                ALTER TABLE found_items ADD CONSTRAINT fk_found_author
                    FOREIGN KEY (author_id) REFERENCES student_accounts (id)
            """)
        cursor.execute("""
            GRANT SELECT, UPDATE (nickname) ON campus_lost_found.student_accounts
            TO 'campus_app'@'localhost'
        """)
        for entry in accounts:
            cursor.execute(
                "SELECT password_hash FROM student_accounts WHERE student_no = %s",
                (entry["student_no"],),
            )
            existing = cursor.fetchone()
            if existing:
                if not check_password_hash(existing[0], entry["password"]):
                    raise ValueError(f"学号 {entry['student_no']} 已存在，但与本机测试凭据不一致。")
                continue
            cursor.execute(
                "INSERT INTO student_accounts (student_no, nickname, password_hash) VALUES (%s, %s, %s)",
                (entry["student_no"], entry["nickname"], generate_password_hash(entry["password"])),
            )
    connection.commit()


def main():
    parser = argparse.ArgumentParser(description="升级 MySQL 账号表并导入 10 个本地测试账号")
    parser.add_argument("--user", default="root", help="具备建表和授权权限的 MySQL 管理账号")
    parser.add_argument("--port", type=int, default=3306)
    parser.add_argument("--generate-only", action="store_true", help="只生成本机测试账号文件")
    args = parser.parse_args()
    accounts = prepare_test_accounts()
    if args.generate_only:
        print(f"已准备 {len(accounts)} 个测试账号的本地凭据。")
        return
    try:
        password = os.environ.get("CAMPUS_DB_ADMIN_PASSWORD") or getpass("MySQL 管理账号密码：")
        with mysql.connector.connect(
            host="127.0.0.1", port=args.port, user=args.user, password=password,
            database=DATABASE, use_pure=True, connection_timeout=5,
        ) as connection:
            install_accounts(connection, accounts)
    except (mysql.connector.Error, ValueError) as error:
        parser.error(str(error))
    print(f"MySQL 账号表已就绪，可使用 {len(accounts)} 个测试账号。凭据：{TEST_ACCOUNTS}")


if __name__ == "__main__":
    main()
