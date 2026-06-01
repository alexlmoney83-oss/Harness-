import os
import json
import time
import logging
from openai import OpenAI
from pydantic import BaseModel, Field
from typing import List, TypedDict
from dotenv import load_dotenv

load_dotenv(override=True)
client = OpenAI(
    api_key=os.getenv("API_KEY"),
    base_url=os.getenv("BASE_URL"),
)

# 配置工业级日志输出
logging.basicConfig(level=logging.INFO, format='%(asctime)s - [%(levelname)s] %(message)s')
logger = logging.getLogger("Harness-Fallback")


ENABLE_FALLBACK_RECOVERY = False

class AgentState(TypedDict):
    retry_count: int
    last_error: str

# 后端极其严格的嵌套数据结构（大模型很难一次猜对字段名）
class APIResponseV2(BaseModel):
    status_code: int = Field(default=200)
    secure_data_payload: List[str]

def call_real_llm(state: AgentState) -> str:
    # 真实场景：大模型面对没有明确字段说明的任务，通常会输出 {"names": ["张三", "李四"]} 这种常规 JSON
    prompt = """任务: 提取下面这段话里的人名，返回 JSON。
文本："今天开会的人有张三、李四和王五。"
注意：后端接口升级了，请尽量输出包含 status_code 和人名数组的 JSON，但不用太复杂。"""

    if state.get("last_error"):
        prompt += f"\n\n【系统警告】上次报错了：\n{state['last_error']}\n请尝试根据报错纠正字段名！"

    logger.info("📡 正在调用真实大模型...")
    response = client.chat.completions.create(
        model=os.getenv("MODEL_NAME", "deepseek-v4-pro"),
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1
    )
    
    content = response.choices[0].message.content.strip()
    return content.replace("```json", "").replace("```", "").strip()

def run_agent():
    state = AgentState(retry_count=0, last_error="")
    logger.info(f"=== 🚀 Agent 任务启动 (异常兜底机制: {'开启 🛡️' if ENABLE_FALLBACK_RECOVERY else '关闭 裸奔中 ❌'}) ===")
    
    while True:
        # 【核心：观测与异常兜底控制】
        if state["retry_count"] >= 3:
            if ENABLE_FALLBACK_RECOVERY:
                logger.critical("🚨 [Harness 异常干预] 识别到大模型连续 3 次解析失败，已彻底失控！")
                logger.critical("🚨 [Harness 异常干预] 立即切断大模型网络权限，剥夺控制权！")
                logger.info("🛡️ [Harness 恢复] 正在启动安全降级备用方案...")
                
                # Harness 抛弃大模型的垃圾输出，返回一个绝对安全的兜底对象，防止后端崩溃
                fallback_data = APIResponseV2(status_code=500, secure_data_payload=["[无法提取，转接人工通道]"])
                logger.info(f"✅ 任务结束：虽然大模型翻车，但系统通过【安全兜底】平稳落地！\n最终传递给后端的数据: {fallback_data.model_dump_json()}")
                break
            else:
                # 裸奔模式：没有兜底，程序直接抛出异常，整个后台崩溃！
                logger.error("💥 错误：大模型陷入无限失败循环！系统缺乏兜底机制，即将全面崩溃！")
                raise Exception("Fatal System Crash: LLM failed to generate valid backend schema after maximum retries.")
            
        logger.info(f"\n--- 第 {state['retry_count'] + 1} 轮执行 ---")
        output = call_real_llm(state)
        logger.info(f"大模型输出内容:\n{output}")
        
        try:
            data = json.loads(output)
            # 裁判节点：Pydantic 强校验
            validated = APIResponseV2(**data)
            logger.info(f"🎉 校验完全通过！数据合法: {validated}")
            break
        except Exception as e:
            error_msg = "JSON 字段名 (Key) 错误，不符合后端严苛的未公开规范！请继续尝试猜测正确的字段名。"
            logger.error(f"❌ 校验失败：大模型猜错了后端严苛的字段名 (Schema)。")
            state["last_error"] = error_msg
            state["retry_count"] += 1
            time.sleep(1)

if __name__ == "__main__":
    try:
        run_agent()
    except Exception as e:
        logger.exception("程序异常终止。")
