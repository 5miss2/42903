from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.api import api_bp
from app.services.order_service import OrderService
from app.services.user_service import UserService

@api_bp.route('/orders', methods=['POST'])
@jwt_required()
def create_order():
    current_user_id = get_jwt_identity()
    data = request.get_json()
    
    locker_id = data.get('locker_id')
    order_type = data.get('order_type', 'hourly')
    duration_hours = data.get('duration_hours', 1)
    
    if not locker_id:
        return jsonify({'success': False, 'message': '柜子ID为必填项'}), 400
    
    order, message = OrderService.create_order(
        current_user_id, locker_id, order_type, duration_hours
    )
    
    if not order:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({
        'success': True,
        'message': message,
        'data': order.to_dict()
    }), 201

@api_bp.route('/orders', methods=['GET'])
@jwt_required()
def get_my_orders():
    current_user_id = get_jwt_identity()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status', None)
    
    user = UserService.get_user_by_id(current_user_id)
    if user.is_admin and status:
        result = OrderService.get_all_orders(page, per_page, status)
    else:
        result = OrderService.get_orders_by_user(current_user_id, page, per_page)
    
    return jsonify({
        'success': True,
        'data': result
    }), 200

@api_bp.route('/orders/<int:order_id>', methods=['GET'])
@jwt_required()
def get_order(order_id):
    current_user_id = get_jwt_identity()
    order = OrderService.get_order_by_id(order_id)
    
    if not order:
        return jsonify({'success': False, 'message': '订单不存在'}), 404
    
    user = UserService.get_user_by_id(current_user_id)
    if not user.is_admin and order.user_id != current_user_id:
        return jsonify({'success': False, 'message': '无权访问此订单'}), 403
    
    return jsonify({
        'success': True,
        'data': order.to_dict()
    }), 200

@api_bp.route('/orders/active', methods=['GET'])
@jwt_required()
def get_active_orders():
    current_user_id = get_jwt_identity()
    orders = OrderService.get_active_orders_by_user(current_user_id)
    
    return jsonify({
        'success': True,
        'data': {'orders': [o.to_dict() for o in orders]}
    }), 200

@api_bp.route('/orders/<int:order_id>/qr', methods=['POST'])
@jwt_required()
def generate_qr(order_id):
    current_user_id = get_jwt_identity()
    order = OrderService.get_order_by_id(order_id)
    
    if not order:
        return jsonify({'success': False, 'message': '订单不存在'}), 404
    
    if order.user_id != current_user_id:
        return jsonify({'success': False, 'message': '无权访问此订单'}), 403
    
    result, message = OrderService.generate_qr_for_order(order_id)
    if not result:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({
        'success': True,
        'message': message,
        'data': {
            'qr_image': result['qr_image'],
            'expire_time': result['expire_time'].strftime('%Y-%m-%d %H:%M:%S')
        }
    }), 200

@api_bp.route('/orders/<int:order_id>/open', methods=['POST'])
@jwt_required()
def open_locker(order_id):
    current_user_id = get_jwt_identity()
    data = request.get_json()
    qr_token = data.get('qr_token')
    
    if not qr_token:
        return jsonify({'success': False, 'message': '缺少二维码令牌'}), 400
    
    order = OrderService.get_order_by_id(order_id)
    if not order:
        return jsonify({'success': False, 'message': '订单不存在'}), 404
    
    if order.user_id != current_user_id:
        return jsonify({'success': False, 'message': '无权访问此订单'}), 403
    
    success, message = OrderService.open_locker_with_qr(order_id, qr_token)
    if not success:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({
        'success': True,
        'message': message
    }), 200

@api_bp.route('/orders/<int:order_id>/end', methods=['POST'])
@jwt_required()
def end_order(order_id):
    current_user_id = get_jwt_identity()
    order = OrderService.get_order_by_id(order_id)
    
    if not order:
        return jsonify({'success': False, 'message': '订单不存在'}), 404
    
    if order.user_id != current_user_id:
        return jsonify({'success': False, 'message': '无权访问此订单'}), 403
    
    success, message = OrderService.end_order(order_id, user_id=current_user_id)
    if not success:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({
        'success': True,
        'message': message
    }), 200

@api_bp.route('/orders/<int:order_id>/pay', methods=['POST'])
@jwt_required()
def pay_order(order_id):
    current_user_id = get_jwt_identity()
    order = OrderService.get_order_by_id(order_id)
    
    if not order:
        return jsonify({'success': False, 'message': '订单不存在'}), 404
    
    if order.user_id != current_user_id:
        return jsonify({'success': False, 'message': '无权访问此订单'}), 403
    
    success, message = OrderService.pay_order(order_id, current_user_id)
    if not success:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({
        'success': True,
        'message': message
    }), 200

@api_bp.route('/orders/stats', methods=['GET'])
@jwt_required()
def get_order_stats():
    current_user_id = get_jwt_identity()
    user = UserService.get_user_by_id(current_user_id)
    
    if not user.is_admin:
        return jsonify({'success': False, 'message': '需要管理员权限'}), 403
    
    stats = OrderService.get_order_stats()
    return jsonify({
        'success': True,
        'data': stats
    }), 200
