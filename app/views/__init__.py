from flask import Blueprint, render_template, redirect, url_for

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    return render_template('index.html')

@main_bp.route('/login')
def login():
    return render_template('login.html')

@main_bp.route('/register')
def register():
    return render_template('register.html')

@main_bp.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@main_bp.route('/lockers')
def lockers():
    return render_template('lockers.html')

@main_bp.route('/orders')
def orders():
    return render_template('orders.html')

@main_bp.route('/payments')
def payments():
    return render_template('payments.html')

@main_bp.route('/faults')
def faults():
    return render_template('faults.html')

@main_bp.route('/admin')
def admin():
    return render_template('admin.html')
