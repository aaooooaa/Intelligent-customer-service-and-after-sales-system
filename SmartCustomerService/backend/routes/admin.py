from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.user import UserModel
from models.repair_order import RepairOrderModel

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/statistics', methods=['GET'])
@jwt_required()
def get_statistics():
    user_id = get_jwt_identity()
    user = UserModel.find_by_id(user_id)
    
    if not user or user['user_level'] < 10:
        return jsonify({'message': '无权限'}), 403
    
    stats = RepairOrderModel.get_statistics()
    return jsonify(stats)

@admin_bp.route('/users', methods=['GET'])
@jwt_required()
def get_users():
    user_id = get_jwt_identity()
    user = UserModel.find_by_id(user_id)
    
    if not user or user['user_level'] < 10:
        return jsonify({'message': '无权限'}), 403
    
    result = UserModel.get_all(page=1, page_size=100)
    return jsonify(result)

@admin_bp.route('/users/<int:target_user_id>/status', methods=['PUT'])
@jwt_required()
def update_user_status(target_user_id):
    from flask import request
    user_id = get_jwt_identity()
    user = UserModel.find_by_id(user_id)
    
    if not user or user['user_level'] < 10:
        return jsonify({'message': '无权限'}), 403
    
    data = request.get_json()
    status = data.get('status')
    
    if status is None:
        return jsonify({'message': '状态不能为空'}), 400
    
    success = UserModel.update_status(target_user_id, status)
    if not success:
        return jsonify({'message': '更新失败'}), 400
    
    return jsonify({'message': '更新成功'})
