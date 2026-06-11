from .database import get_db_cursor
from datetime import date, timedelta

class UserProductModel:
    @staticmethod
    def get_by_user(user_id, page=1, page_size=10):
        offset = (page - 1) * page_size
        with get_db_cursor() as cursor:
            cursor.execute(
                '''SELECT up.*, p.product_name, p.model_number, p.price, p.image_url,
                          CASE WHEN up.warranty_expire >= CURDATE() THEN '在保' ELSE '已过保' END AS warranty_status,
                          CASE up.binding_status
                              WHEN 1 THEN '正常'
                              WHEN 2 THEN '维修中'
                              WHEN 3 THEN '已完成'
                              WHEN 4 THEN '已退换'
                          END AS status_name
                   FROM UserProduct up
                   INNER JOIN Product p ON up.product_id = p.product_id
                   WHERE up.user_id = %s
                   ORDER BY up.created_at DESC
                   LIMIT %s OFFSET %s''',
                (user_id, page_size, offset)
            )
            items = cursor.fetchall()
            
            cursor.execute('SELECT COUNT(*) as total FROM UserProduct WHERE user_id = %s', (user_id,))
            total = cursor.fetchone()['total']
            
            return {'items': items, 'total': total}
    
    @staticmethod
    def find_by_serial(serial_number):
        with get_db_cursor() as cursor:
            cursor.execute(
                '''SELECT up.*, p.product_name, p.model_number, p.price, p.image_url, p.warranty_period
                   FROM UserProduct up
                   INNER JOIN Product p ON up.product_id = p.product_id
                   WHERE up.serial_number = %s''',
                (serial_number,)
            )
            return cursor.fetchone()
    
    @staticmethod
    def bind_product(user_id, product_id, serial_number, purchase_date):
        warranty_start = purchase_date
        warranty_expire = None
        if warranty_start:
            warranty_expire = (purchase_date + timedelta(days=365)).isoformat() if isinstance(purchase_date, date) else None
        
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                '''INSERT INTO UserProduct (user_id, product_id, serial_number, purchase_date, warranty_start, warranty_expire, binding_status)
                   VALUES (%s, %s, %s, %s, %s, %s, 1)''',
                (user_id, product_id, serial_number, purchase_date, warranty_start, warranty_expire)
            )
            binding_id = cursor.lastrowid
            
            # 标记预生成序列号为已使用
            cursor.execute(
                'UPDATE ProductSerialNumber SET is_used = 1, binding_id = %s WHERE serial_number = %s',
                (binding_id, serial_number)
            )
            
            return binding_id
    
    @staticmethod
    def unbind(binding_id):
        with get_db_cursor(commit=True) as cursor:
            cursor.execute('DELETE FROM UserProduct WHERE binding_id = %s AND binding_status = 1', (binding_id,))
            return cursor.rowcount > 0
    
    @staticmethod
    def get_product_info_by_serial(serial_number):
        with get_db_cursor() as cursor:
            # 1. 先在预生成序列号表中查找
            cursor.execute(
                '''SELECT p.product_id, p.product_name, p.model_number, p.price, p.warranty_period,
                          1 as is_valid
                   FROM ProductSerialNumber ps
                   INNER JOIN Product p ON ps.product_id = p.product_id
                   WHERE ps.serial_number = %s AND ps.is_used = 0''',
                (serial_number,)
            )
            result = cursor.fetchone()
            if result:
                return result

            # 2. 尝试从序列号中提取型号前缀匹配（兼容旧数据）
            parts = serial_number.split('-')
            if len(parts) >= 2:
                model_prefix = parts[1]
                cursor.execute(
                    '''SELECT p.product_id, p.product_name, p.model_number, p.price, p.warranty_period,
                              1 as is_valid
                       FROM Product p
                       WHERE p.model_number LIKE %s''',
                    (f'{model_prefix}%',)
                )
                result = cursor.fetchone()
                if result:
                    return result

            return None
    
    @staticmethod
    def get_user_statistics(user_id):
        with get_db_cursor() as cursor:
            cursor.execute(
                '''SELECT 
                       COUNT(*) as product_count,
                       SUM(CASE WHEN warranty_expire >= CURDATE() THEN 1 ELSE 0 END) as in_warranty_count
                   FROM UserProduct WHERE user_id = %s''',
                (user_id,)
            )
            product_stats = cursor.fetchone()
            
            cursor.execute(
                '''SELECT COUNT(*) as repair_order_count,
                          SUM(CASE WHEN status_id IN (1,2,3,4) THEN 1 ELSE 0 END) as pending_repair_count
                   FROM RepairOrder WHERE user_id = %s''',
                (user_id,)
            )
            repair_stats = cursor.fetchone()
            
            return {
                'productCount': product_stats['product_count'] or 0,
                'inWarrantyCount': product_stats['in_warranty_count'] or 0,
                'repairOrderCount': repair_stats['repair_order_count'] or 0,
                'pendingRepairCount': repair_stats['pending_repair_count'] or 0
            }
