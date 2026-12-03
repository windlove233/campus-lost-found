from secrets import compare_digest, token_urlsafe

from flask import Blueprint, abort, g, redirect, render_template, request, session, url_for
from mysql.connector import Error
from werkzeug.security import check_password_hash, generate_password_hash

from student_accounts import get_account, get_login_account, update_nickname


accounts_bp = Blueprint("accounts", __name__)
DUMMY_PASSWORD_HASH = generate_password_hash(token_urlsafe(24))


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
    publish = request.values.get("intent") == "publish"
    lost_destination = {
        "lost": "lost.dashboard",
        "lost_new": "lost.new_report",
    }.get(request.values.get("intent"))
    lost_intent = request.values.get("intent") if lost_destination else None
    claim_item = request.values.get("item_id", type=int) if request.values.get("intent") == "claim" else None
    if claim_item is not None and 1 <= claim_item < 2**64:
        destination = url_for("claims.item_page", item_id=claim_item)
    else:
        claim_item = None
        destination = url_for(lost_destination or ("publish.publish_page" if publish else "accounts.profile_page"))
    if request.method == "GET":
        if g.account:
            return redirect(destination)
        return render_template("login.html", student_no="", publish=publish, claim_item=claim_item,
                               lost_intent=lost_intent)

    check_csrf()
    student_no = request.form.get("student_no", "").strip()
    password = request.form.get("password", "")
    form = {"student_no": student_no, "publish": publish, "claim_item": claim_item,
            "lost_intent": lost_intent}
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
        return redirect(url_for("accounts.login_page"))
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
