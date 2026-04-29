from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.api import api_bp
from app.services.fault_service import FaultService
from app.services.user_service import UserService

@api_bp.route('/faults', methods=['POST'])
@jwt_required()
def create_fault_report():
    current_user_id = get_jwt_identity()
    data = request.get_json()
    
    locker_id = data.get('locker_id')
    fault_type = data.get('fault_type')
    description = data.get('description')
    images = data.get('images')
    
    if not all([locker_id, fault_type, description]):
        return jsonify({'success': False, 'message': '柜子ID、故障类型和描述为必填项'}), 400
    
    report, message = FaultService.create_report(
        locker_id, current_user_id, fault_type, description, images
    )
    
    if not report:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({
        'success': True,
        'message': message,
        'data': report.to_dict()
    }), 201

@api_bp.route('/faults', methods=['GET'])
@jwt_required()
def get_my_reports():
    current_user_id = get_jwt_identity()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status', None)
    
    user = UserService.get_user_by_id(current_user_id)
    if user.is_admin:
        result = FaultService.get_all_reports(page, per_page, status)
    else:
        result = FaultService.get_reports_by_user(current_user_id, page, per_page)
    
    return jsonify({
        'success': True,
        'data': result
    }), 200

@api_bp.route('/faults/<int:report_id>', methods=['GET'])
@jwt_required()
def get_report(report_id):
    current_user_id = get_jwt_identity()
    report = FaultService.get_report_by_id(report_id)
    
    if not report:
        return jsonify({'success': False, 'message': '报告不存在'}), 404
    
    user = UserService.get_user_by_id(current_user_id)
    if not user.is_admin and report.user_id != current_user_id:
        return jsonify({'success': False, 'message': '无权访问此报告'}), 403
    
    return jsonify({
        'success': True,
        'data': report.to_dict()
    }), 200

@api_bp.route('/faults/<int:report_id>/cancel', methods=['POST'])
@jwt_required()
def cancel_report(report_id):
    current_user_id = get_jwt_identity()
    report = FaultService.get_report_by_id(report_id)
    
    if not report:
        return jsonify({'success': False, 'message': '报告不存在'}), 404
    
    if report.user_id != current_user_id:
        return jsonify({'success': False, 'message': '无权操作此报告'}), 403
    
    success, message = FaultService.cancel_report(report_id, current_user_id)
    if not success:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({
        'success': True,
        'message': message
    }), 200

@api_bp.route('/faults/stats', methods=['GET'])
@jwt_required()
def get_fault_stats():
    current_user_id = get_jwt_identity()
    user = UserService.get_user_by_id(current_user_id)
    
    if not user.is_admin:
        return jsonify({'success': False, 'message': '需要管理员权限'}), 403
    
    stats = FaultService.get_fault_stats()
    return jsonify({
        'success': True,
        'data': stats
    }), 200
