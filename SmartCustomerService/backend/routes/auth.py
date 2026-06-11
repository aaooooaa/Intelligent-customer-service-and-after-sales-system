from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token
from werkzeug.security import generate_password_hash, check_password_hash
from models.user import UserModel

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'message': '用户名和密码不能为空'}), 400
    
    user = UserModel.find_by_username(username)
    if not user or not check_password_hash(user['password_hash'], password):
        return jsonify({'message': '用户名或密码错误'}), 401
    
    if user['status'] != 1:
        return jsonify({'message': '账户已被禁用'}), 403
    
    access_token = create_access_token(identity=str(user['user_id']))
    
    return jsonify({
        'token': access_token,
        'userInfo': {
            'user_id': user['user_id'],
            'username': user['username'],
            'real_name': user['real_name'],
            'email': user['email'],
            'phone': user['phone'],
            'role': 'admin' if user['user_level'] >= 10 else 'user'
        }
    })

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    email = data.get('email')
    phone = data.get('phone')
    real_name = data.get('real_name')
    
    if not username or not password:
        return jsonify({'message': '用户名和密码不能为空'}), 400
    
    if UserModel.find_by_username(username):
        return jsonify({'message': '用户名已存在'}), 409
    
    password_hash = generate_password_hash(password)
    user_id = UserModel.create(username, password_hash, email, phone, real_name)
    
    return jsonify({'message': '注册成功', 'user_id': user_id}), 201

@auth_bp.route('/userinfo', methods=['GET'])
def get_userinfo():
    from flask_jwt_extended import jwt_required, get_jwt_identity
    @jwt_required()
    def _get_userinfo():
        user_id = get_jwt_identity()
        user = UserModel.find_by_id(user_id)
        if not user:
            return jsonify({'message': '用户不存在'}), 404
        
        return jsonify({
            'user_id': user['user_id'],
            'username': user['username'],
            'real_name': user['real_name'],
            'email': user['email'],
            'phone': user['phone'],
            'role': 'admin' if user['user_level'] >= 10 else 'user'
        })
    return _get_userinfo()

@auth_bp.route('/logout', methods=['POST'])
def logout():
    return jsonify({'message': '登出成功'})

@auth_bp.route('/test-data', methods=['GET'])
def create_test_data():
    from werkzeug.security import generate_password_hash
    try:
        password_hash = generate_password_hash('123456')
        UserModel.create('user', password_hash, 'user@example.com', '13800138000', '测试用户')
        UserModel.create('admin', generate_password_hash('admin'), 'admin@example.com', '13800138001', '管理员', )
        
        with get_db_cursor(commit=True) as cursor:
            cursor.execute("UPDATE User SET user_level = 10 WHERE username = 'admin'")
        
        return jsonify({'message': '测试数据创建成功'})
    except Exception as e:
        return jsonify({'message': f'创建失败: {str(e)}'}), 500

def get_db_cursor():
    from models.database import get_db_cursor as _get_db_cursor
    return _get_db_cursor()
