from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.chat import ChatSessionModel, ChatMessageModel
from services.ai_service import chat_with_deepseek
from models.user_product import UserProductModel
from models.repair_order import RepairOrderModel

chat_bp = Blueprint('chat', __name__)


@chat_bp.route('/message', methods=['POST'])
@jwt_required()
def send_message():
    """发送消息给 AI 客服"""
    user_id = get_jwt_identity()
    data = request.get_json()

    session_id = data.get('session_id')
    message_content = data.get('message_content')

    if not message_content:
        return jsonify({'message': '消息内容不能为空'}), 400

    # 创建或复用会话
    if not session_id:
        session_id = ChatSessionModel.create(user_id)

    # 保存用户消息
    ChatMessageModel.create(session_id, 'user', message_content)

    # 获取历史消息（构造 history 给 AI）
    history_messages = ChatMessageModel.get_by_session(session_id)
    history = []
    for msg in history_messages:
        if msg['sender_type'] == 'user':
            history.append({"role": "user", "content": msg['message_content']})
        elif msg['sender_type'] == 'ai':
            history.append({"role": "assistant", "content": msg['message_content']})

    # 调用 DeepSeek AI 服务
    result = chat_with_deepseek(user_id, message_content, history)

    reply = result.get('reply', '抱歉，我暂时无法回复。')
    skills_invoked_list = result.get('skills_invoked', [])
    skills_invoked = ','.join(skills_invoked_list) if skills_invoked_list else None
    extra_data = result.get('extra_data')

    # 如果 AI 没有调用工具但用户意图明显，补做数据查询
    if not extra_data and not skills_invoked_list:
        extra_data = _try_fallback_context(user_id, message_content)

    # 追加查询到的数据到回复中（作为结构化信息展示）
    if extra_data:
        if extra_data.get('type') == 'products':
            product_list = '\n'.join([
                f"- {p['product_name']}（{p.get('model_number', '')}）| 序列号: {p.get('serial_number', '')} | 保修: {p.get('warranty_status', '未知')}"
                for p in extra_data.get('items', [])
            ])
            reply += f"\n\n📱 您已绑定的产品：\n{product_list}"

        elif extra_data.get('type') == 'repair_orders':
            items = extra_data.get('items', [])
            if items:
                order_list = '\n'.join([
                    f"- {o['order_number']} | {o.get('product_name', '')} | {o.get('status', '')} | {o.get('fault_type', '')}"
                    for o in items[:5]
                ])
                reply += f"\n\n📋 您的维修单：\n{order_list}"
            else:
                reply += "\n\n📋 您目前没有维修工单。"

        elif extra_data.get('type') == 'repair_created':
            reply += f"\n\n✅ 工单号：{extra_data.get('order_number')}"

    # 保存 AI 回复
    ChatMessageModel.create(session_id, 'ai', reply, skills_invoked)

    response_data = {
        'reply': reply,
        'skills_invoked': skills_invoked,
        'session_id': session_id
    }

    # 如果 AI 返回了可创建维修单的产品列表，传给前端弹窗
    if extra_data and extra_data.get('type') == 'repair_hint':
        response_data['products'] = extra_data.get('products', [])

    return jsonify(response_data)


@chat_bp.route('/sessions', methods=['POST'])
@jwt_required()
def create_session():
    """创建新的聊天会话"""
    user_id = get_jwt_identity()
    session_id = ChatSessionModel.create(user_id)
    return jsonify({'session_id': session_id})


@chat_bp.route('/sessions', methods=['GET'])
@jwt_required()
def get_sessions():
    """获取用户的聊天会话列表"""
    user_id = get_jwt_identity()
    sessions = ChatSessionModel.get_by_user(user_id)
    return jsonify(sessions)


@chat_bp.route('/history/<int:session_id>', methods=['GET'])
@jwt_required()
def get_history(session_id):
    """获取会话的历史消息"""
    messages = ChatMessageModel.get_by_session(session_id)
    return jsonify(messages)


@chat_bp.route('/create-repair', methods=['POST'])
@jwt_required()
def create_repair_from_chat():
    """前端弹窗提交维修工单"""
    user_id = get_jwt_identity()
    data = request.get_json()

    binding_id = data.get('binding_id')
    fault_type = data.get('fault_type')
    fault_description = data.get('fault_description')

    if not all([binding_id, fault_type, fault_description]):
        return jsonify({'message': '缺少必要参数'}), 400

    # 验证产品是否属于该用户
    products = UserProductModel.get_by_user(user_id, 1, 100)
    product_info = None
    for p in products['items']:
        if p['binding_id'] == binding_id:
            product_info = p
            break

    if not product_info:
        return jsonify({'message': '产品不存在或不属于您'}), 400

    result = RepairOrderModel.create(
        user_id=user_id,
        product_id=product_info.get('product_id'),
        binding_id=binding_id,
        fault_type=fault_type,
        fault_description=fault_description
    )

    if not result:
        return jsonify({'message': '创建失败'}), 500

    return jsonify({
        'message': '维修工单创建成功',
        'order_number': result['order_number'],
        'repair_id': result['repair_id']
    })


# ──────────────────────────────────────────────
# 辅助函数
# ──────────────────────────────────────────────

def _try_fallback_context(user_id: int, message: str):
    """AI 未调用工具时的意图兜底，直接查询数据库"""
    message_lower = message.lower()

    if any(kw in message_lower for kw in ['产品', '型号', '绑定', '我的']):
        products = UserProductModel.get_by_user(user_id, 1, 10)
        if products['items']:
            return {"type": "products", "items": products['items']}

    elif any(kw in message_lower for kw in ['进度', '状态', '工单', '维修单']):
        orders = RepairOrderModel.get_by_user(user_id, 1, 5)
        if orders['items']:
            return {"type": "repair_orders", "items": orders['items']}

    elif any(kw in message_lower for kw in ['维修', '修理', '坏了', '故障']):
        products = UserProductModel.get_by_user(user_id, 1, 10)
        items = [
            {"binding_id": p['binding_id'], "product_name": p['product_name']}
            for p in products['items'] if p.get('binding_status') == 1
        ]
        if items:
            return {"type": "repair_hint", "products": items}

    return None