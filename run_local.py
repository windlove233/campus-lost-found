import os
from getpass import getpass

from mysql.connector import Error

from database import connect_db


DATABASE_ERRORS = {
    1044: "应用账号没有项目数据库权限。",
    1045: "应用账号认证失败。请输入 campus_app 的 MySQL 密码。",
    1049: "找不到 campus_lost_found 数据库。",
    1142: "应用账号缺少账号表的读取权限。请用管理员运行 setup_student_accounts.py。",
    1146: "找不到学生账号表。请用管理员运行 setup_student_accounts.py。",
    2002: "无法连接本机 MySQL，请确认服务已启动。",
    2003: "无法连接本机 MySQL，请确认 3306 端口正在监听。",
}


def main():
    demo = os.environ.get("CAMPUS_COURSE_DEMO") == "1"
    key = "CAMPUS_COURSE_PASSWORD" if demo else "CAMPUS_DB_PASSWORD"
    user = "campus_course_app" if demo else "campus_app"
    if not os.environ.get(key):
        password = getpass(f"MySQL 应用账号 {user} 的密码：")
        if not password:
            raise SystemExit("未输入数据库密码。")
        os.environ[key] = password

    try:
        with connect_db() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) FROM student_accounts")
                account_count = cursor.fetchone()[0]
    except Error as error:
        reason = DATABASE_ERRORS.get(error.errno, "无法读取项目账号库。")
        if demo:
            reason = "请检查课程库、campus_course_app 密码和本机 MySQL 服务。"
        raise SystemExit(f"{reason} MySQL 错误码 {error.errno}。") from None

    print(f"账号库已连接，共 {account_count} 个账号。")
    from app import app

    app.run(host="127.0.0.1", port=5000)


if __name__ == "__main__":
    main()
