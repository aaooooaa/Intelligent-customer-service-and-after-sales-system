import os
import sys
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import JWTManager, jwt_required, get_jwt_identity
from dotenv import load_dotenv

load_dotenv()

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 上传目录
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
os.makedirs(os.path.join(UPLOAD_FOLDER, 'products'), exist_ok=True)

# 前端静态文件目录（生产模式由 Flask 直接服务）
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'frontend_dist')
SERVE_FRONTEND = os.getenv('SERVE_FRONTEND', 'false').lower() == 'true'

def create_app():
    app = Flask(__name__)
    
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your-secret-key-change-in-production')
    app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'jwt-secret-key-change-in-production')
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = 86400
    app.config['JWT_TOKEN_LOCATION'] = ['headers']
    app.config['JWT_HEADER_NAME'] = 'Authorization'
    app.config['JWT_HEADER_TYPE'] = 'Bearer'
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 最大上传 16MB
    
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    jwt = JWTManager(app)
    
    @jwt.unauthorized_loader
    def unauthorized_callback(callback):
        return jsonify({'message': '缺少认证令牌', 'error': 'Unauthorized'}), 401
    
    @jwt.invalid_token_loader
    def invalid_token_callback(callback):
        print(f"Invalid token: {callback}")
        return jsonify({'message': '无效的令牌', 'error': str(callback)}), 422
    
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({'message': '令牌已过期', 'error': 'Token expired'}), 401
    
    from routes.auth import auth_bp
    from routes.products import products_bp
    from routes.user_products import user_products_bp
    from routes.repair_orders import repair_orders_bp
    from routes.chat import chat_bp
    from routes.admin import admin_bp
    
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(products_bp, url_prefix='/api/products')
    app.register_blueprint(user_products_bp, url_prefix='/api/user')
    app.register_blueprint(repair_orders_bp, url_prefix='/api')
    app.register_blueprint(chat_bp, url_prefix='/api/chat')
    app.register_blueprint(admin_bp, url_prefix='/api/admin')
    
    # 静态文件服务：上传的图片
    @app.route('/uploads/<path:filename>')
    def uploaded_file(filename):
        return send_from_directory(UPLOAD_FOLDER, filename)
    
    @app.route('/api/health')
    def health():
        return {'status': 'ok'}
    
    # ========== 生产模式：Flask 直接服务前端静态文件 ==========
    if SERVE_FRONTEND and os.path.exists(FRONTEND_DIR):
        @app.route('/')
        def serve_index():
            return send_from_directory(FRONTEND_DIR, 'index.html')
        
        @app.route('/assets/<path:filename>')
        def serve_assets(filename):
            return send_from_directory(os.path.join(FRONTEND_DIR, 'assets'), filename)
        
        @app.route('/favicon.ico')
        def serve_favicon():
            favicon_path = os.path.join(FRONTEND_DIR, 'favicon.ico')
            if os.path.exists(favicon_path):
                return send_from_directory(FRONTEND_DIR, 'favicon.ico')
            return '', 204
        
        # SPA fallback：非 API/非静态资源的请求返回 index.html
        @app.route('/<path:path>')
        def serve_frontend_spa(path):
            file_path = os.path.join(FRONTEND_DIR, path)
            if os.path.isfile(file_path):
                return send_from_directory(FRONTEND_DIR, path)
            return send_from_directory(FRONTEND_DIR, 'index.html')
    
    # ========== 用户统计 ==========
    
    @app.route('/api/user/statistics', methods=['GET'])
    @jwt_required()
    def get_user_statistics():
        from models.user_product import UserProductModel
        user_id = get_jwt_identity()
        stats = UserProductModel.get_user_statistics(user_id)
        return jsonify(stats)
    
    @app.before_request
    def log_request():
        if request.path.startswith('/api/'):
            print(f"[{request.method}] {request.path}")
            auth_header = request.headers.get('Authorization')
            if auth_header:
                print(f"  Auth: {auth_header[:50]}...")
            else:
                print(f"  Auth: None")
    
    @app.errorhandler(422)
    def handle_422(error):
        return jsonify({'message': '参数验证失败', 'error': str(error)}), 422
    
    @app.errorhandler(500)
    def internal_error(error):
        import traceback
        traceback.print_exc()
        return {'message': str(error), 'error': 'Internal Server Error'}, 500
    
    return app

if __name__ == '__main__':
    app = create_app()
    print("Server starting on http://localhost:5000")
    app.run(host='0.0.0.0', port=5000, debug=True)
