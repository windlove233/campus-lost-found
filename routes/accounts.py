from secrets import compare_digest, token_urlsafe

from flask import Blueprint, abort, g, redirect, render_template, request, session, url_for
from mysql.connector import Error
from werkzeug.security import check_password_hash, generate_password_hash

from routes.navigation import item_navigation, search_filters
from student_accounts import get_account, get_login_account, update_nickname


accounts_bp = Blueprint("accounts", __name__)
DUMMY_PASSWORD_HASH = generate_password_hash(token_urlsafe(24))
LOGIN_DESTINATIONS = {
    "account": "accounts.profile_page",
    "claim": "claims.item_page",
    "my_items": "claims.my_items",
    "publish": "publish.publish_page",
    "lost": "lost.dashboard",
    "lost_new": "lost.new_report",
    "lost_report": "lost.report_page",
    "lost_edit": "lost.edit_page",
}
LOGIN_DESTINATION_IDS = {"claim": "item_id", "lost_report": "report_id", "lost_edit": "report_id"}


@accounts_bp.before_app_request
def load_account():
    g.account = None
    g.account_unavailable = False
    account_id = session.get("account_id")
    if account_id is None or request.endpoint in {"static", "search.found_photo"}:
        return
    try:
        g.account = get_account(account_id)
    except (Error, KeyError):
        g.account_unavailable = True
        return
    if g.account is None:
        session.clear()


@accounts_bp.app_template_global()
def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = token_urlsafe(32)
    return session["csrf_token"]


def check_csrf():
    expected = session.get("csrf_token")
    provided = request.form.get("csrf_token", "")
    if not expected or not compare_digest(expected.encode("ascii"), provided.encode("utf-8")):
        abort(400, "表单已失效，请刷新后重试。")


@accounts_bp.route("/login", methods=["GET", "POST"])
def login_page():
    values = request.form if request.method == "POST" else request.args
    intent = values.get("intent", "")
    id_name = LOGIN_DESTINATION_IDS.get(intent)
    record_id = values.get(id_name, type=int) if id_name else None
    if id_name and not 0 < (record_id or 0) < 2**64:
        intent, id_name = "", None
    destination_ids = {id_name: record_id} if id_name else {}
    filters = search_filters(values) if intent in ("", "lost_new") else {}
    if intent == "claim":
        filters = item_navigation(values)
    destination = url_for(LOGIN_DESTINATIONS.get(intent, "search.search_page"),
                          **destination_ids, **filters)
    form = {"intent": intent if intent in LOGIN_DESTINATIONS else "",
            "destination_ids": destination_ids, "search_context": filters}
    if request.method == "GET":
        if g.account:
            return redirect(destination)
        return render_template("login.html", student_no="", **form)

    check_csrf()
    student_no = request.form.get("student_no", "").strip()
    password = request.form.get("password", "")
    form["student_no"] = student_no
    if not (student_no.isascii() and student_no.isdecimal() and len(student_no) <= 32):
        return render_template("login.html", **form, error="学号只能填写 1 到 32 位数字。"), 400
    if not 1 <= len(password) <= 256:
        return render_template("login.html", **form, error="请填写密码。"), 400
    try:
        account = get_login_account(student_no)
    except (Error, KeyError):
        return render_template("login.html", **form, error="暂时无法连接账号数据库。"), 503
    password_hash = account["password_hash"] if account else DUMMY_PASSWORD_HASH
    if not check_password_hash(password_hash, password) or account is None:
        return render_template("login.html", **form, error="学号或密码错误。"), 401

    session.clear()
    session["account_id"] = account["id"]
    return redirect(destination, code=303)


@accounts_bp.route("/account", methods=["GET", "POST"])
def profile_page():
    if g.account_unavailable:
        return render_template("account.html", error="暂时无法读取账号资料。"), 503
    if g.account is None:
        return redirect(url_for("accounts.login_page", intent="account"))
    if request.method == "GET":
        return render_template("account.html", saved=request.args.get("saved") == "1")

    check_csrf()
    nickname = request.form.get("nickname", "").strip()
    if not 1 <= len(nickname) <= 40:
        return render_template("account.html", error="昵称须为 1 到 40 个字。"), 400
    try:
        update_nickname(g.account["id"], nickname)
    except (Error, KeyError):
        return render_template("account.html", error="昵称暂时无法保存。"), 503
    return redirect(url_for("accounts.profile_page", saved=1), code=303)


@accounts_bp.post("/logout")
def logout():
    check_csrf()
    session.clear()
    return redirect(url_for("search.search_page"), code=303)
