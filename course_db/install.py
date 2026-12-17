"""Install the coursework in a separate, new local database."""
from getpass import getpass
from pathlib import Path
import secrets

import mysql.connector
from werkzeug.security import generate_password_hash

ROOT = Path(__file__).resolve().parents[1]


def install(connection):
    # CREATE DATABASE deliberately fails if the name already exists.
    with connection.cursor() as cur:
        for filename in ('init.sql', 'grants.sql'):
            for stmt in (ROOT / 'course_db' / filename).read_text(encoding='utf8').split(';'):
                if stmt.strip():
                    cur.execute(stmt)
                    if cur.with_rows:
                        generated = cur.fetchone()[2]
                        print("请本地保存课程库应用密码，启动时输入，不要投屏。", generated)
        for num, nick in [('880001', '小周'), ('880002', '小林')]:
            password = secrets.token_urlsafe(9)
            cur.execute("INSERT INTO student_accounts(student_no,nickname,password_hash) VALUES (%s,%s,%s)",
                        (num,nick,generate_password_hash(password)))
            print("请本地保存测试学号与随机密码", num, password)
    connection.commit()


if __name__ == '__main__':
    with mysql.connector.connect(host="127.0.0.1", user="root", use_pure=True,
                                 password=getpass("本机 MySQL 管理密码：")) as db:
        install(db)
