from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.api import api_bp
from app.services.user_service import UserService
from app.services.locker_service import LockerService
from app.services.order_service import OrderService
from app.services.fault_service import FaultService
from app.services.payment_service import PaymentService

def admin_required():
    current_user_id = get_jwt_identity()
    user = UserService.get_user_by_id(current_user_id)
    return user and user.is_admin

@api_bp.route('/admin/users', methods=['GET'])
@jwt_required()
def get_all_users():
    if not admin_required():
        return jsonify({'success': False, 'message': '需要管理员权限'}), 403
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    result = UserService.get_all_users(page, per_page)
    return jsonify({
        'success': True,
        'data': result
    }), 200

@api_bp.route('/admin/users/<int:user_id>/toggle-status', methods=['POST'])
@jwt_required()
def toggle_user_status(user_id):
    if not admin_required():
        return jsonify({'success': False, 'message': '需要管理员权限'}), 403
    
    success, message = UserService.toggle_user_status(user_id)
    if not success:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({
        'success': True,
        'message': message
    }), 200

@api_bp.route('/admin/lockers', methods=['POST'])
@jwt_required()
def create_locker():
    if not admin_required():
        return jsonify({'success': False, 'message': '需要管理员权限'}), 403
    
    data = request.get_json()
    locker_code = data.get('locker_code')
    location = data.get('location')
    size = data.get('size', 'medium')
    notes = data.get('notes')
    
    if not all([locker_code, location]):
        return jsonify({'success': False, 'message': '柜子编号和位置为必填项'}), 400
    
    locker, message = LockerService.create_locker(locker_code, location, size, notes)
    if not locker:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({
        'success': True,
        'message': message,
        'data': locker.to_dict()
    }), 201

@api_bp.route('/admin/lockers/<int:locker_id>', methods=['PUT'])
@jwt_required()
def update_locker(locker_id):
    if not admin_required():
        return jsonify({'success': False, 'message': '需要管理员权限'}), 403
    
    data = request.get_json()
    locker, message = LockerService.update_locker(locker_id, **data)
    if not locker:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({
        'success': True,
        'message': message,
        'data': locker.to_dict()
    }), 200

@api_bp.route('/admin/lockers/<int:locker_id>', methods=['DELETE'])
@jwt_required()
def delete_locker(locker_id):
    if not admin_required():
        return jsonify({'success': False, 'message': '需要管理员权限'}), 403
    
    success, message = LockerService.delete_locker(locker_id)
    if not success:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({
        'success': True,
        'message': message
    }), 200

@api_bp.route('/admin/lockers/<int:locker_id>/repair', methods=['POST'])
@jwt_required()
def repair_locker(locker_id):
    if not admin_required():
        return jsonify({'success': False, 'message': '需要管理员权限'}), 403
    
    current_user_id = get_jwt_identity()
    data = request.get_json()
    notes = data.get('notes')
    
    success, message = LockerService.repair_locker(locker_id, current_user_id, notes)
    if not success:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({
        'success': True,
        'message': message
    }), 200

@api_bp.route('/admin/orders/<int:order_id>/release', methods=['POST'])
@jwt_required()
def remote_release_order(order_id):
    if not admin_required():
        return jsonify({'success': False, 'message': '需要管理员权限'}), 403
    
    current_user_id = get_jwt_identity()
    success, message = OrderService.remote_release(order_id, current_user_id)
    if not success:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({
        'success': True,
        'message': message
    }), 200

@api_bp.route('/admin/faults/<int:report_id>/assign', methods=['POST'])
@jwt_required()
def assign_fault_report(report_id):
    if not admin_required():
        return jsonify({'success': False, 'message': '需要管理员权限'}), 403
    
    current_user_id = get_jwt_identity()
    success, message = FaultService.assign_report(report_id, current_user_id)
    if not success:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({
        'success': True,
        'message': message
    }), 200

@api_bp.route('/admin/faults/<int:report_id>/resolve', methods=['POST'])
@jwt_required()
def resolve_fault_report(report_id):
    if not admin_required():
        return jsonify({'success': False, 'message': '需要管理员权限'}), 403
    
    current_user_id = get_jwt_identity()
    data = request.get_json()
    solution = data.get('solution')
    
    if not solution:
        return jsonify({'success': False, 'message': '解决方案为必填项'}), 400
    
    success, message = FaultService.resolve_report(report_id, current_user_id, solution)
    if not success:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({
        'success': True,
        'message': message
    }), 200

@api_bp.route('/admin/dashboard', methods=['GET'])
@jwt_required()
def get_dashboard():
    if not admin_required():
        return jsonify({'success': False, 'message': '需要管理员权限'}), 403
    
    locker_stats = LockerService.get_locker_status_stats()
    order_stats = OrderService.get_order_stats()
    fault_stats = FaultService.get_fault_stats()
    financial_stats = PaymentService.get_financial_stats()
    
    return jsonify({
        'success': True,
        'data': {
            'locker_stats': locker_stats,
            'order_stats': order_stats,
            'fault_stats': fault_stats,
            'financial_stats': financial_stats
        }
    }), 200
