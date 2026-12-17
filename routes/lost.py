from datetime import date

from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, url_for
from mysql.connector import Error

from database import connect_db, get_found_candidate, list_found_items
from image_search import encode_text
from lost_matches import get_unread_alerts, mark_clue_seen, match_report
from lost_reports import close_report, create_report, delete_report, edit_report, get_report, list_reports
from routes.accounts import check_csrf
from routes.navigation import search_filters


lost_bp = Blueprint("lost", __name__, url_prefix="/lost")


@lost_bp.before_request
def require_account():
    if g.account_unavailable:
        abort(503, "暂时无法确认登录身份。")
    if g.account is None:
        if request.endpoint == "lost.new_report":
            return redirect(url_for("accounts.login_page", intent="lost_new",
                                    **search_filters(request.args)), code=303)
        report_id = (request.view_args or {}).get("report_id")
        if report_id is not None:
            intent = "lost_edit" if request.endpoint == "lost.edit_page" else "lost_report"
            return redirect(url_for("accounts.login_page", intent=intent, report_id=report_id), code=303)
        return redirect(url_for("accounts.login_page", intent="lost"), code=303)


@lost_bp.errorhandler(Error)
@lost_bp.errorhandler(KeyError)
def database_unavailable(error):
    current_app.logger.warning("寻物操作无法访问数据库。异常类型 %s", type(error).__name__)
    return render_template("lost_unavailable.html"), 503


def current_unread_alerts():
    if "unread_alerts" not in g:
        g.unread_alerts = get_unread_alerts(g.account["id"], current_app.config["SEARCH_MIN_COSINE"])
    return g.unread_alerts


@lost_bp.app_context_processor
def unread_navigation():
    if g.get("account") is None:
        return {"unread_clue_count": 0}
    try:
        return {"unread_clue_count": sum(map(len, current_unread_alerts().values()))}
    except (Error, KeyError):
        return {"unread_clue_count": 0}


@lost_bp.get("/")
def dashboard():
    account_id = g.account["id"]
    reports = list_reports(account_id)
    active = [report for report in reports if not report["closed_at"]]
    if active:
        items = list_found_items()
        unread = current_unread_alerts()
        min_cosine = current_app.config["SEARCH_MIN_COSINE"]
        for report in active:
            candidates = match_report(report, items, min_cosine)
            report["clue_count"] = len(candidates)
            report["unread_count"] = sum(item["id"] in unread[report["id"]] for item, _ in candidates)
        reports.sort(key=lambda report: not report.get("unread_count"))
    return render_template("lost_dashboard.html", reports=reports)


@lost_bp.get("/<int:report_id>")
def report_page(report_id):
    report = read_owned_report(report_id)
    clues = []
    if not report["closed_at"]:
        unread = current_unread_alerts()[report_id]
        for item, _ in match_report(report, list_found_items(), current_app.config["SEARCH_MIN_COSINE"]):
            clues.append((item, item["id"] in unread))
    return render_template("lost_detail.html", report=report, clues=clues)


def read_owned_report(report_id):
    with connect_db() as connection, connection.cursor(dictionary=True) as cursor:
        report = get_report(cursor, report_id, g.account["id"])
    if report is None:
        abort(404)
    return report


def save_report(report=None):
    template = "lost_form.html"
    if request.method == "GET":
        values = report or {"description": request.args.get("q", "")[:500],
                            "lost_on": request.args.get("lost_on", "")[:10],
                            "lost_area": request.args.get("lost_area", "")[:100]}
        return render_template(template, report=report, values=values)

    check_csrf()
    values = {field: request.form.get(field, "").strip()
              for field in ("description", "lost_on", "lost_area")}
    description, raw_date, lost_area = (values[name] for name in ("description", "lost_on", "lost_area"))
    error = None
    lost_on = None
    if not 1 <= len(description) <= 500:
        error = "物品描述须为 1 到 500 字。"
    elif len(lost_area) > 100:
        error = "丢失地点最多 100 字。"
    elif raw_date:
        try:
            lost_on = date.fromisoformat(raw_date)
            if raw_date != lost_on.isoformat() or lost_on.year < 1000:
                raise ValueError
        except ValueError:
            error = "请填写有效的丢失日期。"
    if error:
        return render_template(template, report=report, values=values, error=error), 400

    if report and description == report["description"]:
        embedding = report["text_embedding"]
    else:
        try:
            embedding = encode_text(description).astype("<f4", copy=False).tobytes()
        except (OSError, RuntimeError, ValueError):
            current_app.logger.exception("寻物描述编码失败。")
            return render_template(template, report=report, values=values,
                                   error="暂时无法处理描述，请稍后再试。"), 503
    account_id = g.account["id"]
    if report is None:
        report_id = create_report(account_id, description, lost_on, lost_area or None, embedding)
        flash("寻物已发布。", "success")
    else:
        report_id = report["id"]
        try:
            edit_report(report_id, account_id, description, lost_on, lost_area or None, embedding)
        except LookupError:
            abort(404)
        except ValueError:
            abort(409, "这条寻物已结束。")
        flash("寻物信息已保存。", "success")
    return redirect(url_for("lost.report_page", report_id=report_id), code=303)


@lost_bp.route("/new", methods=["GET", "POST"])
def new_report():
    return save_report()


@lost_bp.route("/<int:report_id>/edit", methods=["GET", "POST"])
def edit_page(report_id):
    report = read_owned_report(report_id)
    if report["closed_at"]:
        abort(409, "这条寻物已结束。")
    return save_report(report)


@lost_bp.post("/<int:report_id>/clues/<int:item_id>")
def view_clue(report_id, item_id):
    check_csrf()
    with connect_db() as connection, connection.cursor(dictionary=True) as cursor:
        report = get_report(cursor, report_id, g.account["id"], lock=True)
        if report is None or report["closed_at"]:
            abort(404)
        item = get_found_candidate(cursor, item_id)
        matches = match_report(report, [item], current_app.config["SEARCH_MIN_COSINE"]) if item else []
        if not matches:
            abort(404)
        mark_clue_seen(cursor, report_id, item_id)
        connection.commit()
    return redirect(url_for("claims.item_page", item_id=item_id, from_report=report_id), code=303)


@lost_bp.post("/<int:report_id>/close")
def finish_report(report_id):
    check_csrf()
    try:
        close_report(report_id, g.account["id"])
    except LookupError:
        abort(404)
    flash("已标记为找回。", "success")
    return redirect(url_for("lost.report_page", report_id=report_id), code=303)


@lost_bp.route("/<int:report_id>/delete", methods=["GET", "POST"])
def delete_page(report_id):
    if request.method == "GET":
        return render_template("delete_report.html", report=read_owned_report(report_id))
    check_csrf()
    try:
        delete_report(report_id, g.account["id"])
    except LookupError:
        abort(404)
    flash("寻物及对应提醒已删除。", "success")
    return redirect(url_for("lost.dashboard"), code=303)
