from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.api import api_bp
from app.services.locker_service import LockerService

@api_bp.route('/lockers', methods=['GET'])
@jwt_required()
def get_lockers():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    status = request.args.get('status', None)
    
    if status == 'available':
        lockers = LockerService.get_available_lockers()
        return jsonify({
            'success': True,
            'data': {'lockers': lockers}
        }), 200
    
    result = LockerService.get_all_lockers(page, per_page)
    return jsonify({
        'success': True,
        'data': result
    }), 200

@api_bp.route('/lockers/<int:locker_id>', methods=['GET'])
@jwt_required()
def get_locker(locker_id):
    locker = LockerService.get_locker_by_id(locker_id)
    if not locker:
        return jsonify({'success': False, 'message': '柜子不存在'}), 404
    
    return jsonify({
        'success': True,
        'data': locker.to_dict()
    }), 200

@api_bp.route('/lockers/stats', methods=['GET'])
@jwt_required()
def get_locker_stats():
    stats = LockerService.get_locker_status_stats()
    return jsonify({
        'success': True,
        'data': stats
    }), 200

@api_bp.route('/lockers/<int:locker_id>/records', methods=['GET'])
@jwt_required()
def get_locker_records(locker_id):
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    result = LockerService.get_usage_records(locker_id=locker_id, page=page, per_page=per_page)
    return jsonify({
        'success': True,
        'data': result
    }), 200

@api_bp.route('/lockers/available', methods=['GET'])
@jwt_required()
def get_available():
    lockers = LockerService.get_available_lockers()
    return jsonify({
        'success': True,
        'data': {'lockers': lockers}
    }), 200
