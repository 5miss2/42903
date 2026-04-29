from flask import Blueprint

api_bp = Blueprint('api', __name__)

from app.api import auth, lockers, orders, payments, faults, admin
