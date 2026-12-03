from flask import Blueprint, abort, flash, g, redirect, render_template, url_for
from mysql.connector import Error

from item_claims import confirm_recovery, get_item, list_my_items
from routes.accounts import check_csrf


claims_bp = Blueprint("claims", __name__)


def login_required(item_id=None):
    if g.account_unavailable:
        abort(503, "暂时无法确认登录身份。")
    if g.account is None:
        params = {"intent": "claim", "item_id": item_id} if item_id is not None else {}
        return redirect(url_for("accounts.login_page", **params), code=303)
    return None


@claims_bp.get("/items/<int:item_id>")
def item_page(item_id):
    try:
        item = get_item(item_id, g.account["id"] if g.account else None)
    except (Error, KeyError):
        abort(503, "暂时无法读取招领详情，请稍后再试。")
    if item is None:
        abort(404)
    return render_template("claim_item.html", item=item)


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
    return redirect(url_for("claims.item_page", item_id=item_id), code=303)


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
