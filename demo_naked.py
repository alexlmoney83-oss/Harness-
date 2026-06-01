import time

# --- 模拟组件 (用于视频演示效果) ---
class MockToolCall:
    def __init__(self, name, args):
        self.name = name
        self.args = args

class MockResponse:
    def __init__(self):
        # 模拟 LLM 决定调用天气 API 工具
        self.tool_calls = [MockToolCall("weather_api", {"city": "北京"})]

class MockLLM:
    def chat(self, messages, tools):
        print(f"[LLM] 分析用户输入: {messages[0]['content']}")
        print(f"[LLM] 决定调用工具...")
        time.sleep(1)
        return MockResponse()

def execute_tool(name, args):
    print(f"[System] 尝试连接接口执行工具: {name}...")
    time.sleep(1)
    # 模拟网络延迟或接口故障，直接抛出异常
    raise TimeoutError(f"API connection timed out while executing '{name}'.")


# --- 核心演示代码 (无 Harness 裸奔状态) ---
def run_agent(user_query):
    llm = MockLLM()
    messages = [{"role": "user", "content": user_query}]
    
    # 1. 没有任何保护，直接把工具丢给大模型
    response = llm.chat(messages, tools=["weather_api"])
    tool_call = response.tool_calls[0]
    
    # 2. 如果接口超时或报错，这里直接崩溃退出！
    result = execute_tool(tool_call.name, tool_call.args)
    return result


if __name__ == "__main__":
    print("--- 开始运行裸奔的 Agent ---")
    # 运行这行代码，终端会直接因为 TimeoutError 报错抛出红字，程序彻底崩溃
    run_agent("帮我查一下北京今天的天气")
