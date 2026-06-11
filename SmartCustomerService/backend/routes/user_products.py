from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.user_product import UserProductModel
from utils.serial_generator import validate_serial_number

user_products_bp = Blueprint('user_products', __name__)

@user_products_bp.route('/products', methods=['GET'])
@jwt_required()
def get_my_products():
    user_id = get_jwt_identity()
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 10, type=int)
    
    result = UserProductModel.get_by_user(user_id, page, page_size)
    return jsonify(result)

@user_products_bp.route('/products/bind', methods=['POST'])
@jwt_required()
def bind_product():
    user_id = get_jwt_identity()
    data = request.get_json()
    
    serial_number = data.get('serial_number')
    purchase_date = data.get('purchase_date')
    
    if not serial_number or not purchase_date:
        return jsonify({'message': '序列号和购买日期不能为空'}), 400
    
    # 处理前端传来的ISO时间戳，截取日期部分
    if isinstance(purchase_date, str) and 'T' in purchase_date:
        purchase_date = purchase_date.split('T')[0]
    
    # 验证序列号格式
    if not validate_serial_number(serial_number):
        return jsonify({
            'message': '序列号格式不正确',
            'format': 'SN-{4位型号}-{6位年月}{4位随机数}',
            'example': 'SN-DM14-2026051234'
        }), 400
    
    product_info = UserProductModel.get_product_info_by_serial(serial_number)
    if not product_info or not product_info.get('is_valid'):
        return jsonify({'message': '产品序列号无效，请检查序列号是否正确'}), 400
    
    binding_id = UserProductModel.bind_product(
        user_id=user_id,
        product_id=product_info['product_id'],
        serial_number=serial_number,
        purchase_date=purchase_date
    )
    
    return jsonify({'message': '绑定成功', 'binding_id': binding_id}), 201

@user_products_bp.route('/products/<int:binding_id>', methods=['DELETE'])
@jwt_required()
def unbind_product(binding_id):
    user_id = get_jwt_identity()
    
    success = UserProductModel.unbind(binding_id)
    if not success:
        return jsonify({'message': '解绑失败或产品状态不允许解绑'}), 400
    
    return jsonify({'message': '解绑成功'})

@user_products_bp.route('/products/serial/<serial_number>', methods=['GET'])
@jwt_required()
def get_product_by_serial(serial_number):
    # 验证序列号格式
    if not validate_serial_number(serial_number):
        return jsonify({
            'message': '序列号格式不正确',
            'format': 'SN-{4位型号}-{6位年月}{4位随机数}',
            'example': 'SN-DM14-2026051234'
        }), 400
    
    product_info = UserProductModel.get_product_info_by_serial(serial_number)
    if not product_info:
        return jsonify({'message': '产品不存在'}), 404
    
    return jsonify(product_info)
