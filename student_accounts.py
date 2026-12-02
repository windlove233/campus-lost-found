from database import connect_db


def get_login_account(student_no: str):
    with connect_db() as connection:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT id, password_hash FROM student_accounts WHERE student_no = %s",
                (student_no,),
            )
            return cursor.fetchone()


def get_account(account_id: int):
    with connect_db() as connection:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT id, student_no, nickname FROM student_accounts WHERE id = %s",
                (account_id,),
            )
            return cursor.fetchone()


def update_nickname(account_id: int, nickname: str):
    with connect_db() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE student_accounts SET nickname = %s WHERE id = %s",
                (nickname, account_id),
            )
        connection.commit()
