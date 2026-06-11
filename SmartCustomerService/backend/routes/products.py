from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.product import ProductModel
from models.user import UserModel
from utils.serial_generator import generate_serial_number, validate_serial_number
import os, uuid

products_bp = Blueprint('products', __name__)

# 上传目录
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'uploads', 'products')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@products_bp.route('', methods=['GET'])
@jwt_required()
def get_products():
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 10, type=int)
    category_id = request.args.get('category_id', type=int)
    
    result = ProductModel.get_all(page, page_size, category_id)
    return jsonify(result)

@products_bp.route('/<int:product_id>', methods=['GET'])
@jwt_required()
def get_product(product_id):
    product = ProductModel.find_by_id(product_id)
    if not product:
        return jsonify({'message': '产品不存在'}), 404
    return jsonify(product)

@products_bp.route('', methods=['POST'])
@jwt_required()
def create_product():
    from flask import request
    data = request.get_json()
    
    required_fields = ['product_name', 'model_number', 'category_id', 'price']
    for field in required_fields:
        if field not in data:
            return jsonify({'message': f'缺少必要字段: {field}'}), 400
    
    product_id = ProductModel.create(
        product_name=data['product_name'],
        model_number=data['model_number'],
        category_id=data['category_id'],
        price=data['price'],
        cost=data.get('cost', 0),
        specs=data.get('specs', ''),
        warranty_period=data.get('warranty_period', 12),
        stock_quantity=data.get('stock_quantity', 0),
        image_url=data.get('image_url')
    )
    
    # 生成示例序列号
    sample_serial = generate_serial_number(data['model_number'])
    
    return jsonify({
        'message': '创建成功',
        'product_id': product_id,
        'sample_serial': sample_serial,
        'note': '产品已创建，用户可以使用类似格式的序列号进行绑定'
    }), 201

@products_bp.route('/<int:product_id>', methods=['PUT'])
@jwt_required()
def update_product(product_id):
    from flask import request
    data = request.get_json()
    
    success = ProductModel.update(product_id, data)
    if not success:
        return jsonify({'message': '更新失败'}), 400
    
    return jsonify({'message': '更新成功'})

@products_bp.route('/<int:product_id>', methods=['DELETE'])
@jwt_required()
def delete_product(product_id):
    success = ProductModel.delete(product_id)
    if not success:
        return jsonify({'message': '删除失败'}), 400
    
    return jsonify({'message': '删除成功'})

@products_bp.route('/categories', methods=['GET'])
@jwt_required()
def get_categories():
    categories = ProductModel.get_categories()
    return jsonify(categories)

@products_bp.route('/generate-serial', methods=['POST'])
@jwt_required()
def generate_serial():
    """生成产品序列号"""
    data = request.get_json()
    model_number = data.get('model_number')
    
    if not model_number:
        return jsonify({'message': '请提供产品型号'}), 400
    
    serial = generate_serial_number(model_number)
    
    return jsonify({
        'serial_number': serial,
        'format': 'SN-{型号缩写}-{年月}{4位随机数}',
        'example': 'SN-DM14-2024051234'
    })

@products_bp.route('/validate-serial', methods=['POST'])
@jwt_required()
def validate_serial():
    """验证序列号格式"""
    data = request.get_json()
    serial_number = data.get('serial_number')
    
    is_valid = validate_serial_number(serial_number)
    
    return jsonify({
        'serial_number': serial_number,
        'is_valid': is_valid,
        'format': 'SN-{4位型号}-{6位年月}{4位随机数}'
    })

# ── 序列号批量管理 ──

@products_bp.route('/<int:product_id>/serials/generate', methods=['POST'])
@jwt_required()
def batch_generate_serials(product_id):
    """为产品批量生成序列号（管理员）"""
    user = UserModel.find_by_id(get_jwt_identity())
    if not user or user['user_level'] < 10:
        return jsonify({'message': '无权限'}), 403
    
    data = request.get_json() or {}
    count = data.get('count', 50)
    
    if count < 1 or count > 500:
        return jsonify({'message': '数量范围：1-500'}), 400
    
    generated = ProductModel.generate_serials(product_id, count)
    if generated is None:
        return jsonify({'message': '产品不存在'}), 404
    
    return jsonify({
        'message': f'成功生成 {len(generated)} 个序列号',
        'count': len(generated),
        'serials': generated[:20]
    })

@products_bp.route('/<int:product_id>/serials', methods=['GET'])
@jwt_required()
def get_product_serials(product_id):
    """查询产品的序列号列表"""
    status = request.args.get('status', 'all')
    
    stats = ProductModel.get_serial_stats(product_id)
    serials = ProductModel.get_product_serials(product_id, status)
    
    return jsonify({
        'stats': stats,
        'serials': serials
    })

# ── 图片上传 ──

@products_bp.route('/upload', methods=['POST'])
@jwt_required()
def upload_image():
    """上传产品图片（管理员）"""
    user = UserModel.find_by_id(get_jwt_identity())
    if not user or user['user_level'] < 10:
        return jsonify({'message': '无权限'}), 403
    
    if 'file' not in request.files:
        return jsonify({'message': '请选择文件'}), 400
    
    file = request.files['file']
    if file.filename == '' or not allowed_file(file.filename):
        return jsonify({'message': '仅支持 jpg/png/gif/webp 格式'}), 400
    
    ext = file.filename.rsplit('.', 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    file.save(filepath)
    
    url = f"/uploads/products/{filename}"
    return jsonify({'url': url, 'message': '上传成功'})
