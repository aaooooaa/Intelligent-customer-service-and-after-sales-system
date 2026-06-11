from .database import get_db_cursor

class ProductModel:
    @staticmethod
    def get_all(page=1, page_size=10, category_id=None):
        offset = (page - 1) * page_size
        with get_db_cursor() as cursor:
            sql = '''SELECT p.*, pc.category_name 
                     FROM Product p 
                     LEFT JOIN ProductCategory pc ON p.category_id = pc.category_id
                     WHERE 1=1'''
            params = []
            
            if category_id:
                sql += ' AND p.category_id = %s'
                params.append(category_id)
            
            sql += ' ORDER BY p.created_at DESC LIMIT %s OFFSET %s'
            params.extend([page_size, offset])
            
            cursor.execute(sql, params)
            items = cursor.fetchall()
            
            count_sql = 'SELECT COUNT(*) as total FROM Product WHERE 1=1'
            if category_id:
                count_sql += ' AND category_id = %s'
                cursor.execute(count_sql, [category_id] if category_id else [])
            else:
                cursor.execute(count_sql)
            total = cursor.fetchone()['total']
            
            return {'items': items, 'total': total}
    
    @staticmethod
    def find_by_id(product_id):
        with get_db_cursor() as cursor:
            cursor.execute(
                '''SELECT p.*, pc.category_name 
                   FROM Product p 
                   LEFT JOIN ProductCategory pc ON p.category_id = pc.category_id
                   WHERE p.product_id = %s''',
                (product_id,)
            )
            return cursor.fetchone()
    
    @staticmethod
    def find_by_serial_number(serial_number):
        with get_db_cursor() as cursor:
            cursor.execute(
                '''SELECT p.*, pc.category_name 
                   FROM Product p 
                   LEFT JOIN ProductCategory pc ON p.category_id = pc.category_id
                   WHERE p.model_number = %s OR p.product_id IN (
                       SELECT product_id FROM UserProduct WHERE serial_number = %s
                   )''',
                (serial_number, serial_number)
            )
            return cursor.fetchone()
    
    @staticmethod
    def create(product_name, model_number, category_id, price, cost, specs, warranty_period, stock_quantity=0, image_url=None):
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                '''INSERT INTO Product (product_name, model_number, category_id, price, cost, specs, warranty_period, stock_quantity, image_url)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)''',
                (product_name, model_number, category_id, price, cost, specs, warranty_period, stock_quantity, image_url)
            )
            return cursor.lastrowid
    
    @staticmethod
    def update(product_id, data):
        fields = []
        params = []
        for key in ['product_name', 'model_number', 'category_id', 'price', 'cost', 'specs', 'warranty_period', 'stock_quantity', 'is_active', 'image_url']:
            if key in data:
                fields.append(f'{key} = %s')
                params.append(data[key])
        params.append(product_id)
        
        with get_db_cursor(commit=True) as cursor:
            sql = f'UPDATE Product SET {", ".join(fields)} WHERE product_id = %s'
            cursor.execute(sql, params)
            return cursor.rowcount > 0
    
    @staticmethod
    def delete(product_id):
        with get_db_cursor(commit=True) as cursor:
            cursor.execute('DELETE FROM Product WHERE product_id = %s', (product_id,))
            return cursor.rowcount > 0
    
    @staticmethod
    def get_categories():
        with get_db_cursor() as cursor:
            cursor.execute('SELECT * FROM ProductCategory ORDER BY sort_order, category_id')
            return cursor.fetchall()

    # ── 序列号管理 ──

    @staticmethod
    def generate_serials(product_id, count=50):
        """为产品批量生成序列号"""
        import random
        from datetime import datetime

        product = ProductModel.find_by_id(product_id)
        if not product:
            return None

        model = product['model_number']
        model_abbr = ''.join(c for c in model if c.isalnum())[:4].upper()
        date_str = datetime.now().strftime('%Y%m')

        generated = []
        with get_db_cursor(commit=True) as cursor:
            for _ in range(count):
                random_digits = ''.join(random.choices('0123456789', k=4))
                serial = f"SN-{model_abbr}-{date_str}{random_digits}"
                try:
                    cursor.execute(
                        'INSERT INTO ProductSerialNumber (product_id, serial_number) VALUES (%s, %s)',
                        (product_id, serial)
                    )
                    generated.append(serial)
                except:
                    # 重复的跳过
                    continue
        return generated

    @staticmethod
    def get_product_serials(product_id, status=None):
        """查询产品的序列号列表，status: all/used/unused"""
        with get_db_cursor() as cursor:
            sql = '''SELECT ps.*, u.username, u.real_name
                     FROM ProductSerialNumber ps
                     LEFT JOIN UserProduct up ON ps.serial_number = up.serial_number
                     LEFT JOIN User u ON up.user_id = u.user_id
                     WHERE ps.product_id = %s'''
            params = [product_id]

            if status == 'used':
                sql += ' AND ps.is_used = 1'
            elif status == 'unused':
                sql += ' AND ps.is_used = 0'

            sql += ' ORDER BY ps.created_at DESC LIMIT 200'
            cursor.execute(sql, params)
            return cursor.fetchall()

    @staticmethod
    def get_serial_stats(product_id):
        """获取产品序列号统计"""
        with get_db_cursor() as cursor:
            cursor.execute(
                '''SELECT 
                       COUNT(*) as total,
                       SUM(CASE WHEN is_used = 1 THEN 1 ELSE 0 END) as used_count,
                       SUM(CASE WHEN is_used = 0 THEN 1 ELSE 0 END) as unused_count
                   FROM ProductSerialNumber WHERE product_id = %s''',
                (product_id,)
            )
            return cursor.fetchone()
