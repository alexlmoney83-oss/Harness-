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
logger = logging.getLogger("Harness-DynamicSkill")

# ==============================================================================
# 🛠️ 第一部分：定义全局的“重型全自动 Skill 库”
# 很多新手会把这些庞大的工具一次性全塞给大模型，导致大模型“选择困难”与幻觉
# ==============================================================================
SKILL_LIBRARY = {
    "search_web": {
        "type": "function",
        "function": {
            "name": "search_web",
            "description": "在互联网上搜索资料、教程或解决方案。",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"]
            }
        }
    },
    "execute_bash": {
        "type": "function",
        "function": {
            "name": "execute_bash",
            "description": "在操作系统的终端执行 shell 命令（如安装依赖、跑测试）。",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string"}},
                "required": ["command"]
            }
        }
    },
    "web_design_tool": {
        "type": "function",
        "function": {
            "name": "web_design_tool",
            "description": "生成前端代码（HTML/React）并在本地直接渲染出交互式网页。",
            "parameters": {
                "type": "object",
                "properties": {
                    "component_name": {"type": "string"},
                    "code_content": {"type": "string"}
                },
                "required": ["component_name", "code_content"]
            }
        }
    },
    "read_file": {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取本地磁盘的文件内容。",
            "parameters": {
                "type": "object",
                "properties": {"filename": {"type": "string"}},
                "required": ["filename"]
            }
        }
    }
}

# ==============================================================================
# 🛡️ 第二部分：Harness 核心防线 —— 动态 Skill 热插拔控制器
# ==============================================================================
class DynamicSkillManager:
    """Harness 技能调度器：根据业务流阶段，严格控制大模型可见的工具边界"""
    
    def __init__(self):
        # 初始状态没有任何技能
        self.active_skills = []

    def load_phase_skills(self, phase: str) -> list:
        """【热插拔核心】基于业务阶段，物理没收不相关技能"""
        logger.info(f"🔄 [状态机] 业务进入【{phase.upper()}】阶段，正在重组 Agent 技能库...")
        
        if phase == "research":
            # 调研阶段：只允许搜索和读文件，剥夺写代码和终端执行权限
            self.active_skills = [SKILL_LIBRARY["search_web"], SKILL_LIBRARY["read_file"]]
            logger.warning("🔒 已注销 [web_design_tool, execute_bash] 技能，防止模型在调研时乱写代码。")
            
        elif phase == "coding":
            # 编码阶段：剥夺上网搜索权限，强迫大模型专注输出代码渲染网页
            self.active_skills = [SKILL_LIBRARY["web_design_tool"]]
            logger.warning("🔒 已注销 [search_web, execute_bash] 技能，治愈大模型“选择困难症”。")
            
        elif phase == "testing":
            # 测试阶段：只允许终端执行和读取报错
            self.active_skills = [SKILL_LIBRARY["execute_bash"], SKILL_LIBRARY["read_file"]]
            logger.warning("🔒 已注销 [web_design_tool, search_web] 技能。")
            
        else:
            self.active_skills = []
            
        skill_names = [s["function"]["name"] for s in self.active_skills]
        logger.info(f"✅ [技能挂载完成] 当前开放技能: {skill_names}\n")
        return self.active_skills


# ==============================================================================
# 🧠 附加：意图网关 (Intent Router)
# 根据用户的自然语言，动态决定把大模型推进哪个初始车间
# ==============================================================================
def determine_initial_phase(user_task: str) -> str:
    logger.info("🚦 [意图网关] 正在分析用户指令，动态路由初始阶段...")
    if "写" in user_task or "代码" in user_task or "组件" in user_task:
        return "coding"
    elif "测" in user_task or "运行" in user_task or "终端" in user_task:
        return "testing"
    else:
        return "research"

# ==============================================================================
# 🚀 第三部分：运行全自动 Agent 业务流
# ==============================================================================
def run_autonomous_agent():
    skill_manager = DynamicSkillManager()
    
    # 模拟用户下达任务
    user_task = "帮我写一个 React 登录界面的代码组件，并保存到 login.jsx"
    logger.info(f"🎯 [任务下达] {user_task}\n")
    
    # 💡 很多人的错误做法 (Anti-Pattern)：
    # 把 SKILL_LIBRARY 里 4 个大技能全传进去，结果大模型面对几十个可选工具产生幻觉。
    
    # 🛡️ Harness 的工业级做法：纯代码状态机流转 (Finite State Machine)
    # 第一步：绝对不写死！通过意图网关，动态判定初始车间
    current_phase = determine_initial_phase(user_task)
    
    max_steps = 10
    step = 0
    
    while current_phase != "done" and step < max_steps:
        step += 1
        print("\n" + "="*50)
        logger.info(f"🚀 [状态机流转] 引擎当前进入阶段: {current_phase.upper()}")
        
        # 【核心逻辑】根据当前阶段，动态热插拔 Skill
        active_tools = skill_manager.load_phase_skills(current_phase)
        
        # 动态组装提示词
        if current_phase == "research":
            sys_prompt = "你是调研员，请搜索 React 登录界面的最佳实践。"
        elif current_phase == "coding":
            sys_prompt = "你是顶级前端工程师。你现在的唯一任务是生成代码并渲染网页。"
        elif current_phase == "testing":
            sys_prompt = "你是测试工程师。请运行 Bash 命令测试刚才生成的代码。"
            
        messages = [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": user_task}
        ]
        
        logger.info(f"📡 正在调用大模型（当前只挂载了针对 {current_phase} 的专属技能）...")
        
        # --- 真实调用大模型的过程 ---
        max_retries = 3
        for attempt in range(1, max_retries + 1):
            try:
                response = client.chat.completions.create(
                    model=os.getenv("MODEL_NAME", "deepseek-v4-pro"),
                    messages=messages,
                    tools=active_tools,
                    tool_choice="required" if active_tools else "none", 
                    temperature=0.1
                )
                
                tool_call = response.choices[0].message.tool_calls[0]
                func_name = tool_call.function.name
                
                logger.info(f"🎯 [意图精准捕获] 大模型在 {current_phase} 阶段精准调用了专属工具: {func_name}()")
                break
                
            except Exception as e:
                logger.error(f"❌ [第 {attempt} 次尝试] 节点执行崩溃: {str(e)}")
                if attempt == max_retries:
                    logger.error("🚨 连续报错超过 3 次，触发物理熔断！")
                    return
        
        # ==========================================================
        # 🧠 状态机路由引擎 (Router)：由纯 Python 代码决定下一步去哪
        # 绝对不是让大模型自己决定，而是根据刚才工具的执行结果来判断
        # ==========================================================
        logger.info("⚙️ 引擎开始结算当前阶段结果，计算下一阶段...")
        
        if current_phase == "research":
            # 真实情况下，这里会检查搜索是否查到了足够的信息
            logger.info("✅ 资料收集完毕，流转至编码阶段。")
            current_phase = "coding"
            
        elif current_phase == "coding":
            # 真实情况下，这里会检查文件是否成功写入本地
            logger.info("✅ 代码文件已生成，流转至测试阶段。")
            current_phase = "testing"
            
        elif current_phase == "testing":
            # 真实情况下，这里会检查 bash 运行返回值是否为 0
            logger.info("✅ Bash 测试全部通过，任务完美结束。")
            current_phase = "done"

if __name__ == "__main__":
    run_autonomous_agent()
