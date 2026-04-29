import qrcode
import io
import base64
from datetime import datetime, timedelta
import uuid
from flask import current_app

def generate_qr_code(data, size=10):
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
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

def generate_locker_qr(order_id, locker_id, user_id):
    qr_data = {
        'type': 'locker_open',
        'order_id': order_id,
        'locker_id': locker_id,
        'user_id': user_id,
        'token': str(uuid.uuid4()),
        'timestamp': datetime.utcnow().isoformat()
    }
    
    qr_string = str(qr_data)
    qr_image = generate_qr_code(qr_string)
    
    expire_minutes = current_app.config.get('QR_CODE_EXPIRE_MINUTES', 5)
    expire_time = datetime.utcnow() + timedelta(minutes=expire_minutes)
    
    return {
        'qr_image': qr_image,
        'qr_data': qr_data,
        'expire_time': expire_time
    }

def verify_qr_token(qr_token, stored_token, expire_time):
    if datetime.utcnow() > expire_time:
        return False, '二维码已过期'
    
    if qr_token != stored_token:
        return False, '二维码无效'
    
    return True, '验证通过'
