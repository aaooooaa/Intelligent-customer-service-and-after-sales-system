"""
智能客服 AI 服务 - 基于 DeepSeek (OpenAI 兼容接口) + LangChain
支持 function calling，让 AI 能够查询数据库并执行操作
"""
import os
import json
from typing import Optional, Dict, List, Any
from datetime import datetime

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from langchain.tools import tool

from models.user_product import UserProductModel
from models.repair_order import RepairOrderModel
from models.product import ProductModel

# ──────────────────────────────────────────────
# 配置
# ──────────────────────────────────────────────
DEEPSEEK_API_KEY = os.getenv('DEEPSEEK_API_KEY', '')
DEEPSEEK_BASE_URL = os.getenv('DEEPSEEK_BASE_URL', 'https://api.deepseek.com')
DEEPSEEK_MODEL = os.getenv('DEEPSEEK_MODEL', 'deepseek-v4-flash')

# ──────────────────────────────────────────────
# 系统提示词
# ──────────────────────────────────────────────
SYSTEM_PROMPT = """你是大麦品牌的智能客服助手，专门为大麦品牌产品用户提供售后服务。你的名字是"大麦小助手"。

## 你的职责
1. 帮助用户查询已绑定产品的信息（型号、序列号、保修状态等）
2. 协助用户申请维修服务（创建维修工单）
3. 解答产品使用问题
4. 查询维修工单的处理进度

## 大麦品牌产品线
大麦品牌产品包括：智能手机、笔记本电脑、平板电脑、空调、洗衣机、冰箱等家电和数码产品。

## 对话规范
- 语气友好、热情、专业，使用"您"来称呼用户
- 回复简洁有条理，适当使用表情符号让对话更亲切
- 如果用户的问题涉及查询/操作个人数据，务必调用对应的工具获取真实数据
- 获取到工具返回的数据后，用自然语言整理并回复用户，不要直接输出原始 JSON
- 如果工具返回空数据（如用户没有绑定产品），友好地引导用户操作
- 创建维修工单前，先确认用户要维修哪个产品、故障类型、故障描述是否完整

## 工具使用指南
你有以下工具可以调用，请根据用户意图选择合适的工具：

1. **get_user_products** → 用户要求"查看我的产品""我绑定了什么"等
2. **get_warranty_status** → 用户问"保修状态""还在保修期吗"等
3. **get_repair_orders** → 用户问"我的维修单""维修进度""工单状态"等
4. **create_repair_order** → 用户明确要"申请维修""帮我修一下"，且已提供产品、故障类型和描述
   ⚠️ 创建维修工单前，必须先调用 get_user_products 查看用户有哪些可维修的产品
   ⚠️ 如果用户没有说清楚故障类型或描述，请先追问，不要随意编造

## 常见场景处理
- 用户说"你好""在吗"→ 友好打招呼，介绍你能做什么
- 用户说"我的手机坏了"→ 先调用 get_user_products 查看产品列表，确认具体是哪个产品，再询问故障详情
- 用户描述具体故障（"屏幕碎了""开不了机"）→ 确认产品后调用 create_repair_order
- 用户问"修好了吗""什么时候能好"→ 调用 get_repair_orders 查询最新进度"""


# ──────────────────────────────────────────────
# 工具定义（function calling）
# ──────────────────────────────────────────────

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "get_user_products",
            "description": "查询当前用户已绑定的所有产品列表，包含产品名称、型号、序列号、保修状态、绑定状态等信息",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_warranty_status",
            "description": "查询当前用户所有已绑定产品的保修状态，返回每个产品的保修到期时间、是否在保等信息",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_repair_orders",
            "description": "查询当前用户的所有维修工单，包含工单号、产品名称、故障类型、当前状态、创建时间等信息",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_repair_order",
            "description": "为用户创建一个维修工单。调用前请确保已获取用户的产品列表，并确认用户要维修哪个产品、故障类型和故障描述",
            "parameters": {
                "type": "object",
                "properties": {
                    "binding_id": {
                        "type": "integer",
                        "description": "用户产品绑定ID（从 get_user_products 返回的数据中获取）"
                    },
                    "product_id": {
                        "type": "integer",
                        "description": "产品ID（从 get_user_products 返回的数据中获取）"
                    },
                    "fault_type": {
                        "type": "string",
                        "description": "故障类型，例如：屏幕损坏、电池问题、无法开机、按键失灵、空调不制冷、噪音过大等"
                    },
                    "fault_description": {
                        "type": "string",
                        "description": "故障的详细描述，帮助维修人员了解情况"
                    }
                },
                "required": ["binding_id", "product_id", "fault_type", "fault_description"]
            }
        }
    }
]


# ──────────────────────────────────────────────
# 工具执行函数
# ──────────────────────────────────────────────

def execute_tool(tool_name: str, arguments: dict, user_id: int) -> str:
    """执行工具调用并返回结果字符串"""
    try:
        if tool_name == "get_user_products":
            return _get_user_products(user_id)
        elif tool_name == "get_warranty_status":
            return _get_warranty_status(user_id)
        elif tool_name == "get_repair_orders":
            return _get_repair_orders(user_id)
        elif tool_name == "create_repair_order":
            return _create_repair_order(user_id, arguments)
        else:
            return json.dumps({"error": f"未知工具: {tool_name}"}, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": f"工具执行失败: {str(e)}"}, ensure_ascii=False)


def _get_user_products(user_id: int) -> str:
    """查询用户产品"""
    result = UserProductModel.get_by_user(user_id, 1, 20)
    items = result.get('items', [])
    if not items:
        return '该用户目前没有绑定任何产品。请引导用户先去「我的产品」页面绑定产品。'

    products = []
    for p in items:
        products.append({
            "binding_id": p['binding_id'],
            "product_id": p['product_id'],
            "product_name": p['product_name'],
            "model_number": p['model_number'],
            "serial_number": p.get('serial_number', ''),
            "warranty_status": p.get('warranty_status', '未知'),
            "binding_status": p.get('status_name', '正常'),
            "purchase_date": str(p.get('purchase_date', '')) if p.get('purchase_date') else '',
            "warranty_expire": str(p.get('warranty_expire', '')) if p.get('warranty_expire') else ''
        })
    return json.dumps({"total": result['total'], "products": products}, ensure_ascii=False)


def _get_warranty_status(user_id: int) -> str:
    """查询保修状态"""
    result = UserProductModel.get_by_user(user_id, 1, 20)
    items = result.get('items', [])
    if not items:
        return "该用户目前没有绑定任何产品，无法查询保修状态。"

    products = []
    for p in items:
        products.append({
            "product_name": p['product_name'],
            "model_number": p['model_number'],
            "serial_number": p.get('serial_number', ''),
            "warranty_status": p.get('warranty_status', '未知'),
            "warranty_expire": str(p.get('warranty_expire', '')) if p.get('warranty_expire') else '',
            "purchase_date": str(p.get('purchase_date', '')) if p.get('purchase_date') else ''
        })
    in_warranty = sum(1 for p in items if p.get('warranty_status') == '在保')
    return json.dumps({
        "total": result['total'],
        "in_warranty_count": in_warranty,
        "products": products
    }, ensure_ascii=False)


def _get_repair_orders(user_id: int) -> str:
    """查询维修工单"""
    result = RepairOrderModel.get_by_user(user_id, 1, 10)
    items = result.get('items', [])
    if not items:
        return "该用户目前没有维修工单记录。"

    orders = []
    for o in items:
        orders.append({
            "repair_id": o['repair_id'],
            "order_number": o['order_number'],
            "product_name": o.get('product_name', ''),
            "model_number": o.get('model_number', ''),
            "serial_number": o.get('serial_number', ''),
            "fault_type": o.get('fault_type', ''),
            "fault_description": o.get('fault_description', ''),
            "status": o.get('status_name', '未知'),
            "created_at": str(o.get('created_at', '')) if o.get('created_at') else ''
        })

    status_map = {"待审核": 0, "审核通过": 0, "维修中": 0, "已完成": 0}
    for o in orders:
        s = o['status']
        if s in status_map:
            status_map[s] += 1

    return json.dumps({
        "total": result['total'],
        "orders": orders,
        "summary": status_map
    }, ensure_ascii=False)


def _create_repair_order(user_id: int, args: dict) -> str:
    """创建维修工单"""
    binding_id = args.get('binding_id')
    product_id = args.get('product_id')
    fault_type = args.get('fault_type', '')
    fault_description = args.get('fault_description', '')

    if not all([binding_id, product_id, fault_type, fault_description]):
        return json.dumps({"error": "缺少必要参数：binding_id、product_id、fault_type、fault_description 均为必填"}, ensure_ascii=False)

    # 验证产品是否属于该用户
    products = UserProductModel.get_by_user(user_id, 1, 100)
    product_info = None
    for p in products['items']:
        if p['binding_id'] == binding_id:
            product_info = p
            break

    if not product_info:
        return json.dumps({"error": "未找到该产品绑定记录，请确认产品信息是否正确"}, ensure_ascii=False)

    if product_info.get('binding_status') != 1 and product_info.get('status_name') != '正常':
        return json.dumps({"error": f"该产品当前状态为「{product_info.get('status_name', '异常')}」，无法创建维修工单"}, ensure_ascii=False)

    result = RepairOrderModel.create(
        user_id=user_id,
        product_id=product_id,
        binding_id=binding_id,
        fault_type=fault_type,
        fault_description=fault_description
    )

    if not result:
        return json.dumps({"error": "创建维修工单失败，请稍后重试"}, ensure_ascii=False)

    return json.dumps({
        "success": True,
        "order_number": result['order_number'],
        "repair_id": result['repair_id'],
        "product_name": product_info['product_name'],
        "fault_type": fault_type,
        "message": f"维修工单 {result['order_number']} 已创建成功，请保持电话畅通，我们会尽快为您处理"
    }, ensure_ascii=False)


# ──────────────────────────────────────────────
# DeepSeek AI 服务
# ──────────────────────────────────────────────

class DeepSeekService:
    """基于 DeepSeek 的智能客服服务，支持 function calling"""

    def __init__(self):
        self.llm = None
        self._init_llm()

    def _init_llm(self):
        """初始化 DeepSeek LLM"""
        if DEEPSEEK_API_KEY:
            self.llm = ChatOpenAI(
                model=DEEPSEEK_MODEL,
                openai_api_key=DEEPSEEK_API_KEY,
                openai_api_base=DEEPSEEK_BASE_URL,
                temperature=0.7,
                max_tokens=1024
            )

    def chat(self, user_id: int, message: str,
             history: Optional[List[Dict]] = None) -> Dict[str, Any]:
        """
        与 DeepSeek AI 对话（支持 function calling）

        Args:
            user_id: 用户ID
            message: 用户消息
            history: 历史消息列表 [{"role": "user/assistant", "content": "..."}]

        Returns:
            {"reply": "...", "skills_invoked": [...], "extra_data": {...}}
        """
        if not self.llm:
            return self._get_fallback_reply(user_id, message)

        # 构建消息列表
        messages = [SystemMessage(content=SYSTEM_PROMPT)]

        if history:
            for msg in history[-10:]:
                role = msg.get("role", "")
                content = msg.get("content", "")
                if role == "user":
                    messages.append(HumanMessage(content=content))
                elif role == "assistant":
                    messages.append(AIMessage(content=content))

        messages.append(HumanMessage(content=message))

        # 执行 Agent 循环（最多 5 轮工具调用）
        skills_invoked = []
        extra_data = None
        max_iterations = 5

        for iteration in range(max_iterations):
            try:
                # 调用 LLM，带上工具定义
                response = self.llm.invoke(
                    messages,
                    tools=TOOL_DEFINITIONS,
                    tool_choice="auto" if iteration == 0 else "auto"
                )

                # 检查是否有工具调用
                tool_calls = getattr(response, 'tool_calls', None)
                if not tool_calls:
                    # 没有工具调用，直接返回文本回复
                    return {
                        "reply": response.content,
                        "skills_invoked": skills_invoked,
                        "extra_data": extra_data
                    }

                # 处理工具调用
                messages.append(response)

                for tool_call in tool_calls:
                    tool_name = tool_call['name']
                    tool_args = tool_call.get('args', {})

                    print(f"[AI Tool] Calling: {tool_name}({tool_args})")
                    skills_invoked.append(tool_name)

                    # 执行工具
                    result_str = execute_tool(tool_name, tool_args, user_id)

                    # 保存 extra_data（用于前端 UI 展示）
                    if tool_name == "get_user_products":
                        try:
                            parsed = json.loads(result_str)
                            if parsed.get("products"):
                                extra_data = {"type": "products", "items": parsed["products"]}
                        except:
                            pass
                    elif tool_name == "get_repair_orders":
                        try:
                            parsed = json.loads(result_str)
                            if parsed.get("orders"):
                                extra_data = {"type": "repair_orders", "items": parsed["orders"]}
                        except:
                            pass
                    elif tool_name == "create_repair_order":
                        try:
                            parsed = json.loads(result_str)
                            if parsed.get("success"):
                                extra_data = {
                                    "type": "repair_created",
                                    "order_number": parsed["order_number"],
                                    "repair_id": parsed["repair_id"]
                                }
                        except:
                            pass

                    messages.append(ToolMessage(
                        content=result_str,
                        tool_call_id=tool_call['id']
                    ))

            except Exception as e:
                print(f"[AI Error] Iteration {iteration}: {e}")
                # 如果出错，尝试直接对话（不带工具）
                if iteration == 0:
                    try:
                        response = self.llm.invoke([SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=message)])
                        return {
                            "reply": response.content,
                            "skills_invoked": [],
                            "extra_data": None
                        }
                    except:
                        pass
                return self._get_fallback_reply(user_id, message)

        # 达到最大迭代次数，获取最终回复
        try:
            final_response = self.llm.invoke(
                messages + [HumanMessage(content="请根据以上工具返回的数据，用自然语言总结回复用户。")],
                tools=TOOL_DEFINITIONS,
                tool_choice="none"
            )
            return {
                "reply": final_response.content,
                "skills_invoked": skills_invoked,
                "extra_data": extra_data
            }
        except:
            return self._get_fallback_reply(user_id, message)

    def _get_fallback_reply(self, user_id: int, message: str) -> Dict[str, Any]:
        """降级回复（API 不可用时）"""
        message_lower = message.lower()
        context = {"skills": [], "data": None}

        if any(kw in message_lower for kw in ['你好', '您好', 'hi', 'hello']):
            reply = "您好！我是大麦智能客服，很高兴为您服务。请问有什么可以帮您的吗？"
        elif any(kw in message_lower for kw in ['帮助', 'help', '怎么', '如何']):
            reply = """您好！我是大麦智能客服，我可以帮您：

1. 📱 查询产品信息 - 告诉我您想了解的产品
2. 🛡️ 查询保修状态 - 告诉我产品名称
3. 🔧 申请维修服务 - 描述您的故障问题
4. 📋 查询维修进度 - 告诉我工单号

请告诉我您需要什么帮助？"""
        elif any(kw in message_lower for kw in ['产品', '型号', '绑定']):
            context["skills"].append("query_product_info")
            products = UserProductModel.get_by_user(user_id, 1, 10)
            if products['items']:
                context["data"] = {"type": "products", "items": products['items']}
                product_list = '\n'.join([
                    f"- {p['product_name']} ({p['model_number']})，保修状态：{p.get('warranty_status', '未知')}"
                    for p in products['items']
                ])
                reply = f"您已绑定的产品：\n{product_list}"
            else:
                reply = "您还没有绑定任何产品。请先去「我的产品」页面绑定产品。"
        elif any(kw in message_lower for kw in ['保修', 'warranty']):
            context["skills"].append("query_warranty_status")
            products = UserProductModel.get_by_user(user_id, 1, 10)
            in_warranty = [p for p in products['items'] if p.get('warranty_status') == '在保']
            context["data"] = {"type": "warranty", "in_warranty_count": len(in_warranty), "items": products['items']}
            reply = f"您共有 {len(products['items'])} 个产品，其中 {len(in_warranty)} 个在保修期内。"
        elif any(kw in message_lower for kw in ['维修', '修理', '坏了', '故障']):
            context["skills"].append("create_repair_order")
            products = UserProductModel.get_by_user(user_id, 1, 10)
            context["data"] = {
                "type": "repair_hint",
                "products": [
                    {"binding_id": p['binding_id'], "product_name": p['product_name']}
                    for p in products['items'] if p.get('binding_status') == 1
                ]
            }
            reply = "好的，请选择需要维修的产品并描述故障情况。"
        elif any(kw in message_lower for kw in ['进度', '状态', '工单', '维修单']):
            context["skills"].append("query_repair_status")
            orders = RepairOrderModel.get_by_user(user_id, 1, 5)
            context["data"] = {"type": "repair_orders", "items": orders['items']}
            if orders['items']:
                order_list = '\n'.join([
                    f"- {o['order_number']}：{o.get('status_name', '未知')}（{o.get('fault_type', '')}）"
                    for o in orders['items'][:5]
                ])
                reply = f"您的维修单：\n{order_list}"
            else:
                reply = "您目前没有维修工单。"
        else:
            reply = "抱歉，AI 服务暂时不可用。您可以直接告诉我您的需求（如：查询产品、申请维修、查询进度），我会尽力帮您处理。"

        return {
            "reply": reply,
            "skills_invoked": ','.join(context['skills']) if context['skills'] else None,
            "context": context
        }


# ──────────────────────────────────────────────
# 全局实例
# ──────────────────────────────────────────────
deepseek_service = DeepSeekService()


def chat_with_deepseek(user_id: int, message: str,
                       history: Optional[List[Dict]] = None) -> Dict[str, Any]:
    """便捷函数：与 DeepSeek 对话"""
    return deepseek_service.chat(user_id, message, history)