from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from mysql.connector import Error

from database import connect_db
from item_claims import confirm_recovery, delete_owned_item, get_item, list_my_items
from lost_reports import get_report
from routes.accounts import check_csrf
from routes.navigation import item_navigation, search_filters


claims_bp = Blueprint("claims", __name__)


def login_required(item_id=None):
    if g.account_unavailable:
        abort(503, "暂时无法确认登录身份。")
    if g.account is None:
        params = ({"intent": "claim", "item_id": item_id, **item_navigation(request.args)}
                  if item_id is not None else {"intent": "my_items"})
        return redirect(url_for("accounts.login_page", **params), code=303)
    return None


@claims_bp.get("/items/<int:item_id>")
def item_page(item_id):
    source_report_id = None
    try:
        item = get_item(item_id, g.account["id"] if g.account else None)
        if item and g.account and (report_id := item_navigation(request.args).get("from_report")):
            with connect_db() as connection, connection.cursor(dictionary=True) as cursor:
                if get_report(cursor, report_id, g.account["id"]) is not None:
                    source_report_id = report_id
    except (Error, KeyError):
        abort(503, "暂时无法读取招领详情，请稍后再试。")
    if item is None:
        abort(404)
    return render_template("claim_item.html", item=item, search_context=search_filters(request.args),
                           source_report_id=source_report_id)


@claims_bp.post("/items/<int:item_id>/recovered")
def recover_item(item_id):
    redirect_to_login = login_required(item_id)
    if redirect_to_login is not None:
        return redirect_to_login
    check_csrf()
    try:
        confirm_recovery(item_id, g.account["id"])
    except (Error, KeyError):
        abort(503, "暂时无法保存找回反馈，请稍后再试。")
    except LookupError as error:
        abort(404, str(error))
    except PermissionError as error:
        abort(403, str(error))
    flash("已记录你的找回反馈。", "success")
    return redirect(url_for("claims.item_page", item_id=item_id, **item_navigation(request.args)), code=303)


@claims_bp.get("/my-items")
def my_items():
    redirect_to_login = login_required()
    if redirect_to_login is not None:
        return redirect_to_login
    try:
        items, recoveries = list_my_items(g.account["id"])
    except (Error, KeyError):
        abort(503, "暂时无法读取招领与找回记录。")
    return render_template("my_items.html", items=items, recoveries=recoveries)


@claims_bp.route("/items/<int:item_id>/delete", methods=["GET", "POST"])
def delete_item(item_id):
    redirect_to_login = login_required(item_id)
    if redirect_to_login is not None:
        return redirect_to_login
    user_id = g.account["id"]
    try:
        if request.method == "GET":
            item = get_item(item_id, user_id)
            if item is None or item["author_id"] != user_id:
                abort(404)
            return render_template("delete_found_item.html", item=item, item_context=item_navigation(request.args))
        check_csrf()
        delete_owned_item(item_id, user_id)
    except LookupError:
        abort(404)
    except (Error, KeyError):
        abort(503, "暂时无法删除招领，请稍后再试。")
    flash("招领已删除。", "success")
    return redirect(url_for("claims.my_items"), code=303)
