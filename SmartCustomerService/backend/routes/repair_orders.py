from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.repair_order import RepairOrderModel

repair_orders_bp = Blueprint('repair_orders', __name__)

@repair_orders_bp.route('/user/repair-orders', methods=['GET'])
@jwt_required()
def get_my_repair_orders():
    user_id = get_jwt_identity()
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 10, type=int)
    
    result = RepairOrderModel.get_by_user(user_id, page, page_size)
    return jsonify(result)

@repair_orders_bp.route('/user/repair-orders', methods=['POST'])
@jwt_required()
def create_repair_order():
    user_id = get_jwt_identity()
    data = request.get_json()
    
    product_id = data.get('product_id')
    binding_id = data.get('binding_id')
    fault_type = data.get('fault_type')
    fault_description = data.get('fault_description')
    fault_images = data.get('fault_images')
    
    if not all([product_id, binding_id, fault_type, fault_description]):
        return jsonify({'message': '缺少必要参数'}), 400
    
    result = RepairOrderModel.create(
        user_id=user_id,
        product_id=product_id,
        binding_id=binding_id,
        fault_type=fault_type,
        fault_description=fault_description,
        fault_images=fault_images
    )
    
    return jsonify({'message': '创建成功', 'order_number': result['order_number']}), 201

@repair_orders_bp.route('/user/repair-orders/<int:repair_id>', methods=['GET'])
@jwt_required()
def get_my_repair_order(repair_id):
    user_id = get_jwt_identity()
    order = RepairOrderModel.find_by_id(repair_id)
    
    if not order:
        return jsonify({'message': '工单不存在'}), 404
    
    if order['user_id'] != user_id:
        return jsonify({'message': '无权访问'}), 403
    
    return jsonify(order)

@repair_orders_bp.route('/admin/repair-orders', methods=['GET'])
@jwt_required()
def get_all_repair_orders():
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 10, type=int)
    status_id = request.args.get('status_id', type=int)
    keyword = request.args.get('keyword')
    
    result = RepairOrderModel.get_all(page, page_size, status_id, keyword)
    return jsonify(result)

@repair_orders_bp.route('/admin/repair-orders/<int:repair_id>/status', methods=['PUT'])
@jwt_required()
def update_repair_order_status(repair_id):
    data = request.get_json()
    
    status_id = data.get('status_id')
    repair_result = data.get('repair_result')
    repair_cost = data.get('repair_cost')
    
    if status_id is None:
        return jsonify({'message': '状态不能为空'}), 400
    
    success = RepairOrderModel.update_status(repair_id, status_id, repair_result, repair_cost)
    if not success:
        return jsonify({'message': '更新失败'}), 400
    
    return jsonify({'message': '更新成功'})
