import json
import os

import mysql.connector


def connect_db():
    demo = os.environ.get("CAMPUS_COURSE_DEMO") == "1"
    return mysql.connector.connect(
        host="127.0.0.1",
        port=3306,
        user="campus_course_app" if demo else "campus_app",
        password=os.environ["CAMPUS_COURSE_PASSWORD" if demo else "CAMPUS_DB_PASSWORD"],
        database="campus_course_demo" if demo else "campus_lost_found",
        use_pure=True,
    )


def insert_found_item(
    connection, photo_name: str, photo_clues: dict, embedding: bytes,
    *, author_id: int, found_on=None, found_area=None, pickup_area=None, contact_info=None,
) -> int:
    sql = """
        INSERT INTO found_items
            (photo_name, photo_clues, image_embedding, found_on, found_area, author_id, pickup_area, contact_info)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """
    with connection.cursor(prepared=True) as cursor:
        cursor.execute(
            sql, (photo_name, json.dumps(photo_clues), embedding, found_on, found_area, author_id, pickup_area, contact_info)
        )
        return cursor.lastrowid


def list_found_items():
    sql = """
        SELECT f.id, f.description, f.found_on, f.found_area, f.image_embedding,
               f.author_id, a.nickname AS author_nickname
        FROM found_items AS f
        LEFT JOIN student_accounts AS a ON a.id = f.author_id
        WHERE f.deleted_at IS NULL
        ORDER BY f.id DESC
    """
    with connect_db() as connection:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(sql)
            return cursor.fetchall()


def list_recent_found_items():
    sql = """
        SELECT f.id, f.description, f.found_on, f.found_area,
               f.author_id, a.nickname AS author_nickname
        FROM found_items AS f
        LEFT JOIN student_accounts AS a ON a.id = f.author_id
        WHERE f.deleted_at IS NULL
        ORDER BY f.id DESC
        LIMIT 6
    """
    with connect_db() as connection:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(sql)
            return cursor.fetchall()


def get_found_photo_name(item_id: int) -> str | None:
    with connect_db() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT photo_name FROM found_items WHERE id = %s AND deleted_at IS NULL",
                (item_id,),
            )
            row = cursor.fetchone()
            return row[0] if row else None


def get_found_candidate(cursor, item_id):
    cursor.execute("""
        SELECT id, found_on, found_area, image_embedding
        FROM found_items WHERE id = %s AND deleted_at IS NULL
    """, (item_id,))
    return cursor.fetchone()


def list_found_candidates(cursor, *, exclude_item_id=None):
    sql = "SELECT id, found_on, found_area, image_embedding FROM found_items WHERE deleted_at IS NULL"
    if exclude_item_id is None:
        cursor.execute(sql)
    else:
        cursor.execute(sql + " AND id <> %s", (exclude_item_id,))
    return cursor.fetchall()
