from app import db
from app.models import FaultReport, Locker, User, UsageRecord
from app.utils import generate_report_code
from datetime import datetime

class FaultService:
    @staticmethod
    def create_report(locker_id, user_id, fault_type, description, images=None):
        locker = Locker.query.get(locker_id)
        if not locker:
            return None, '柜子不存在'
        
        user = User.query.get(user_id)
        if not user:
            return None, '用户不存在'
        
        report_code = generate_report_code()
        
        report = FaultReport(
            locker_id=locker_id,
            user_id=user_id,
            report_code=report_code,
            fault_type=fault_type,
            description=description,
            images=images,
            status='pending'
        )
        
        db.session.add(report)
        
        if locker.status == 'available' or locker.status == 'occupied':
            locker.status = 'fault'
        
        record = UsageRecord(
            user_id=user_id,
            locker_id=locker_id,
            action='report_fault',
            details=f'故障报告 {report_code}: {fault_type} - {description}'
        )
        db.session.add(record)
        
        db.session.commit()
        
        return report, '故障报告提交成功'
    
    @staticmethod
    def get_report_by_id(report_id):
        return FaultReport.query.get(report_id)
    
    @staticmethod
    def get_report_by_code(report_code):
        return FaultReport.query.filter_by(report_code=report_code).first()
    
    @staticmethod
    def get_reports_by_user(user_id, page=1, per_page=20):
        query = FaultReport.query.filter_by(user_id=user_id).order_by(
            FaultReport.created_at.desc()
        )
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        return {
            'reports': [r.to_dict() for r in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }
    
    @staticmethod
    def get_all_reports(page=1, per_page=20, status=None):
        query = FaultReport.query
        if status:
            query = query.filter_by(status=status)
        query = query.order_by(FaultReport.created_at.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        return {
            'reports': [r.to_dict() for r in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }
    
    @staticmethod
    def assign_report(report_id, admin_id):
        report = FaultReport.query.get(report_id)
        if not report:
            return False, '报告不存在'
        
        if report.status != 'pending':
            return False, '报告已处理或已分配'
        
        admin = User.query.get(admin_id)
        if not admin or not admin.is_admin:
            return False, '无效的管理员'
        
        report.assigned_to = admin_id
        report.status = 'processing'
        
        db.session.commit()
        
        return True, '报告已分配'
    
    @staticmethod
    def resolve_report(report_id, admin_id, solution):
        report = FaultReport.query.get(report_id)
        if not report:
            return False, '报告不存在'
        
        if report.status == 'resolved':
            return False, '报告已解决'
        
        admin = User.query.get(admin_id)
        if not admin or not admin.is_admin:
            return False, '无效的管理员'
        
        report.status = 'resolved'
        report.solution = solution
        report.resolved_at = datetime.utcnow()
        
        locker = Locker.query.get(report.locker_id)
        if locker:
            locker.status = 'available'
            locker.last_maintenance = datetime.utcnow()
        
        record = UsageRecord(
            user_id=admin_id,
            locker_id=report.locker_id,
            action='resolve_fault',
            details=f'故障报告 {report.report_code} 已解决: {solution}'
        )
        db.session.add(record)
        
        db.session.commit()
        
        return True, '报告已解决'
    
    @staticmethod
    def cancel_report(report_id, user_id):
        report = FaultReport.query.get(report_id)
        if not report:
            return False, '报告不存在'
        
        if report.user_id != user_id:
            return False, '您不是报告提交者'
        
        if report.status != 'pending':
            return False, '报告已开始处理，无法取消'
        
        report.status = 'cancelled'
        
        db.session.commit()
        
        return True, '报告已取消'
    
    @staticmethod
    def get_fault_stats():
        from sqlalchemy import func
        
        total_reports = FaultReport.query.count()
        pending_reports = FaultReport.query.filter_by(status='pending').count()
        processing_reports = FaultReport.query.filter_by(status='processing').count()
        resolved_reports = FaultReport.query.filter_by(status='resolved').count()
        cancelled_reports = FaultReport.query.filter_by(status='cancelled').count()
        
        fault_types = db.session.query(
            FaultReport.fault_type,
            func.count(FaultReport.id).label('count')
        ).group_by(FaultReport.fault_type).all()
        
        type_stats = {ft[0]: ft[1] for ft in fault_types}
        
        return {
            'total_reports': total_reports,
            'pending_reports': pending_reports,
            'processing_reports': processing_reports,
            'resolved_reports': resolved_reports,
            'cancelled_reports': cancelled_reports,
            'fault_types': type_stats
        }
