from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.api import api_bp
from app.services.payment_service import PaymentService
from app.services.user_service import UserService

@api_bp.route('/payments/recharge', methods=['POST'])
@jwt_required()
def recharge():
    current_user_id = get_jwt_identity()
    data = request.get_json()
    
    amount = data.get('amount')
    if not amount or amount <= 0:
        return jsonify({'success': False, 'message': '请输入有效的充值金额'}), 400
    
    success, message = PaymentService.recharge(current_user_id, amount)
    if not success:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({
        'success': True,
        'message': message
    }), 200

@api_bp.route('/payments/deposit', methods=['POST'])
@jwt_required()
def pay_deposit():
    current_user_id = get_jwt_identity()
    
    success, message = PaymentService.pay_deposit(current_user_id)
    if not success:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({
        'success': True,
        'message': message
    }), 200

@api_bp.route('/payments/deposit/refund', methods=['POST'])
@jwt_required()
def refund_deposit():
    current_user_id = get_jwt_identity()
    
    success, message = PaymentService.refund_deposit(current_user_id)
    if not success:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({
        'success': True,
        'message': message
    }), 200

@api_bp.route('/payments/balance', methods=['GET'])
@jwt_required()
def get_balance():
    current_user_id = get_jwt_identity()
    
    result, message = PaymentService.get_balance(current_user_id)
    if not result:
        return jsonify({'success': False, 'message': message}), 404
    
    return jsonify({
        'success': True,
        'data': result
    }), 200

@api_bp.route('/payments/transactions', methods=['GET'])
@jwt_required()
def get_transactions():
    current_user_id = get_jwt_identity()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    result = PaymentService.get_transactions(user_id=current_user_id, page=page, per_page=per_page)
    return jsonify({
        'success': True,
        'data': result
    }), 200

@api_bp.route('/payments/financial-stats', methods=['GET'])
@jwt_required()
def get_financial_stats():
    current_user_id = get_jwt_identity()
    user = UserService.get_user_by_id(current_user_id)
    
    if not user.is_admin:
        return jsonify({'success': False, 'message': '需要管理员权限'}), 403
    
    stats = PaymentService.get_financial_stats()
    return jsonify({
        'success': True,
        'data': stats
    }), 200
