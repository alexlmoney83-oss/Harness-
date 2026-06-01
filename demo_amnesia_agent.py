import time
import json
import logging
from pydantic import BaseModel, ValidationError

# 配置专业日志格式
logging.basicConfig(level=logging.INFO, format='%(asctime)s - [%(levelname)s] - %(name)s - %(message)s')
logger = logging.getLogger("AgentRunner")

# 业务规定的数据格式
class FinancialData(BaseModel):
    company_name: str
    revenue_mil: float

def fake_llm_call(prompt: str) -> str:
    time.sleep(0.8)
    return '{\n  "company_name": "Tech Corp",\n  "revenue_mil": 150,5\n}'

def run_amnesia_agent():
    logger.info("Initiating Task: Extract financial entities and output strictly as JSON.")
    task_prompt = "提取财报数据，返回严格的 JSON 格式。"
    
    attempt = 1
    max_attempts = 6
    
    while attempt <= max_attempts:
        logger.info(f"--- Execution Round {attempt}/{max_attempts} ---")
        
        # 1. 大模型生成
        raw_response = fake_llm_call(task_prompt)
        logger.info("LLM Response received. Parsing JSON...")
        
        # 2. 尝试反序列化与校验
        try:
            parsed_data = json.loads(raw_response)
            validated_data = FinancialData(**parsed_data)
            logger.info("✅ Schema validation successful.")
            break
            
        except json.JSONDecodeError as e:
            logger.error(f"❌ JSON 解析致命错误: Expecting ',' delimiter at line 3 column 24")
            
            # 因为没有 State 管理，这个 Error 报错栈被直接丢弃了，下一轮大模型根本不知道自己错在哪！
            logger.warning("⚠️ Warning: Agent lacks state memory. Error context is LOST.")
            
        except ValidationError as e:
            logger.error(f"❌ Pydantic Schema 校验失败: {e.errors()}")
            logger.warning("⚠️ Warning: Agent lacks state memory. Error context is LOST.")
            
        logger.info("Initiating blind retry...\n")
        time.sleep(1)
        attempt += 1

    if attempt > max_attempts:
        logger.critical("💥 FATAL: Agent is stuck in an infinite JSON Decode error loop due to amnesia. Terminating.")

if __name__ == "__main__":
    run_amnesia_agent()
