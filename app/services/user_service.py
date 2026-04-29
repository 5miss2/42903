from app import db
from app.models import User, Transaction
from datetime import datetime
import re

class UserService:
    MIN_PASSWORD_LENGTH = 6
    MAX_PASSWORD_LENGTH = 32
    
    @staticmethod
    def validate_password(password):
        if not password:
            return False, '密码不能为空'
        
        if len(password) < UserService.MIN_PASSWORD_LENGTH:
            return False, f'密码长度不能少于 {UserService.MIN_PASSWORD_LENGTH} 位'
        
        if len(password) > UserService.MAX_PASSWORD_LENGTH:
            return False, f'密码长度不能超过 {UserService.MAX_PASSWORD_LENGTH} 位'
        
        if not re.search(r'[A-Za-z]', password):
            return False, '密码必须包含至少一个字母'
        
        if not re.search(r'[0-9]', password):
            return False, '密码必须包含至少一个数字'
        
        common_passwords = ['123456', 'password', '12345678', 'qwerty', '123456789']
        if password.lower() in common_passwords:
            return False, '密码过于简单，请使用更复杂的密码'
        
        return True, '密码强度符合要求'
    
    @staticmethod
    def validate_phone(phone):
        if not phone:
            return False, '手机号不能为空'
        
        phone_pattern = r'^1[3-9]\d{9}$'
        if not re.match(phone_pattern, phone):
            return False, '请输入正确的手机号'
        
        return True, '手机号格式正确'
    
    @staticmethod
    def validate_username(username):
        if not username:
            return False, '用户名不能为空'
        
        if len(username) < 2:
            return False, '用户名长度不能少于2位'
        
        if len(username) > 20:
            return False, '用户名长度不能超过20位'
        
        if not re.match(r'^[a-zA-Z0-9_\u4e00-\u9fa5]+$', username):
            return False, '用户名只能包含字母、数字、下划线和中文'
        
        return True, '用户名格式正确'
    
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
        valid, msg = UserService.validate_username(username)
        if not valid:
            return None, msg
        
        valid, msg = UserService.validate_phone(phone)
        if not valid:
            return None, msg
        
        valid, msg = UserService.validate_password(password)
        if not valid:
            return None, msg
        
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
                if key == 'phone' and value:
                    valid, msg = UserService.validate_phone(value)
                    if not valid:
                        return None, msg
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
        
        valid, msg = UserService.validate_password(new_password)
        if not valid:
            return False, msg
        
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
