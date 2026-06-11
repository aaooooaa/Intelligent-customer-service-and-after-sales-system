from .database import get_db_cursor
from datetime import datetime

class ChatSessionModel:
    @staticmethod
    def create(user_id):
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                '''INSERT INTO ChatSession (user_id, session_start) VALUES (%s, NOW())''',
                (user_id,)
            )
            return cursor.lastrowid
    
    @staticmethod
    def get_by_user(user_id):
        with get_db_cursor() as cursor:
            cursor.execute(
                '''SELECT * FROM ChatSession WHERE user_id = %s ORDER BY session_start DESC''',
                (user_id,)
            )
            return cursor.fetchall()
    
    @staticmethod
    def end_session(session_id):
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                'UPDATE ChatSession SET session_end = NOW() WHERE session_id = %s',
                (session_id,)
            )
            return cursor.rowcount > 0


class ChatMessageModel:
    @staticmethod
    def create(session_id, sender_type, message_content, skills_invoked=None, confidence=None):
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                '''INSERT INTO ChatMessage (session_id, sender_type, message_content, skills_invoked, confidence)
                   VALUES (%s, %s, %s, %s, %s)''',
                (session_id, sender_type, message_content, skills_invoked, confidence)
            )
            return cursor.lastrowid
    
    @staticmethod
    def get_by_session(session_id):
        with get_db_cursor() as cursor:
            cursor.execute(
                '''SELECT * FROM ChatMessage WHERE session_id = %s ORDER BY created_at''',
                (session_id,)
            )
            return cursor.fetchall()


class AISkillModel:
    @staticmethod
    def get_all_active():
        with get_db_cursor() as cursor:
            cursor.execute('SELECT * FROM AISkill WHERE is_active = 1')
            return cursor.fetchall()
    
    @staticmethod
    def log_operation(session_id, message_id, user_id, skill_name, operation_type, 
                      input_params=None, output_result=None, execution_time=0, status='success', error_message=None):
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                '''INSERT INTO AIOperationLog (session_id, message_id, user_id, skill_name, operation_type, input_params, output_result, execution_time, status, error_message)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)''',
                (session_id, message_id, user_id, skill_name, operation_type, input_params, output_result, execution_time, status, error_message)
            )
            return cursor.lastrowid
