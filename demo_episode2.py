import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

# 加载配置
load_dotenv()
model_config = {
    "model": os.getenv("MODEL_NAME", "gpt-3.5-turbo"),
    "api_key": os.getenv("API_KEY"),
    "base_url": os.getenv("BASE_URL"),
}

# 1. Prompt: 解决“怎么对模型说”
system_prompt = """
你是一个资深客服。请用礼貌、简短的语气回答用户问题。
"""

# 2. Context: 解决“让模型看到什么”
context = {
    "user_query": "我要退款",
    "order_status": "已发货",
    "company_rule": "已发货订单需扣除邮费后退款",
    "harness_feedback": "" # Harness 注入的动态反馈
}

# 真实的大模型调用
def call_llm(prompt_text, current_context):
    llm = ChatOpenAI(**model_config)
    
    prompt_template = ChatPromptTemplate.from_messages([
        ("system", prompt_text),
        ("human", "当前上下文：\n{context}\n\n请处理用户请求。")
    ])
    
    chain = prompt_template | llm | StrOutputParser()
    
    # 格式化上下文
    context_str = f"用户问题: {current_context['user_query']}\n"
    context_str += f"订单状态: {current_context['order_status']}\n"
    context_str += f"公司规则: {current_context['company_rule']}\n"
    if current_context['harness_feedback']:
        context_str += f"【系统警告】: {current_context['harness_feedback']}\n"
        
    return chain.invoke({"context": context_str})

# 3. Harness: 解决“如何把模型放进系统里持续完成任务”
def run_agent(prompt, current_context):
    max_retries = 3
    step = 1
    
    # Harness 负责控制流程、重试、校验和收敛
    while step <= max_retries:
        try:
            print(f"\n--- [Harness 调度] 正在执行第 {step} 轮 ---")
            print("⏳ 正在调用大模型生成回复...")
            
            # 模型在这里只负责生成
            response = call_llm(prompt, current_context)
            print(f"🤖 模型输出: {response}")
            
            # Harness 负责校验结果是否可被验收
            if validate_output(response):
                print("✅ [Harness 验收] 任务成功完成，已满足业务规则！")
                return response
            else:
                print("⚠️ [Harness 纠偏] 结果不符合规范(未提醒邮费)，准备重试...")
                # 动态更新 Context，强制模型修正
                current_context["harness_feedback"] = "刚才的回复遗漏了公司规则，请务必在退款中提醒扣除邮费！"
                
        except Exception as e:
            print(f"❌ [Harness 兜底] 发生异常，尝试恢复: {e}")
            
        step += 1
        
    return "任务失败，Harness 终止流程。"

# 验收器：退款必须要提到“邮费”
def validate_output(response): 
    if "邮费" in response:
        return True
    return False

if __name__ == "__main__":
    run_agent(system_prompt, context)
