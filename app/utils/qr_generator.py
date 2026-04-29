import qrcode
import io
import base64
import hashlib
import hmac
import json
import uuid
from datetime import datetime, timedelta
from flask import current_app, request
from app import db
from app.models import QRSession, Order, Locker

def generate_qr_code(data, size=10):
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=size,
        border=4,
    )
    qr.add_data(data)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)
    
    img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
    return f'data:image/png;base64,{img_base64}'

def generate_signature(payload, secret_key):
    sorted_keys = sorted(payload.keys())
    message = '&'.join([f'{k}={payload[k]}' for k in sorted_keys])
    signature = hmac.new(
        secret_key.encode('utf-8'),
        message.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    return signature

def verify_signature(payload, signature, secret_key):
    expected_signature = generate_signature(payload, secret_key)
    return hmac.compare_digest(expected_signature, signature)

def generate_secure_token():
    return str(uuid.uuid4()) + '-' + hashlib.sha256(uuid.uuid4().bytes).hexdigest()[:16]

def generate_session_id():
    timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S%f')
    random_part = uuid.uuid4().hex[:8]
    return f'QR-{timestamp}-{random_part}'

def create_qr_session(order_id, user_id, max_uses=1, custom_expire_minutes=None):
    order = Order.query.get(order_id)
    if not order:
        return None, '订单不存在'
    
    if order.status != 'active':
        return None, '订单已结束'
    
    locker = Locker.query.get(order.locker_id)
    if not locker:
        return None, '柜子不存在'
    
    expire_minutes = custom_expire_minutes or current_app.config.get('QR_CODE_EXPIRE_MINUTES', 5)
    expires_at = datetime.utcnow() + timedelta(minutes=expire_minutes)
    
    session_id = generate_session_id()
    token = generate_secure_token()
    
    secret_key = current_app.config.get('JWT_SECRET_KEY', 'default-secret')
    
    payload = {
        'session_id': session_id,
        'order_id': order_id,
        'user_id': user_id,
        'locker_id': order.locker_id,
        'timestamp': datetime.utcnow().isoformat()
    }
    
    signature = generate_signature(payload, secret_key)
    
    qr_session = QRSession(
        session_id=session_id,
        order_id=order_id,
        user_id=user_id,
        locker_id=order.locker_id,
        token=token,
        signature=signature,
        max_uses=max_uses,
        expires_at=expires_at
    )
    
    try:
        ip_address = request.remote_addr if request else None
        user_agent = request.user_agent.string if request and request.user_agent else None
        qr_session.ip_address = ip_address
        qr_session.user_agent = user_agent
    except:
        pass
    
    db.session.add(qr_session)
    db.session.commit()
    
    qr_payload = {
        'type': 'locker_open_v2',
        'session_id': session_id,
        'token': token,
        'locker_code': locker.locker_code,
        'timestamp': datetime.utcnow().isoformat()
    }
    
    qr_data = json.dumps(qr_payload, separators=(',', ':'))
    qr_image = generate_qr_code(qr_data)
    
    return {
        'session_id': session_id,
        'token': token,
        'signature': signature,
        'qr_image': qr_image,
        'qr_data': qr_payload,
        'expires_at': expires_at,
        'expire_minutes': expire_minutes,
        'locker_code': locker.locker_code
    }, '二维码生成成功'

def validate_qr_session(session_id, token):
    qr_session = QRSession.query.filter_by(session_id=session_id).first()
    
    if not qr_session:
        return False, '二维码会话不存在', None
    
    if datetime.utcnow() > qr_session.expires_at:
        return False, '二维码已过期', qr_session
    
    if qr_session.is_used and qr_session.use_count >= qr_session.max_uses:
        return False, '二维码已被使用', qr_session
    
    if not hmac.compare_digest(qr_session.token, token):
        return False, '二维码令牌无效', qr_session
    
    secret_key = current_app.config.get('JWT_SECRET_KEY', 'default-secret')
    payload = {
        'session_id': qr_session.session_id,
        'order_id': qr_session.order_id,
        'user_id': qr_session.user_id,
        'locker_id': qr_session.locker_id,
        'timestamp': qr_session.created_at.isoformat()
    }
    
    if not verify_signature(payload, qr_session.signature, secret_key):
        return False, '签名验证失败', qr_session
    
    return True, '验证通过', qr_session

def use_qr_session(qr_session, ip_address=None, device_id=None):
    qr_session.use_count += 1
    qr_session.used_at = datetime.utcnow()
    
    if qr_session.use_count >= qr_session.max_uses:
        qr_session.is_used = True
    
    if ip_address:
        qr_session.ip_address = ip_address
    if device_id:
        qr_session.device_id = device_id
    
    db.session.commit()
    return True

def get_active_qr_sessions_by_order(order_id):
    return QRSession.query.filter_by(
        order_id=order_id,
        is_used=False
    ).filter(
        QRSession.expires_at > datetime.utcnow()
    ).all()

def invalidate_qr_sessions_by_order(order_id):
    sessions = QRSession.query.filter_by(
        order_id=order_id,
        is_used=False
    ).all()
    
    for session in sessions:
        session.is_used = True
    
    db.session.commit()
    return len(sessions)

def parse_qr_data(qr_string):
    try:
        if qr_string.startswith('{') and qr_string.endswith('}'):
            return json.loads(qr_string)
        
        if "type='locker_open'" in qr_string or "type:'locker_open'" in qr_string:
            import ast
            data = ast.literal_eval(qr_string)
            return {
                'type': 'locker_open_v1',
                'session_id': data.get('order_id'),
                'token': data.get('token'),
                'is_v1': True
            }
        
        return None
    except:
        return None

def get_qr_session_by_id(session_id):
    return QRSession.query.filter_by(session_id=session_id).first()
