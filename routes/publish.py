from contextlib import nullcontext
from datetime import date

from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, url_for
from mysql.connector import Error
from PIL import Image

from found_items import save_found_item
from item_claims import get_item
from routes.accounts import check_csrf

publish_bp = Blueprint("publish", __name__)


@publish_bp.route("/publish", methods=["GET", "POST"])
def publish_page():
    return item_form()


@publish_bp.route("/items/<int:item_id>/edit", methods=["GET", "POST"])
def edit_item(item_id):
    return item_form(item_id)


def item_form(item_id=None):
    if g.account_unavailable:
        return render_template("publish.html", error="暂时无法确认登录身份，请稍后再试。"), 503
    if g.account is None:
        return redirect(url_for("accounts.login_page", intent="publish"), code=303)
    item = None
    if item_id is not None:
        try:
            item = get_item(item_id, g.account["id"])
        except (Error, KeyError):
            abort(503)
        if not item or item["author_id"] != g.account["id"]:
            abort(404)
    if request.method == "GET":
        return render_template("publish.html", item=item,
                               values={k: v or "" for k, v in (item or {}).items()})

    check_csrf()
    values = {name: request.form.get(name, "").strip()
              for name in ("found_on", "found_area", "pickup_area", "contact_info")}
    photo = request.files.get("photo")
    has_photo = bool(photo and photo.filename)
    if not item and not has_photo:
        return render_template("publish.html", values=values, error="请先选择一张照片。"), 400
    form = {"values": values, "item": item, "reselect_photo": has_photo}

    found_area = values["found_area"] or None
    pickup_area = values["pickup_area"] or None
    contact_info = values["contact_info"] or None
    if contact_info and len(contact_info) > 120:
        return render_template("publish.html", **form, error="联系方式最多 120 字。"), 400
    raw_date = values["found_on"]

    if found_area and len(found_area) > 100:
        return render_template("publish.html", **form, error="拾取地点最多 100 字。"), 400
    if pickup_area and len(pickup_area) > 100:
        return render_template("publish.html", **form, error="领取地点最多 100 字。"), 400

    try:
        found_on = date.fromisoformat(raw_date) if raw_date else None
        if found_on and (found_on.year < 1000 or raw_date != found_on.isoformat()):
            raise ValueError
    except ValueError:
        return render_template("publish.html", **form, error="请填写有效的拾取日期。"), 400

    try:
        source = Image.open(photo.stream, formats=["JPEG", "PNG", "WEBP", "BMP"]) if has_photo else nullcontext()
        with source as image:
            item_id, metadata = save_found_item(
                image, item_id=item_id, author_id=g.account["id"], found_on=found_on, found_area=found_area,
                pickup_area=pickup_area, contact_info=contact_info, min_cosine=current_app.config["SEARCH_MIN_COSINE"],
            )
    except (OSError, Image.DecompressionBombError):
        return render_template("publish.html", **form, error="照片无法读取或保存。"), 400
    except Error:
        return render_template("publish.html", **form, error="暂时无法保存招领，请稍后再试。"), 503
    except (KeyError, RuntimeError):
        current_app.logger.exception("发布招领失败。")
        return render_template("publish.html", **form, error="暂时无法处理照片，请稍后再试。"), 503
    except LookupError:
        abort(404)

    message = "招领修改已保存。" if item else f"发布成功，物品编号 #{item_id}。"
    if metadata and metadata.captured_at:
        message += f"照片拍摄时间为 {metadata.captured_at}。"
    if metadata and metadata.latitude is not None:
        message += "照片含有 GPS 记录。"
    flash(message, "success")
    return redirect(url_for("claims.item_page", item_id=item_id), code=303)
