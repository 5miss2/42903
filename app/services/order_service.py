from app import db
from app.models import Order, Locker, User, UsageRecord, Transaction, QRSession, OpenLog
from app.utils import generate_order_number, calculate_cost, calculate_expected_end_time
from app.utils.qr_generator import (
    create_qr_session, 
    validate_qr_session, 
    use_qr_session,
    get_active_qr_sessions_by_order,
    invalidate_qr_sessions_by_order
)
from datetime import datetime
from flask import current_app, request

class OrderService:
    @staticmethod
    def create_order(user_id, locker_id, order_type='hourly', duration_hours=1):
        user = User.query.get(user_id)
        if not user:
            return None, '用户不存在'
        
        required_deposit = current_app.config.get('DEPOSIT_AMOUNT', 50.0)
        if user.deposit < required_deposit:
            return None, f'请先缴纳押金 {required_deposit} 元，当前押金: {user.deposit} 元'
        
        locker = Locker.query.get(locker_id)
        if not locker:
            return None, '柜子不存在'
        
        if locker.status != 'available':
            return None, '柜子不可用'
        
        if duration_hours <= 0:
            return None, '租用时长必须大于0'
        
        order_number = generate_order_number()
        start_time = datetime.utcnow()
        expected_end_time = calculate_expected_end_time(start_time, duration_hours, order_type)
        
        hourly_rate = current_app.config.get('HOURLY_RATE', 5.0)
        daily_rate = current_app.config.get('DAILY_RATE', 30.0)
        
        if order_type == 'hourly':
            total_amount = duration_hours * hourly_rate
        elif order_type == 'daily':
            total_amount = duration_hours * daily_rate
        else:
            total_amount = duration_hours * hourly_rate
        
        order = Order(
            order_number=order_number,
            user_id=user_id,
            locker_id=locker_id,
            order_type=order_type,
            start_time=start_time,
            expected_end_time=expected_end_time,
            total_amount=total_amount,
            status='active',
            payment_status='unpaid'
        )
        
        db.session.add(order)
        
        locker.status = 'occupied'
        locker.current_user_id = user_id
        
        record = UsageRecord(
            user_id=user_id,
            locker_id=locker_id,
            order_id=order.id,
            action='create_order',
            details=f'创建订单 {order_number}'
        )
        db.session.add(record)
        
        db.session.commit()
        
        return order, '订单创建成功'
    
    @staticmethod
    def get_order_by_id(order_id):
        return Order.query.get(order_id)
    
    @staticmethod
    def get_order_by_number(order_number):
        return Order.query.filter_by(order_number=order_number).first()
    
    @staticmethod
    def get_orders_by_user(user_id, page=1, per_page=20):
        query = Order.query.filter_by(user_id=user_id).order_by(
            Order.created_at.desc()
        )
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        return {
            'orders': [o.to_dict() for o in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }
    
    @staticmethod
    def get_active_orders_by_user(user_id):
        return Order.query.filter_by(
            user_id=user_id,
            status='active'
        ).all()
    
    @staticmethod
    def get_all_orders(page=1, per_page=20, status=None):
        query = Order.query
        if status:
            query = query.filter_by(status=status)
        query = query.order_by(Order.created_at.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        return {
            'orders': [o.to_dict() for o in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }
    
    @staticmethod
    def generate_qr_for_order(order_id, user_id, max_uses=1, expire_minutes=None):
        order = Order.query.get(order_id)
        if not order:
            return None, '订单不存在'
        
        if order.status != 'active':
            return None, '订单已结束'
        
        if order.user_id != user_id:
            return None, '您不是订单所有者'
        
        qr_result, message = create_qr_session(
            order_id, 
            user_id, 
            max_uses=max_uses,
            custom_expire_minutes=expire_minutes
        )
        
        if not qr_result:
            return None, message
        
        return qr_result, message
    
    @staticmethod
    def open_locker_with_session(session_id, token, user_id=None, ip_address=None, device_id=None):
        valid, message, qr_session = validate_qr_session(session_id, token)
        
        open_log = OpenLog(
            qr_session_id=qr_session.id if qr_session else None,
            order_id=qr_session.order_id if qr_session else None,
            user_id=user_id,
            locker_id=qr_session.locker_id if qr_session else None,
            open_method='qr',
            is_success=False,
            failure_reason=message,
            ip_address=ip_address
        )
        
        if not valid:
            db.session.add(open_log)
            db.session.commit()
            return False, message, None
        
        if user_id and qr_session.user_id != user_id:
            open_log.failure_reason = '用户不匹配'
            db.session.add(open_log)
            db.session.commit()
            return False, '用户不匹配', None
        
        order = Order.query.get(qr_session.order_id)
        if not order or order.status != 'active':
            open_log.failure_reason = '订单不存在或已结束'
            db.session.add(open_log)
            db.session.commit()
            return False, '订单不存在或已结束', None
        
        use_qr_session(qr_session, ip_address=ip_address, device_id=device_id)
        
        open_log.order_id = order.id
        open_log.user_id = qr_session.user_id
        open_log.locker_id = qr_session.locker_id
        open_log.is_success = True
        open_log.failure_reason = None
        
        db.session.add(open_log)
        
        record = UsageRecord(
            user_id=qr_session.user_id,
            locker_id=qr_session.locker_id,
            order_id=order.id,
            action='open_locker',
            details=f'使用二维码开门，会话ID: {session_id}'
        )
        db.session.add(record)
        
        db.session.commit()
        
        return True, '柜子已打开', {
            'order_id': order.id,
            'locker_id': order.locker_id,
            'session_id': session_id,
            'open_time': datetime.utcnow().isoformat()
        }
    
    @staticmethod
    def open_locker_with_qr(order_id, qr_token):
        return OrderService.open_locker_with_session(
            session_id=str(order_id),
            token=qr_token
        )
    
    @staticmethod
    def quick_open_locker(user_id, locker_id, ip_address=None):
        active_orders = OrderService.get_active_orders_by_user(user_id)
        
        target_order = None
        for order in active_orders:
            if order.locker_id == locker_id:
                target_order = order
                break
        
        if not target_order:
            return False, '没有找到该柜子的活跃订单', None
        
        qr_result, message = create_qr_session(
            target_order.id,
            user_id,
            max_uses=1,
            custom_expire_minutes=1
        )
        
        if not qr_result:
            return False, message, None
        
        return OrderService.open_locker_with_session(
            session_id=qr_result['session_id'],
            token=qr_result['token'],
            user_id=user_id,
            ip_address=ip_address
        )
    
    @staticmethod
    def end_order(order_id, user_id=None, admin_id=None):
        order = Order.query.get(order_id)
        if not order:
            return False, '订单不存在'
        
        if order.status != 'active':
            return False, '订单已结束'
        
        if user_id and order.user_id != user_id:
            return False, '您不是订单所有者'
        
        invalidate_qr_sessions_by_order(order_id)
        
        end_time = datetime.utcnow()
        cost, duration = calculate_cost(order.start_time, end_time, order.order_type)
        
        order.end_time = end_time
        order.duration = duration
        order.total_amount = cost
        order.status = 'completed'
        
        locker = Locker.query.get(order.locker_id)
        if locker:
            locker.status = 'available'
            locker.current_user_id = None
        
        record = UsageRecord(
            user_id=order.user_id,
            locker_id=order.locker_id,
            order_id=order.id,
            action='end_order',
            details=f'订单 {order.order_number} 结束，时长 {duration} 分钟，费用 {cost} 元'
        )
        db.session.add(record)
        
        db.session.commit()
        
        return True, f'订单已结束，费用 {cost} 元'
    
    @staticmethod
    def remote_release(order_id, admin_id):
        order = Order.query.get(order_id)
        if not order:
            return False, '订单不存在'
        
        invalidate_qr_sessions_by_order(order_id)
        
        open_log = OpenLog(
            order_id=order_id,
            user_id=order.user_id,
            locker_id=order.locker_id,
            open_method='remote',
            is_success=True
        )
        db.session.add(open_log)
        
        return OrderService.end_order(order_id, admin_id=admin_id)
    
    @staticmethod
    def pay_order(order_id, user_id):
        order = Order.query.get(order_id)
        if not order:
            return False, '订单不存在'
        
        if order.user_id != user_id:
            return False, '您不是订单所有者'
        
        if order.payment_status == 'paid':
            return False, '订单已支付'
        
        if order.status != 'completed':
            return False, '请先结束订单'
        
        user = User.query.get(user_id)
        if not user:
            return False, '用户不存在'
        
        if user.balance < order.total_amount:
            return False, '余额不足，请先充值'
        
        balance_before = user.balance
        user.balance -= order.total_amount
        order.payment_status = 'paid'
        order.paid_amount = order.total_amount
        
        transaction = Transaction(
            user_id=user_id,
            order_id=order.id,
            transaction_type='payment',
            amount=order.total_amount,
            balance_before=balance_before,
            balance_after=user.balance,
            description=f'支付订单 {order.order_number} 费用 {order.total_amount} 元'
        )
        db.session.add(transaction)
        
        db.session.commit()
        
        return True, '支付成功'
    
    @staticmethod
    def get_order_stats():
        from sqlalchemy import func
        
        total_orders = Order.query.count()
        active_orders = Order.query.filter_by(status='active').count()
        completed_orders = Order.query.filter_by(status='completed').count()
        
        total_revenue = db.session.query(
            func.sum(Order.paid_amount)
        ).filter(
            Order.payment_status == 'paid'
        ).scalar() or 0.0
        
        return {
            'total_orders': total_orders,
            'active_orders': active_orders,
            'completed_orders': completed_orders,
            'total_revenue': round(total_revenue, 2)
        }
    
    @staticmethod
    def get_open_logs(order_id=None, user_id=None, page=1, per_page=20):
        query = OpenLog.query
        if order_id:
            query = query.filter_by(order_id=order_id)
        if user_id:
            query = query.filter_by(user_id=user_id)
        
        query = query.order_by(OpenLog.created_at.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        return {
            'logs': [l.to_dict() for l in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }
    
    @staticmethod
    def get_qr_sessions(order_id=None, is_used=None):
        query = QRSession.query
        if order_id:
            query = query.filter_by(order_id=order_id)
        if is_used is not None:
            query = query.filter_by(is_used=is_used)
        
        query = query.order_by(QRSession.created_at.desc())
        return [s.to_dict() for s in query.all()]
