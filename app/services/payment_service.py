from app import db
from app.models import User, Transaction, Order
from datetime import datetime
from flask import current_app

class PaymentService:
    @staticmethod
    def recharge(user_id, amount):
        user = User.query.get(user_id)
        if not user:
            return False, '用户不存在'
        
        if amount <= 0:
            return False, '充值金额必须大于0'
        
        balance_before = user.balance
        user.balance += amount
        
        transaction = Transaction(
            user_id=user_id,
            transaction_type='recharge',
            amount=amount,
            balance_before=balance_before,
            balance_after=user.balance,
            description=f'账户充值 {amount} 元'
        )
        db.session.add(transaction)
        db.session.commit()
        
        return True, '充值成功'
    
    @staticmethod
    def pay_deposit(user_id):
        user = User.query.get(user_id)
        if not user:
            return False, '用户不存在'
        
        if user.deposit > 0:
            return False, '您已缴纳押金'
        
        deposit_amount = current_app.config.get('DEPOSIT_AMOUNT', 50.0)
        
        if user.balance < deposit_amount:
            return False, f'余额不足，请先充值 {deposit_amount} 元'
        
        balance_before = user.balance
        user.balance -= deposit_amount
        user.deposit += deposit_amount
        
        transaction = Transaction(
            user_id=user_id,
            transaction_type='deposit',
            amount=deposit_amount,
            balance_before=balance_before,
            balance_after=user.balance,
            description=f'缴纳押金 {deposit_amount} 元'
        )
        db.session.add(transaction)
        db.session.commit()
        
        return True, '押金缴纳成功'
    
    @staticmethod
    def refund_deposit(user_id):
        user = User.query.get(user_id)
        if not user:
            return False, '用户不存在'
        
        if user.deposit <= 0:
            return False, '您没有缴纳押金'
        
        from app.services.order_service import OrderService
        active_orders = OrderService.get_active_orders_by_user(user_id)
        if active_orders:
            return False, '您有正在使用的储物柜，请先结束使用'
        
        deposit_amount = user.deposit
        balance_before = user.balance
        user.balance += deposit_amount
        user.deposit = 0
        
        transaction = Transaction(
            user_id=user_id,
            transaction_type='deposit_refund',
            amount=deposit_amount,
            balance_before=balance_before,
            balance_after=user.balance,
            description=f'退还押金 {deposit_amount} 元'
        )
        db.session.add(transaction)
        db.session.commit()
        
        return True, '押金退还成功'
    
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
            return False, f'余额不足，请先充值 {order.total_amount - user.balance} 元'
        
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
    def get_transactions(user_id=None, page=1, per_page=20):
        query = Transaction.query
        if user_id:
            query = query.filter_by(user_id=user_id)
        query = query.order_by(Transaction.created_at.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        return {
            'transactions': [t.to_dict() for t in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }
    
    @staticmethod
    def get_balance(user_id):
        user = User.query.get(user_id)
        if not user:
            return None, '用户不存在'
        
        return {
            'balance': user.balance,
            'deposit': user.deposit
        }, '查询成功'
    
    @staticmethod
    def get_financial_stats():
        from sqlalchemy import func
        
        total_recharge = db.session.query(
            func.sum(Transaction.amount)
        ).filter(
            Transaction.transaction_type == 'recharge'
        ).scalar() or 0.0
        
        total_payment = db.session.query(
            func.sum(Transaction.amount)
        ).filter(
            Transaction.transaction_type == 'payment'
        ).scalar() or 0.0
        
        total_deposit = db.session.query(
            func.sum(Transaction.amount)
        ).filter(
            Transaction.transaction_type == 'deposit'
        ).scalar() or 0.0
        
        total_deposit_refund = db.session.query(
            func.sum(Transaction.amount)
        ).filter(
            Transaction.transaction_type == 'deposit_refund'
        ).scalar() or 0.0
        
        return {
            'total_recharge': round(total_recharge, 2),
            'total_payment': round(total_payment, 2),
            'total_deposit': round(total_deposit, 2),
            'total_deposit_refund': round(total_deposit_refund, 2),
            'net_deposit': round(total_deposit - total_deposit_refund, 2)
        }
