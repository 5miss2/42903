from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from app import db

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    phone = db.Column(db.String(20), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=True)
    balance = db.Column(db.Float, default=0.0)
    deposit = db.Column(db.Float, default=0.0)
    is_admin = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    orders = db.relationship('Order', backref='user', lazy='dynamic')
    usage_records = db.relationship('UsageRecord', backref='user', lazy='dynamic')
    fault_reports = db.relationship('FaultReport', foreign_keys='FaultReport.user_id', backref='reporter', lazy='dynamic')
    assigned_reports = db.relationship('FaultReport', foreign_keys='FaultReport.assigned_to', backref='assignee', lazy='dynamic')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'phone': self.phone,
            'email': self.email,
            'balance': self.balance,
            'deposit': self.deposit,
            'is_admin': self.is_admin,
            'is_active': self.is_active,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S')
        }

class Locker(db.Model):
    __tablename__ = 'lockers'
    
    id = db.Column(db.Integer, primary_key=True)
    locker_code = db.Column(db.String(20), unique=True, nullable=False)
    location = db.Column(db.String(100), nullable=False)
    size = db.Column(db.String(20), default='medium')
    status = db.Column(db.String(20), default='available')
    current_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    last_maintenance = db.Column(db.DateTime, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    orders = db.relationship('Order', backref='locker', lazy='dynamic')
    usage_records = db.relationship('UsageRecord', backref='locker', lazy='dynamic')
    fault_reports = db.relationship('FaultReport', backref='locker', lazy='dynamic')
    
    def to_dict(self):
        return {
            'id': self.id,
            'locker_code': self.locker_code,
            'location': self.location,
            'size': self.size,
            'status': self.status,
            'current_user_id': self.current_user_id,
            'last_maintenance': self.last_maintenance.strftime('%Y-%m-%d %H:%M:%S') if self.last_maintenance else None,
            'notes': self.notes,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S')
        }

class Order(db.Model):
    __tablename__ = 'orders'
    
    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(30), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    locker_id = db.Column(db.Integer, db.ForeignKey('lockers.id'), nullable=False)
    order_type = db.Column(db.String(20), default='hourly')
    start_time = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    end_time = db.Column(db.DateTime, nullable=True)
    expected_end_time = db.Column(db.DateTime, nullable=False)
    duration = db.Column(db.Integer, default=0)
    total_amount = db.Column(db.Float, default=0.0)
    paid_amount = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(20), default='pending')
    payment_status = db.Column(db.String(20), default='unpaid')
    qr_code = db.Column(db.String(256), nullable=True)
    qr_expire_time = db.Column(db.DateTime, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'order_number': self.order_number,
            'user_id': self.user_id,
            'locker_id': self.locker_id,
            'order_type': self.order_type,
            'start_time': self.start_time.strftime('%Y-%m-%d %H:%M:%S'),
            'end_time': self.end_time.strftime('%Y-%m-%d %H:%M:%S') if self.end_time else None,
            'expected_end_time': self.expected_end_time.strftime('%Y-%m-%d %H:%M:%S'),
            'duration': self.duration,
            'total_amount': self.total_amount,
            'paid_amount': self.paid_amount,
            'status': self.status,
            'payment_status': self.payment_status,
            'qr_code': self.qr_code,
            'qr_expire_time': self.qr_expire_time.strftime('%Y-%m-%d %H:%M:%S') if self.qr_expire_time else None,
            'notes': self.notes,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S')
        }

class UsageRecord(db.Model):
    __tablename__ = 'usage_records'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    locker_id = db.Column(db.Integer, db.ForeignKey('lockers.id'), nullable=False)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=True)
    action = db.Column(db.String(50), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    details = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'locker_id': self.locker_id,
            'order_id': self.order_id,
            'action': self.action,
            'timestamp': self.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            'details': self.details,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }

class FaultReport(db.Model):
    __tablename__ = 'fault_reports'
    
    id = db.Column(db.Integer, primary_key=True)
    locker_id = db.Column(db.Integer, db.ForeignKey('lockers.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    report_code = db.Column(db.String(30), unique=True, nullable=False)
    fault_type = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text, nullable=False)
    images = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='pending')
    assigned_to = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    solution = db.Column(db.Text, nullable=True)
    resolved_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'locker_id': self.locker_id,
            'user_id': self.user_id,
            'report_code': self.report_code,
            'fault_type': self.fault_type,
            'description': self.description,
            'images': self.images,
            'status': self.status,
            'assigned_to': self.assigned_to,
            'solution': self.solution,
            'resolved_at': self.resolved_at.strftime('%Y-%m-%d %H:%M:%S') if self.resolved_at else None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S')
        }

class Transaction(db.Model):
    __tablename__ = 'transactions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=True)
    transaction_type = db.Column(db.String(20), nullable=False)
    amount = db.Column(db.Float, default=0.0)
    balance_before = db.Column(db.Float, default=0.0)
    balance_after = db.Column(db.Float, default=0.0)
    description = db.Column(db.String(200), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'order_id': self.order_id,
            'transaction_type': self.transaction_type,
            'amount': self.amount,
            'balance_before': self.balance_before,
            'balance_after': self.balance_after,
            'description': self.description,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }

class QRSession(db.Model):
    __tablename__ = 'qr_sessions'
    
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(64), unique=True, nullable=False, index=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    locker_id = db.Column(db.Integer, db.ForeignKey('lockers.id'), nullable=False)
    
    token = db.Column(db.String(128), unique=True, nullable=False)
    signature = db.Column(db.String(256), nullable=False)
    
    is_used = db.Column(db.Boolean, default=False)
    used_at = db.Column(db.DateTime, nullable=True)
    use_count = db.Column(db.Integer, default=0)
    max_uses = db.Column(db.Integer, default=1)
    
    expires_at = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    ip_address = db.Column(db.String(50), nullable=True)
    user_agent = db.Column(db.String(500), nullable=True)
    
    device_id = db.Column(db.String(64), nullable=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'session_id': self.session_id,
            'order_id': self.order_id,
            'user_id': self.user_id,
            'locker_id': self.locker_id,
            'is_used': self.is_used,
            'used_at': self.used_at.strftime('%Y-%m-%d %H:%M:%S') if self.used_at else None,
            'use_count': self.use_count,
            'max_uses': self.max_uses,
            'expires_at': self.expires_at.strftime('%Y-%m-%d %H:%M:%S'),
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }

class OpenLog(db.Model):
    __tablename__ = 'open_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    locker_id = db.Column(db.Integer, db.ForeignKey('lockers.id'), nullable=False)
    qr_session_id = db.Column(db.Integer, db.ForeignKey('qr_sessions.id'), nullable=True)
    
    open_method = db.Column(db.String(20), default='qr')
    is_success = db.Column(db.Boolean, default=True)
    failure_reason = db.Column(db.String(200), nullable=True)
    
    ip_address = db.Column(db.String(50), nullable=True)
    device_id = db.Column(db.String(64), nullable=True)
    location_info = db.Column(db.String(500), nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'order_id': self.order_id,
            'user_id': self.user_id,
            'locker_id': self.locker_id,
            'open_method': self.open_method,
            'is_success': self.is_success,
            'failure_reason': self.failure_reason,
            'ip_address': self.ip_address,
            'device_id': self.device_id,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }

def init_default_data():
    from config import Config
    
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(
            username='admin',
            phone='13800138000',
            is_admin=True
        )
        admin.set_password(Config.ADMIN_PASSWORD)
        db.session.add(admin)
    
    lockers = Locker.query.count()
    if lockers == 0:
        for i in range(1, 11):
            locker = Locker(
                locker_code=f'LK-{i:03d}',
                location='一楼大厅',
                size='medium' if i <= 5 else 'large',
                status='available'
            )
            db.session.add(locker)
    
    db.session.commit()
