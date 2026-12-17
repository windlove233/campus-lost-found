import os
from secrets import token_hex

from flask import Flask

from campus_places import PLACE_GROUPS
from routes.accounts import accounts_bp
from routes.claims import claims_bp
from routes.lost import lost_bp
from routes.search import search_bp

from routes.publish import publish_bp
from routes.stats import stats_bp

app = Flask(__name__)
app.jinja_env.globals["campus_place_groups"] = PLACE_GROUPS
search_min_cosine = float(os.environ.get("CAMPUS_SEARCH_MIN_COSINE", "0.30"))
if not -1 <= search_min_cosine <= 1:
    raise ValueError("CAMPUS_SEARCH_MIN_COSINE 须为 -1 到 1 之间的数值。")
app.config.update(
    SECRET_KEY=os.environ.get("CAMPUS_SESSION_SECRET") or token_hex(32),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SEARCH_MIN_COSINE=search_min_cosine,
)
app.register_blueprint(accounts_bp)
app.register_blueprint(claims_bp)
app.register_blueprint(lost_bp)
app.register_blueprint(search_bp)
app.register_blueprint(publish_bp)
app.register_blueprint(stats_bp)
