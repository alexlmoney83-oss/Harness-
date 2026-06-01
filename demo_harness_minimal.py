import time

# ==========================================
# Harness Engineering：50行极简全家桶代码
# 没有任何复杂的框架，只有纯粹的控制流
# ==========================================

# 1. 状态记事本 (State & Memory)
state = {"task": "查询天气并打分", "weather": None, "score": None, "retry": 0}

# 2. 外部工具手脚 (Tools)
def tool_get_weather():
    print("🔧 [工具节点] 正在调用外部API...")
    time.sleep(1)
    return "大雨"

# 3. 大模型大脑 (LLM)
def llm_generate_score(weather):
    print(f"🧠 [大脑节点] 思考中...根据天气 '{weather}' 生成心情得分...")
    time.sleep(1)
    # 模拟大模型第一次发疯不听话，第二次才乖乖听话
    if state["retry"] == 0:
        return "得分：零分"  # 故意格式错误
    return "0"  # 格式正确

# 4. 代码裁判 (Validator)
def validator_node(score):
    print(f"⚖️ [裁判节点] 拦截输出并校验格式: '{score}'")
    time.sleep(0.5)
    if not score.isdigit():
        print("❌ 校验失败：必须是纯数字！")
        return False
    print("✅ 校验通过！")
    return True

# 5. Harness 编排引擎 (执行编排 & 异常兜底)
def run_harness():
    print("=== 🚀 Harness 极简工业系统启动 ===")
    
    # 步骤 A：调工具拿到真实世界的数据，拒绝幻觉
    state["weather"] = tool_get_weather()
    
    # 步骤 B：用死循环彻底管住大模型
    while state["retry"] < 3:
        output = llm_generate_score(state["weather"])
        
        # 步骤 C：必须经过裁判同意，才能结束任务
        if validator_node(output):
            state["score"] = output
            print(f"\n🎉 任务成功闭环！后端拿到的最终数据: {state['score']}")
            return
            
        state["retry"] += 1
        print(f"⚠️ Harness 发起第 {state['retry']} 次重试...\n")
        time.sleep(1)
        
    # 步骤 D：异常兜底
    print("🚨 [异常兜底] 大模型失控，强制切断！抛出异常兜底数据。")

if __name__ == "__main__":
    run_harness()
