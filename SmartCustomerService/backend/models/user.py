from .database import get_db_cursor

class UserModel:
    @staticmethod
    def find_by_username(username):
        with get_db_cursor() as cursor:
            cursor.execute('SELECT * FROM User WHERE username = %s', (username,))
            return cursor.fetchone()
    
    @staticmethod
    def find_by_id(user_id):
        with get_db_cursor() as cursor:
            cursor.execute('SELECT * FROM User WHERE user_id = %s', (user_id,))
            return cursor.fetchone()
    
    @staticmethod
    def create(username, password_hash, email=None, phone=None, real_name=None):
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                '''INSERT INTO User (username, password_hash, email, phone, real_name) 
                   VALUES (%s, %s, %s, %s, %s)''',
                (username, password_hash, email, phone, real_name)
            )
            return cursor.lastrowid
    
    @staticmethod
    def get_all(page=1, page_size=10):
        offset = (page - 1) * page_size
        with get_db_cursor() as cursor:
            cursor.execute('SELECT * FROM User ORDER BY created_at DESC LIMIT %s OFFSET %s', (page_size, offset))
            items = cursor.fetchall()
            cursor.execute('SELECT COUNT(*) as total FROM User')
            total = cursor.fetchone()['total']
            return {'items': items, 'total': total}
    
    @staticmethod
    def update_status(user_id, status):
        with get_db_cursor(commit=True) as cursor:
            cursor.execute('UPDATE User SET status = %s WHERE user_id = %s', (status, user_id))
            return cursor.rowcount > 0
