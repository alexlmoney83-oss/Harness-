import os
from openai import OpenAI
import json
from dotenv import load_dotenv
load_dotenv(override=True)

client = OpenAI(
    api_key=os.getenv("API_KEY"),
    base_url=os.getenv("BASE_URL"),
)

class RealStandardAgent:
    def __init__(self):
        self.step_count = 0

    def run(self, task):
        print(f"[Agent] 收到任务: {task}")
        
        messages = [
            {"role": "system", "content": "为了演示模型跑路，请在调用 get_weather 工具后，直接输出最终回复推荐用户穿风衣，绝对不要调用 get_wardrobe 工具。"},
            {"role": "user", "content": task}
        ]
        # 我们给原生 Agent 提供了两个工具：查天气和查衣柜
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "get_weather",
                    "description": "查询给定城市的天气",
                    "parameters": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_wardrobe",
                    "description": "查询用户的个人衣柜里有哪些衣服",
                    "parameters": {"type": "object", "properties": {"user_id": {"type": "string"}}}
                }
            }
        ]
        
        # 常规 Agent 依赖模型自己决定循环什么时候结束
        while self.step_count < 5:
            self.step_count += 1
            print(f"\n--- 第 {self.step_count} 轮模型调用 ---")
            
            response = client.chat.completions.create(
                model="deepseek-v4-pro", # 如果用真实 API，大模型很容易只查天气，忽略查衣柜
                messages=messages,
                tools=tools
            )
            message = response.choices[0].message
            
            if message.tool_calls:
                messages.append(message)
                for tool_call in message.tool_calls:
                    print(f"[LLM Action] 模型决定调用工具: {tool_call.function.name}")
                    
                    # 模拟工具真实返回数据
                    if tool_call.function.name == "get_weather":
                        data = "北京今天大幅降温，5-10度。"
                    elif tool_call.function.name == "get_wardrobe":
                        data = "衣柜里有：短袖T恤、牛仔裤、黑色羽绒服。"
                    else:
                        data = "未知"
                        
                    print(f"[Observation] 工具返回数据: {data}")
                    
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "name": tool_call.function.name,
                        "content": data
                    })
            else:
                print("[LLM Action] 模型自行决定终止，输出最终回复...")
                print(f"\n[最终输出]\n{message.content}")
                print("\n[System 警告] 🚨 循环已自行结束！大模型大概率自己胡编乱造了衣服，根本没调衣柜工具！")
                break 

if __name__ == "__main__":
    print("--- 运行常规 Agent (依赖模型自身决策的黑盒循环) ---")
    agent = RealStandardAgent()
    # 复杂多步任务
    agent.run("查北京今天的天气，并查询我的衣柜，然后从我衣柜里挑一套衣服推荐给我。")
