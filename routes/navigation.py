def search_filters(values):
    return {name: value for name in ("q", "lost_on", "lost_area")
            if (value := values.get(name, "").strip())}
