import os
from secrets import token_hex

from flask import Flask

from routes.accounts import accounts_bp
from routes.search import search_bp

from routes.publish import publish_bp

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("CAMPUS_SESSION_SECRET") or token_hex(32),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)
app.register_blueprint(accounts_bp)
app.register_blueprint(search_bp)
app.register_blueprint(publish_bp)
