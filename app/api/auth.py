from flask import request, jsonify
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required, get_jwt_identity
from app.api import api_bp
from app.services.user_service import UserService

@api_bp.route('/auth/register', methods=['POST'])
def register():
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': '请求数据为空'}), 400
    
    username = data.get('username')
    password = data.get('password')
    phone = data.get('phone')
    email = data.get('email')
    
    if not all([username, password, phone]):
        return jsonify({'success': False, 'message': '用户名、密码和手机号为必填项'}), 400
    
    user, message = UserService.create_user(username, password, phone, email)
    if not user:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({
        'success': True,
        'message': message,
        'data': user.to_dict()
    }), 201

@api_bp.route('/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': '请求数据为空'}), 400
    
    username = data.get('username')
    password = data.get('password')
    
    if not all([username, password]):
        return jsonify({'success': False, 'message': '用户名和密码为必填项'}), 400
    
    user, message = UserService.authenticate(username, password)
    if not user:
        return jsonify({'success': False, 'message': message}), 401
    
    access_token = create_access_token(identity=user.id)
    refresh_token = create_refresh_token(identity=user.id)
    
    return jsonify({
        'success': True,
        'message': '登录成功',
        'data': {
            'user': user.to_dict(),
            'access_token': access_token,
            'refresh_token': refresh_token
        }
    }), 200

@api_bp.route('/auth/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    current_user_id = get_jwt_identity()
    access_token = create_access_token(identity=current_user_id)
    return jsonify({
        'success': True,
        'data': {'access_token': access_token}
    }), 200

@api_bp.route('/auth/profile', methods=['GET'])
@jwt_required()
def get_profile():
    current_user_id = get_jwt_identity()
    user = UserService.get_user_by_id(current_user_id)
    if not user:
        return jsonify({'success': False, 'message': '用户不存在'}), 404
    
    return jsonify({
        'success': True,
        'data': user.to_dict()
    }), 200

@api_bp.route('/auth/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    current_user_id = get_jwt_identity()
    data = request.get_json()
    
    user, message = UserService.update_user(current_user_id, **data)
    if not user:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({
        'success': True,
        'message': message,
        'data': user.to_dict()
    }), 200

@api_bp.route('/auth/change-password', methods=['POST'])
@jwt_required()
def change_password():
    current_user_id = get_jwt_identity()
    data = request.get_json()
    
    old_password = data.get('old_password')
    new_password = data.get('new_password')
    
    if not all([old_password, new_password]):
        return jsonify({'success': False, 'message': '原密码和新密码为必填项'}), 400
    
    success, message = UserService.change_password(current_user_id, old_password, new_password)
    if not success:
        return jsonify({'success': False, 'message': message}), 400
    
    return jsonify({
        'success': True,
        'message': message
    }), 200

@api_bp.route('/auth/balance', methods=['GET'])
@jwt_required()
def get_balance():
    current_user_id = get_jwt_identity()
    result, message = UserService.get_balance(current_user_id)
    if not result:
        return jsonify({'success': False, 'message': message}), 404
    
    return jsonify({
        'success': True,
        'data': result
    }), 200

@api_bp.route('/auth/transactions', methods=['GET'])
@jwt_required()
def get_transactions():
    current_user_id = get_jwt_identity()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    result = UserService.get_transactions(current_user_id, page, per_page)
    return jsonify({
        'success': True,
        'data': result
    }), 200
