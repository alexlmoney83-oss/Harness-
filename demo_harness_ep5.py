import os
from openai import OpenAI
from dotenv import load_dotenv
load_dotenv(override=True)

client = OpenAI(
    api_key=os.getenv("API_KEY"),
    base_url=os.getenv("BASE_URL"),
)

class HarnessOrchestrator:
    def __init__(self):
        self.weather_data = None
        self.wardrobe_data = None
        self.final_answer = None

    def call_llm(self, prompt):
        response = client.chat.completions.create(
            model=os.getenv("MODEL_NAME", "deepseek-v4-pro"),
            messages=[{"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content

    def validate_node(self, answer):
        print("[Harness 校验节点] 检查模型推荐的衣服是不是真的在衣柜里...")
        if "羽绒服" not in answer:
            print("[Harness 拦截] ❌ 规则校验失败：大模型胡编乱造了衣服，没用衣柜里的羽绒服。")
            return False
        print("[Harness 校验] ✅ 目标达成，模型严格遵循了事实。")
        return True

    def run_workflow(self, task):
        print(f"[Harness] 收到连环任务，进入【流程编排】状态机: {task}")
        current_state = "GATHER_INFO_1"
        retry_prompt = ""
        
        # Harness 核心：流程状态机控制流转，直接绕过大模型不可靠的工具调用循环
        while current_state != "END":
            print(f"\n--- 流程节点: {current_state} ---")
            
            if current_state == "GATHER_INFO_1":
                print("[代码节点] 强制执行第一步：查询天气...")
                self.weather_data = "北京今天大幅降温，5-10度。"
                current_state = "GATHER_INFO_2"
                
            elif current_state == "GATHER_INFO_2":
                print("[代码节点] 强制执行第二步：查询衣柜...")
                self.wardrobe_data = "衣柜里有：短袖T恤、牛仔裤、黑色羽绒服。"
                current_state = "GENERATE"
                
            elif current_state == "GENERATE":
                print("[LLM 节点] 执行：信息收集完毕，交由大模型思考并生成...")
                prompt = f"任务:{task}\n天气:{self.weather_data}\n衣柜库存:{self.wardrobe_data}\n{retry_prompt}请输出穿搭推荐。"
                self.final_answer = self.call_llm(prompt)
                current_state = "VALIDATING"
                
            elif current_state == "VALIDATING":
                print(f"\n>> 模型尝试输出的草稿: \n{self.final_answer}\n")
                if not self.validate_node(self.final_answer):
                    print("[Harness 调度] 强制将模型踢回 GENERATE 节点重做！")
                    retry_prompt = "【Harness警告：你必须严格只使用衣柜里的衣服（羽绒服），不能胡编乱造！】\n"
                    current_state = "GENERATE"
                else:
                    current_state = "END"

        print(f"\n[Harness] 🎉 流程结束！最终输出：\n{self.final_answer}")

if __name__ == "__main__":
    print("--- 运行带有显式流程编排的 Harness ---")
    orchestrator = HarnessOrchestrator()
    orchestrator.run_workflow("查北京今天的天气，并查询我的衣柜，然后从我衣柜里挑一套衣服推荐给我。")
