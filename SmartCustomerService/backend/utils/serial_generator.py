import random
import string
from datetime import datetime

def generate_serial_number(product_model):
    """
    生成产品序列号
    格式: SN-{型号缩写}-{年份}{月份}{随机4位数字}
    示例: SN-DM14-2024051234
    """
    # 获取型号缩写（取前4个大写字母/数字）
    model_abbr = ''.join(c for c in product_model if c.isalnum())[:4].upper()
    
    # 获取当前年月
    date_str = datetime.now().strftime('%Y%m')
    
    # 生成4位随机数字
    random_digits = ''.join(random.choices(string.digits, k=4))
    
    serial = f"SN-{model_abbr}-{date_str}{random_digits}"
    return serial

def validate_serial_number(serial_number):
    """
    验证序列号格式（兼容两种格式）
    格式1: SN-{2-6位型号}-{8位日期}         (旧格式)
    格式2: SN-{2-6位型号}-{6位年月}{4位随机数}(新格式)
    """
    if not serial_number:
        return False
    
    parts = serial_number.split('-')
    if len(parts) != 3:
        return False
    
    if parts[0] != 'SN':
        return False
    
    if not (2 <= len(parts[1]) <= 6):
        return False
    
    if not (8 <= len(parts[2]) <= 10) or not parts[2].isdigit():
        return False
    
    return True
