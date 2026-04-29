from app import db
from app.models import User, Transaction
from datetime import datetime

class UserService:
    @staticmethod
    def get_user_by_id(user_id):
        return User.query.get(user_id)
    
    @staticmethod
    def get_user_by_username(username):
        return User.query.filter_by(username=username).first()
    
    @staticmethod
    def get_user_by_phone(phone):
        return User.query.filter_by(phone=phone).first()
    
    @staticmethod
    def create_user(username, password, phone, email=None):
        if User.query.filter_by(username=username).first():
            return None, '用户名已存在'
        
        if User.query.filter_by(phone=phone).first():
            return None, '手机号已被注册'
        
        if email and User.query.filter_by(email=email).first():
            return None, '邮箱已被注册'
        
        user = User(
            username=username,
            phone=phone,
            email=email
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        return user, '注册成功'
    
    @staticmethod
    def authenticate(username, password):
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            if not user.is_active:
                return None, '账户已被禁用'
            return user, '登录成功'
        return None, '用户名或密码错误'
    
    @staticmethod
    def update_user(user_id, **kwargs):
        user = User.query.get(user_id)
        if not user:
            return None, '用户不存在'
        
        allowed_fields = ['phone', 'email']
        for key, value in kwargs.items():
            if key in allowed_fields:
                setattr(user, key, value)
        
        db.session.commit()
        return user, '更新成功'
    
    @staticmethod
    def change_password(user_id, old_password, new_password):
        user = User.query.get(user_id)
        if not user:
            return False, '用户不存在'
        
        if not user.check_password(old_password):
            return False, '原密码错误'
        
        user.set_password(new_password)
        db.session.commit()
        return True, '密码修改成功'
    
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
            description=f'充值 {amount} 元'
        )
        db.session.add(transaction)
        db.session.commit()
        
        return True, '充值成功'
    
    @staticmethod
    def pay_deposit(user_id, deposit_amount):
        user = User.query.get(user_id)
        if not user:
            return False, '用户不存在'
        
        if user.deposit > 0:
            return False, '您已缴纳押金'
        
        if user.balance < deposit_amount:
            return False, '余额不足，请先充值'
        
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
    def get_balance(user_id):
        user = User.query.get(user_id)
        if not user:
            return None, '用户不存在'
        return {
            'balance': user.balance,
            'deposit': user.deposit
        }, '查询成功'
    
    @staticmethod
    def get_transactions(user_id, page=1, per_page=20):
        query = Transaction.query.filter_by(user_id=user_id).order_by(
            Transaction.created_at.desc()
        )
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        return {
            'transactions': [t.to_dict() for t in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }
    
    @staticmethod
    def get_all_users(page=1, per_page=20):
        query = User.query.order_by(User.created_at.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        return {
            'users': [u.to_dict() for u in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }
    
    @staticmethod
    def toggle_user_status(user_id):
        user = User.query.get(user_id)
        if not user:
            return False, '用户不存在'
        
        user.is_active = not user.is_active
        db.session.commit()
        
        status = '启用' if user.is_active else '禁用'
        return True, f'用户已{status}'
