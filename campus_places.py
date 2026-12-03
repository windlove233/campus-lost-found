"""Location names from the CUFE Shahe campus map and campus notices."""


PLACE_GROUPS = {
    "东区": {
        "东区主教学楼": ("东区主教楼", "东区主教", "东区主楼"),
        "东区第二教学楼": ("东区第二教", "东区二教", "第二教学楼", "二教楼", "二教"),
        "图书馆": ("东区图书馆", "沙河图书馆", "骋望楼"),
        "东区食堂": (),
        "大学生活动中心": ("大活",),
        "千人礼堂": (),
        "东区学院楼": ("学院楼",),
        "东区学生宿舍区": ("东区宿舍区", "东区宿舍"),
        "东区南门": (),
        "东区西门": (),
    },
    "西区": {
        "西区主教学楼": ("西区主教楼", "西区主教", "西区主楼"),
        "西区网球场": (),
        "西区操场": ("西区运动场",),
        "西区食堂": (),
        "体育馆": ("西区体育馆",),
        "校医院": ("西区校医院",),
        "西区学生宿舍区": ("西区宿舍区", "西区宿舍"),
        "西区东门": (),
    },
}

PLACE_ALIASES = {
    name: place
    for places in PLACE_GROUPS.values()
    for place, aliases in places.items()
    for name in (place, *aliases)
}
# Older records can use an unqualified name. Keep it distinct from either zone.
PLACE_ALIASES.update({
    "主教学楼": "主教学楼",
    "主教楼": "主教学楼",
    "主教": "主教学楼",
    "实验楼": "实验楼",
})
