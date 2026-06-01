import time

# --- 模拟组件 (用于视频演示效果) ---
class MockToolCall:
    def __init__(self, name, args):
        self.name = name
        self.args = args

class MockResponse:
    def __init__(self, content=None, tool_calls=None):
        self.content = content
        self.tool_calls = tool_calls

class MockLLM:
    def chat(self, state, tools):
        # 根据状态记录，模拟 LLM 的决策过程
        if len(state) == 1:
            print("[LLM] 思考: 需要调用天气 API 获取实时数据。")
            time.sleep(0.5)
            return MockResponse(tool_calls=[MockToolCall("weather_api", {"city": "北京"})])
        elif len(state) > 1 and "失败" in str(state[-1].get("content", "")):
            print("[LLM] 思考: 天气 API 超时了，我试试用网页搜索作为备用方案。")
            time.sleep(0.5)
            return MockResponse(tool_calls=[MockToolCall("search_web", {"query": "北京今天天气预报"})])
        else:
            print("[LLM] 思考: 信息收集足够了，开始生成最终回答。")
            time.sleep(0.5)
            return MockResponse(content="根据网页搜索结果，北京今天晴朗，气温 15-25 度。")

def safe_execute(tool_call):
    time.sleep(1)
    if tool_call.name == "weather_api":
        raise TimeoutError("API connection timed out.")
    elif tool_call.name == "search_web":
        print("[Harness 调度] 网页检索成功。获取到公开网页信息。")
        return "网页资料显示：北京今日晴，气温15-25度。"
    return "成功"


# --- 核心演示代码 (带有 Harness 控制的状态) ---
class HarnessToolManager:
    def __init__(self):
        self.state = [] # 状态记忆
        self.llm = MockLLM()
        self.tools = ["weather_api", "search_web"]

    def run_with_harness(self, user_query):
        self.state.append({"role": "user", "content": user_query})
        step_count = 0
        MAX_RETRIES = 3
        
        while step_count < MAX_RETRIES: # 熔断控制
            step_count += 1
            print(f"\n--- 第 {step_count} 轮思考 ---")
            
            tool_call_response = self.llm.chat(self.state, self.tools)
            
            # 如果没有工具调用，说明大模型给出了最终答案
            if not tool_call_response.tool_calls:
                print("\n[Harness] 任务最终成功！输出结果：")
                print(f"👉 {tool_call_response.content}")
                return tool_call_response.content
                
            tool_call = tool_call_response.tool_calls[0]
            
            try:
                # 1. 安全调度与执行
                print(f"[Harness 调度] 正在执行工具: {tool_call.name}...")
                result = safe_execute(tool_call)
                self.state.append({"role": "tool", "content": result})
                
            except TimeoutError as e:
                # 2. 异常捕获与状态恢复 (Harness核心)
                print("[Harness 拦截] 警告：工具超时，正在引导模型更换策略...")
                error_msg = f"系统提示：工具 {tool_call.name} 失败 (Timeout)，请换个关键词或改用其他工具。"
                self.state.append({"role": "system", "content": error_msg})

        print("\n[Harness 拦截] 达到最大重试次数，强制熔断终止。")


if __name__ == "__main__":
    print("--- 开始运行带有 Harness 控制的 Agent ---")
    manager = HarnessToolManager()
    # 运行这段代码，你会看到 Harness 成功拦截报错，并引导模型走向正确路径
    manager.run_with_harness("帮我查一下北京今天的天气")
