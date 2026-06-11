from .database import get_db_cursor
from datetime import datetime

class RepairOrderModel:
    @staticmethod
    def get_by_user(user_id, page=1, page_size=10):
        offset = (page - 1) * page_size
        with get_db_cursor() as cursor:
            cursor.execute(
                '''SELECT r.*, p.product_name, p.model_number, up.serial_number,
                          rs.status_name
                   FROM RepairOrder r
                   INNER JOIN Product p ON r.product_id = p.product_id
                   INNER JOIN UserProduct up ON r.binding_id = up.binding_id
                   INNER JOIN RepairOrderStatus rs ON r.status_id = rs.status_id
                   WHERE r.user_id = %s
                   ORDER BY r.created_at DESC
                   LIMIT %s OFFSET %s''',
                (user_id, page_size, offset)
            )
            items = cursor.fetchall()
            
            cursor.execute('SELECT COUNT(*) as total FROM RepairOrder WHERE user_id = %s', (user_id,))
            total = cursor.fetchone()['total']
            
            return {'items': items, 'total': total}
    
    @staticmethod
    def get_all(page=1, page_size=10, status_id=None, keyword=None):
        offset = (page - 1) * page_size
        with get_db_cursor() as cursor:
            sql = '''SELECT r.*, u.username, u.real_name, u.phone,
                            p.product_name, p.model_number, up.serial_number,
                            rs.status_name
                     FROM RepairOrder r
                     INNER JOIN User u ON r.user_id = u.user_id
                     INNER JOIN Product p ON r.product_id = p.product_id
                     INNER JOIN UserProduct up ON r.binding_id = up.binding_id
                     INNER JOIN RepairOrderStatus rs ON r.status_id = rs.status_id
                     WHERE 1=1'''
            params = []
            
            if status_id:
                sql += ' AND r.status_id = %s'
                params.append(status_id)
            
            if keyword:
                sql += ' AND (r.order_number LIKE %s OR u.username LIKE %s OR u.real_name LIKE %s)'
                like_keyword = f'%{keyword}%'
                params.extend([like_keyword, like_keyword, like_keyword])
            
            sql += ' ORDER BY r.created_at DESC LIMIT %s OFFSET %s'
            params.extend([page_size, offset])
            
            cursor.execute(sql, params)
            items = cursor.fetchall()
            
            count_sql = 'SELECT COUNT(*) as total FROM RepairOrder r INNER JOIN User u ON r.user_id = u.user_id WHERE 1=1'
            count_params = []
            if status_id:
                count_sql += ' AND r.status_id = %s'
                count_params.append(status_id)
            if keyword:
                count_sql += ' AND (r.order_number LIKE %s OR u.username LIKE %s)'
                like_kw = f'%{keyword}%'
                count_params.extend([like_kw, like_kw])
            
            cursor.execute(count_sql, count_params)
            total = cursor.fetchone()['total']
            
            return {'items': items, 'total': total}
    
    @staticmethod
    def find_by_id(repair_id):
        with get_db_cursor() as cursor:
            cursor.execute(
                '''SELECT r.*, p.product_name, p.model_number, up.serial_number,
                          u.username, u.real_name, u.phone, rs.status_name
                   FROM RepairOrder r
                   INNER JOIN Product p ON r.product_id = p.product_id
                   INNER JOIN UserProduct up ON r.binding_id = up.binding_id
                   INNER JOIN User u ON r.user_id = u.user_id
                   INNER JOIN RepairOrderStatus rs ON r.status_id = rs.status_id
                   WHERE r.repair_id = %s''',
                (repair_id,)
            )
            return cursor.fetchone()
    
    @staticmethod
    def create(user_id, product_id, binding_id, fault_type, fault_description, fault_images=None):
        order_number = f'RP{datetime.now().strftime("%Y%m%d%H%M%S")}'
        
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                '''INSERT INTO RepairOrder (order_number, user_id, product_id, binding_id, fault_type, fault_description, fault_images, status_id)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, 1)''',
                (order_number, user_id, product_id, binding_id, fault_type, fault_description, fault_images)
            )
            return {'order_number': order_number, 'repair_id': cursor.lastrowid}
    
    @staticmethod
    def update_status(repair_id, status_id, repair_result=None, repair_cost=None, remark=None):
        with get_db_cursor(commit=True) as cursor:
            if repair_result is not None or repair_cost is not None:
                sql = 'UPDATE RepairOrder SET status_id = %s'
                params = [status_id]
                
                if repair_result is not None:
                    sql += ', repair_result = %s'
                    params.append(repair_result)
                if repair_cost is not None:
                    sql += ', repair_cost = %s'
                    params.append(repair_cost)
                if status_id == 5:
                    sql += ', actual_repair_date = NOW()'
                
                sql += ' WHERE repair_id = %s'
                params.append(repair_id)
                
                cursor.execute(sql, params)
            else:
                cursor.execute('UPDATE RepairOrder SET status_id = %s WHERE repair_id = %s', (status_id, repair_id))
            
            return cursor.rowcount > 0
    
    @staticmethod
    def get_statistics():
        with get_db_cursor() as cursor:
            cursor.execute('SELECT COUNT(*) as total FROM User')
            user_count = cursor.fetchone()['total']
            
            cursor.execute('SELECT COUNT(*) as total FROM Product')
            product_count = cursor.fetchone()['total']
            
            cursor.execute('SELECT COUNT(*) as total FROM RepairOrder')
            order_count = cursor.fetchone()['total']
            
            cursor.execute('SELECT COUNT(*) as total FROM RepairOrder WHERE status_id IN (1,2,3,4)')
            pending_count = cursor.fetchone()['total']
            
            cursor.execute(
                '''SELECT r.*, u.username, p.product_name, rs.status_name
                   FROM RepairOrder r
                   INNER JOIN User u ON r.user_id = u.user_id
                   INNER JOIN Product p ON r.product_id = p.product_id
                   INNER JOIN RepairOrderStatus rs ON r.status_id = rs.status_id
                   ORDER BY r.created_at DESC LIMIT 10'''
            )
            recent_orders = cursor.fetchall()

            # 工单状态分布
            cursor.execute(
                '''SELECT rs.status_id, rs.status_name, COUNT(r.repair_id) as count
                   FROM RepairOrderStatus rs
                   LEFT JOIN RepairOrder r ON rs.status_id = r.status_id
                   GROUP BY rs.status_id, rs.status_name
                   ORDER BY rs.status_order'''
            )
            status_distribution = cursor.fetchall()

            return {
                'userCount': user_count,
                'productCount': product_count,
                'orderCount': order_count,
                'pendingOrderCount': pending_count,
                'recent_orders': recent_orders,
                'statusDistribution': status_distribution
            }
