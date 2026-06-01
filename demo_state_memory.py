import os
import json
import time
import logging
from openai import OpenAI
from typing import TypedDict
from pydantic import BaseModel, ValidationError
from dotenv import load_dotenv

load_dotenv(override=True)
client = OpenAI(
    api_key=os.getenv("API_KEY"),
    base_url=os.getenv("BASE_URL"),
)

# 配置工业级日志输出
logging.basicConfig(level=logging.INFO, format='%(asctime)s - [%(levelname)s] %(message)s')
logger = logging.getLogger("Harness")

# ==========================================
# 录屏演示开关：
# 先设置为 False，大模型无限报错的“失忆死循环”
# 再设置为 True，Harness 利用状态将错误打回，逼迫大模型纠正的“智能闭环”
# ==========================================
USE_STATE_MEMORY = True

class AgentState(TypedDict):
    validation_error: str
    retry_count: int

# 业务强约束的数据模型（大模型并不知道具体的 Key 是什么）
class FinancialData(BaseModel):
    company_code: str
    revenue_usd: float

def call_real_llm(state: AgentState) -> str:
    # 极其真实的业务场景：不给具体的 Schema，大模型大概率会按自己的习惯瞎猜 Key（比如 company_name 和 revenue）
    prompt = """任务: 提取以下新闻中的财务数据。
新闻：“Tech Corp 发布财报，本季度营收 150.5 亿美元。”
请严格输出 JSON 格式。"""
    
    # 【核心：状态注入】逼大模型长记性
    if USE_STATE_MEMORY and state.get("validation_error"):
        prompt += f"\n\n【系统最高级警告】你上次输出的 JSON 不符合我们的业务字段规范，引发了以下报错：\n{state['validation_error']}\n请严格根据报错信息中的字段要求（Field required）修改你的 JSON Key！"
    
    logger.info("正在调用大模型...")
    response = client.chat.completions.create(
        model=os.getenv("MODEL_NAME", "deepseek-v4-pro"),
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1
    )
    
    content = response.choices[0].message.content.strip()
    content = content.replace("```json", "").replace("```", "").strip()
    return content

def validator_node(output: str, state: AgentState) -> AgentState:
    try:
        data = json.loads(output)
        # Pydantic 强校验：如果大模型猜错了 Key，这里必报错
        FinancialData(**data)
        
        state["validation_error"] = ""
        logger.info(f"✅ 校验完全通过！数据完全符合业务模型: {data}")
        
    except ValidationError as e:
        # Pydantic 会自动生成极其详细的报错（哪个字段 missing）
        error_msg = f"ValidationError: {e.errors()}"
        logger.error(f"❌ 校验失败！缺少必填的业务字段。")
        
        # 【核心：状态更新】狠狠记下报错的 Traceback 栈
        state["validation_error"] = error_msg
        state["retry_count"] += 1
        
        if USE_STATE_MEMORY:
            logger.warning(f"已将 Pydantic 报错栈写入 State，准备在下一次逼迫大模型纠正。当前重试: {state['retry_count']} 次")
        else:
            logger.warning(f"⚠️ 当前重试: {state['retry_count']} 次")
            
    except json.JSONDecodeError:
        state["validation_error"] = "JSONDecodeError: Invalid JSON format"
        state["retry_count"] += 1
        logger.error("❌ 校验失败！输出不是合法的 JSON。")
            
    return state

def run_agent():
    state = AgentState(validation_error="", retry_count=0)
    
    logger.info(f"=== Agent 任务启动 (状态记忆: {'开启 ✅' if USE_STATE_MEMORY else '关闭 ❌'}) ===")
    
    while True:
        if state["retry_count"] >= 3:
            logger.critical("🚨 超过最大重试次数！Agent 陷入死胡同，强制终止转人工。")
            break
            
        logger.info(f"--- 第 {state['retry_count'] + 1} 轮执行 ---")
        output = call_real_llm(state)
        logger.info(f"大模型输出内容:\n{output}")
        
        state = validator_node(output, state)
        
        if not state["validation_error"]:
            logger.info("🎉 任务成功闭环！")
            break
        time.sleep(1)

if __name__ == "__main__":
    run_agent()
