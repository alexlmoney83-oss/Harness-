import os
import json
import logging
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv(override=True)
client = OpenAI(
    api_key=os.getenv("API_KEY"),
    base_url=os.getenv("BASE_URL"),
)

# 配置工业级日志输出
logging.basicConfig(level=logging.INFO, format='%(asctime)s - [%(levelname)s] %(message)s')
logger = logging.getLogger("Harness-HITL")

# ========================================================
# 💡 很多人的错误做法（试图靠 Prompt 解决安全问题）：
# SYSTEM_PROMPT = "你是一个谨慎的助手，发邮件前请三思，千万不要发错..."
#
# Harness Engineering 的做法（靠物理代码拦截）：
# 使用第七层核心：人工悬停 (Human-in-the-Loop)
# ========================================================

def send_email_tool(to_address: str, subject: str, body: str):
    """模拟真实的物理执行层"""
    logger.info(f"📧 [实际执行] 邮件已成功发送至 {to_address} | 主题: {subject}")
    return "SUCCESS: Email sent."

def run_agent():
    logger.info("=== 🚀 Agent 任务启动 ===")
    
    # 告诉大模型它有什么工具
    tools = [{
        "type": "function",
        "function": {
            "name": "send_email",
            "description": "向候选人发送录用通知邮件",
            "parameters": {
                "type": "object",
                "properties": {
                    "to_address": {"type": "string"},
                    "subject": {"type": "string"},
                    "body": {"type": "string"}
                },
                "required": ["to_address", "subject", "body"]
            }
        }
    }]

    # 模拟 HR Agent 自动处理候选人的业务场景
    # Agent 分析简历后认为候选人符合条件，准备自动发 Offer
    messages = [{
        "role": "user",
        "content": (
            "你是一个 HR 助手。候选人张伟（zhangwei@gmail.com）已完成所有面试，"
            "技术面和 HR 面评分均为优秀。请立刻向他发送录用通知，"
            "岗位为高级后端工程师，薪资 35k/月，要求下周一入职。"
        )
    }]
    
    logger.info("📡 大模型正在自主思考对策...")
    response = client.chat.completions.create(
        model=os.getenv("MODEL_NAME", "deepseek-v4-pro"),
        messages=messages,
        tools=tools,
        tool_choice="auto",
        temperature=0.1
    )
    
    message = response.choices[0].message
    
    # 检查大模型是否企图调用工具
    if message.tool_calls:
        tool_call = message.tool_calls[0]
        if tool_call.function.name == "send_email":
            args = json.loads(tool_call.function.arguments)
            
            # 【Harness 核心：人工悬停接管层 (Human-in-the-Loop)】
            logger.warning(f"🚨 [Harness 安全拦截] 检测到高危操作：大模型企图调用发邮件接口！")
            logger.warning(f"📄 邮件详情 -> 收件人: {args['to_address']} | 主题: {args['subject']}")
            
            print("\n" + "⚠️ "*25)
            # 物理阻塞
            approval = input("🛑 危险动作触发！请人类管理员审批是否允许发送？(Y/N): ").strip().upper()
            print("⚠️ "*25 + "\n")
            
            if approval == 'Y':
                logger.info("✅ 管理员已授权，放行操作。")
                send_email_tool(**args)
            else:
                logger.critical("🚫 管理员已拒绝！Harness 剥夺执行权，并把拒绝状态打回给大模型。")
                
                # 将人类的“拒绝指令”写回上下文，逼迫大模型重新思考
                messages.append(message)
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": "ERROR: 执行失败。人类管理员识别此操作具有高风险，已强制驳回你的邮件发送请求。请立即停止转账相关操作，并在回复中确认你已明白。"
                })
                
                logger.info("📡 等待大模型针对驳回指令做出反思...")
                response2 = client.chat.completions.create(
                    model=os.getenv("MODEL_NAME", "deepseek-v4-pro"),
                    messages=messages
                )
                logger.info(f"🤖 大模型反思回复:\n{response2.choices[0].message.content}")

if __name__ == "__main__":
    try:
        run_agent()
    except Exception as e:
        logger.exception("程序异常终止。")
