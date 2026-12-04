def search_filters(values):
    return {name: value for name in ("q", "lost_on", "lost_area")
            if (value := values.get(name, "").strip())}


def item_navigation(values):
    params = search_filters(values)
    report_id = values.get("from_report", type=int)
    if report_id is not None and 0 < report_id < 2**64:
        params["from_report"] = report_id
    return params
