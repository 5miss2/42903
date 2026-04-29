from app import db
from app.models import Order, Locker, User, UsageRecord, Transaction
from app.utils import generate_order_number, generate_locker_qr, calculate_cost, calculate_expected_end_time
from datetime import datetime
from flask import current_app

class OrderService:
    @staticmethod
    def create_order(user_id, locker_id, order_type='hourly', duration_hours=1):
        user = User.query.get(user_id)
        if not user:
            return None, '用户不存在'
        
        if user.deposit <= 0:
            return None, '请先缴纳押金'
        
        locker = Locker.query.get(locker_id)
        if not locker:
            return None, '柜子不存在'
        
        if locker.status != 'available':
            return None, '柜子不可用'
        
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
    def generate_qr_for_order(order_id):
        order = Order.query.get(order_id)
        if not order:
            return None, '订单不存在'
        
        if order.status != 'active':
            return None, '订单已结束'
        
        qr_result = generate_locker_qr(order.id, order.locker_id, order.user_id)
        
        order.qr_code = str(qr_result['qr_data'])
        order.qr_expire_time = qr_result['expire_time']
        
        db.session.commit()
        
        return qr_result, '二维码生成成功'
    
    @staticmethod
    def open_locker_with_qr(order_id, qr_token):
        order = Order.query.get(order_id)
        if not order:
            return False, '订单不存在'
        
        if order.status != 'active':
            return False, '订单已结束'
        
        from app.utils.qr_generator import verify_qr_token
        if not order.qr_code or not order.qr_expire_time:
            return False, '请先获取开门二维码'
        
        valid, message = verify_qr_token(qr_token, order.qr_code, order.qr_expire_time)
        if not valid:
            return False, message
        
        record = UsageRecord(
            user_id=order.user_id,
            locker_id=order.locker_id,
            order_id=order.id,
            action='open_locker',
            details=f'使用二维码打开柜子'
        )
        db.session.add(record)
        db.session.commit()
        
        return True, '柜子已打开'
    
    @staticmethod
    def end_order(order_id, user_id=None, admin_id=None):
        order = Order.query.get(order_id)
        if not order:
            return False, '订单不存在'
        
        if order.status != 'active':
            return False, '订单已结束'
        
        if user_id and order.user_id != user_id:
            return False, '您不是订单所有者'
        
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
