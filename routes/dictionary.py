from flask import Blueprint, current_app, jsonify
from flask_login import login_required

from routes.auth import enforce_rate_limit
from services.dictionary_service import lookup

dictionary_api = Blueprint("dictionary_api", __name__, url_prefix="/api")


@dictionary_api.get("/dictionary/<word>")
@login_required
def dictionary(word):
    enforce_rate_limit("dictionary", current_app.config["DICTIONARY_LOOKUP_LIMIT"])
    return jsonify(lookup(word)), 200, {"Cache-Control": "no-store"}
