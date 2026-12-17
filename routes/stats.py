from flask import Blueprint, render_template
from mysql.connector import Error

from database import connect_db

stats_bp = Blueprint("stats", __name__)


@stats_bp.get("/stats")
def overview():
    try:
        with connect_db() as connection, connection.cursor(dictionary=True) as cursor:
            cursor.execute("""
                SELECT (SELECT COUNT(*) FROM found_items WHERE deleted_at IS NULL) AS available,
                       (SELECT COUNT(*) FROM lost_reports WHERE closed_at IS NULL) AS active,
                       (SELECT COUNT(*) FROM item_claims WHERE status='completed') AS feedback
            """)
            counts = cursor.fetchone()
            cursor.execute("""
                SELECT TRIM(found_area) AS area, COUNT(*) AS total
                FROM found_items
                WHERE deleted_at IS NULL AND TRIM(found_area) <> ''
                GROUP BY TRIM(found_area)
                ORDER BY total DESC, area LIMIT 5
            """)
            return render_template("stats.html", counts=counts, places=cursor.fetchall())
    except (Error, KeyError):
        return render_template("stats.html"), 503
