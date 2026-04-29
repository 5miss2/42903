from app import db
from app.models import Locker, UsageRecord
from datetime import datetime

class LockerService:
    @staticmethod
    def get_all_lockers(page=1, per_page=50):
        query = Locker.query.order_by(Locker.locker_code)
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        return {
            'lockers': [l.to_dict() for l in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }
    
    @staticmethod
    def get_available_lockers():
        lockers = Locker.query.filter_by(status='available').all()
        return [l.to_dict() for l in lockers]
    
    @staticmethod
    def get_locker_by_id(locker_id):
        return Locker.query.get(locker_id)
    
    @staticmethod
    def get_locker_by_code(locker_code):
        return Locker.query.filter_by(locker_code=locker_code).first()
    
    @staticmethod
    def create_locker(locker_code, location, size='medium', notes=None):
        if Locker.query.filter_by(locker_code=locker_code).first():
            return None, '柜子编号已存在'
        
        locker = Locker(
            locker_code=locker_code,
            location=location,
            size=size,
            status='available',
            notes=notes
        )
        db.session.add(locker)
        db.session.commit()
        
        return locker, '柜子创建成功'
    
    @staticmethod
    def update_locker(locker_id, **kwargs):
        locker = Locker.query.get(locker_id)
        if not locker:
            return None, '柜子不存在'
        
        allowed_fields = ['location', 'size', 'notes']
        for key, value in kwargs.items():
            if key in allowed_fields:
                setattr(locker, key, value)
        
        db.session.commit()
        return locker, '更新成功'
    
    @staticmethod
    def delete_locker(locker_id):
        locker = Locker.query.get(locker_id)
        if not locker:
            return False, '柜子不存在'
        
        if locker.status != 'available':
            return False, '柜子正在使用或故障，无法删除'
        
        db.session.delete(locker)
        db.session.commit()
        return True, '柜子删除成功'
    
    @staticmethod
    def occupy_locker(locker_id, user_id):
        locker = Locker.query.get(locker_id)
        if not locker:
            return False, '柜子不存在'
        
        if locker.status != 'available':
            return False, '柜子不可用'
        
        locker.status = 'occupied'
        locker.current_user_id = user_id
        
        record = UsageRecord(
            user_id=user_id,
            locker_id=locker_id,
            action='occupy',
            details=f'用户 {user_id} 开始使用柜子 {locker.locker_code}'
        )
        db.session.add(record)
        db.session.commit()
        
        return True, '柜子已占用'
    
    @staticmethod
    def release_locker(locker_id, user_id):
        locker = Locker.query.get(locker_id)
        if not locker:
            return False, '柜子不存在'
        
        if locker.status != 'occupied':
            return False, '柜子未被占用'
        
        if locker.current_user_id != user_id:
            return False, '您不是当前使用者'
        
        locker.status = 'available'
        locker.current_user_id = None
        
        record = UsageRecord(
            user_id=user_id,
            locker_id=locker_id,
            action='release',
            details=f'用户 {user_id} 释放柜子 {locker.locker_code}'
        )
        db.session.add(record)
        db.session.commit()
        
        return True, '柜子已释放'
    
    @staticmethod
    def set_locker_fault(locker_id, user_id, notes=None):
        locker = Locker.query.get(locker_id)
        if not locker:
            return False, '柜子不存在'
        
        locker.status = 'fault'
        
        record = UsageRecord(
            user_id=user_id,
            locker_id=locker_id,
            action='report_fault',
            details=notes or f'柜子 {locker.locker_code} 被标记为故障'
        )
        db.session.add(record)
        db.session.commit()
        
        return True, '柜子已标记为故障'
    
    @staticmethod
    def repair_locker(locker_id, admin_id, notes=None):
        locker = Locker.query.get(locker_id)
        if not locker:
            return False, '柜子不存在'
        
        locker.status = 'available'
        locker.last_maintenance = datetime.utcnow()
        locker.notes = notes
        
        record = UsageRecord(
            user_id=admin_id,
            locker_id=locker_id,
            action='repair',
            details=notes or f'柜子 {locker.locker_code} 已修复'
        )
        db.session.add(record)
        db.session.commit()
        
        return True, '柜子已修复'
    
    @staticmethod
    def get_locker_status_stats():
        stats = {
            'total': Locker.query.count(),
            'available': Locker.query.filter_by(status='available').count(),
            'occupied': Locker.query.filter_by(status='occupied').count(),
            'fault': Locker.query.filter_by(status='fault').count()
        }
        return stats
    
    @staticmethod
    def get_usage_records(locker_id=None, user_id=None, page=1, per_page=20):
        query = UsageRecord.query
        if locker_id:
            query = query.filter_by(locker_id=locker_id)
        if user_id:
            query = query.filter_by(user_id=user_id)
        
        query = query.order_by(UsageRecord.timestamp.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        return {
            'records': [r.to_dict() for r in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }
