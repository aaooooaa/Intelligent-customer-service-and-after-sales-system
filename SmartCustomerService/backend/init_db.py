import os
import sys
from werkzeug.security import generate_password_hash

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models.database import get_db_cursor
from models.user import UserModel

def init_test_data():
    print("正在初始化测试数据...")
    
    # 创建序列号表（如不存在）
    with get_db_cursor(commit=True) as cursor:
        cursor.execute('''CREATE TABLE IF NOT EXISTS ProductSerialNumber (
            serial_id INT PRIMARY KEY AUTO_INCREMENT,
            product_id INT NOT NULL,
            serial_number VARCHAR(100) NOT NULL UNIQUE,
            is_used TINYINT DEFAULT 0,
            binding_id INT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES Product(product_id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4''')
        print("ProductSerialNumber table ensured")
    
    # 检查是否已有测试用户
    existing_user = UserModel.find_by_username('user')
    if existing_user:
        print("测试用户已存在，跳过创建")
        return
    
    # 创建测试用户
    password_hash = generate_password_hash('123456')
    UserModel.create('user', password_hash, 'user@example.com', '13800138000', '测试用户')
    
    password_hash_admin = generate_password_hash('admin')
    UserModel.create('admin', password_hash_admin, 'admin@example.com', '13800138009', '管理员')
    
    # 设置admin为管理员
    with get_db_cursor(commit=True) as cursor:
        cursor.execute("UPDATE User SET user_level = 10 WHERE username = 'admin'")
    
    print("测试数据创建成功！")
    print("用户名: user, 密码: 123456")
    print("用户名: admin, 密码: admin")

if __name__ == '__main__':
    init_test_data()
