import os
import re
import logging
from dotenv import load_dotenv
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from typing import TypedDict, List
from langchain_core.messages import HumanMessage
from graphviz import Digraph


#生成流程图片的代码
def generate_travel_graphviz():
    """生成旅行规划流程图（graphviz）"""
    # 初始化有向图
    dot = Digraph(
        name="TravelPlanner",
        format="png",  # 输出格式：png/svg/pdf均可
        encoding="utf-8",
        graph_attr={"rankdir": "TD", "fontname": "SimHei", "fontsize": "12"},  # 从上到下布局、支持中文
        node_attr={"fontname": "SimHei", "fontsize": "10", "style": "filled"},
        edge_attr={"fontname": "SimHei", "fontsize": "9"}
    )

    # 添加节点（自定义样式）
    dot.node("get_user_preference", "获取用户偏好", shape="ellipse", fillcolor="#e6f7ff")
    dot.node("plan_attractions", "景点规划", shape="box", fillcolor="#b3e0ff")
    dot.node("plan_food", "美食规划", shape="box", fillcolor="#b3e0ff")
    dot.node("check_budget", "预算审核", shape="diamond", fillcolor="#fff3cd")
    dot.node("re_plan", "重新规划", shape="box", fillcolor="#ffd966")
    dot.node("generate_final_plan", "生成最终方案", shape="box", fillcolor="#c1e1c1")
    dot.node("end", "结束", shape="ellipse", fillcolor="#f8f9fa")

    # 添加边（含条件分支标签）
    dot.edge("get_user_preference", "plan_attractions")
    dot.edge("plan_attractions", "plan_food")
    dot.edge("plan_food", "check_budget")
    dot.edge("check_budget", "generate_final_plan", label="预算达标")
    dot.edge("check_budget", "re_plan", label="预算超支")
    dot.edge("re_plan", "check_budget")
    dot.edge("generate_final_plan", "end")

    # 保存并渲染
    dot.save("travel_planner.dot")  # 保存DOT源文件
    dot.render("travel_planner")  # 生成PNG图片
    print("✅ 流程图已生成：travel_planner.png（当前目录）")


load_dotenv()

#连接大模型
llm = ChatOpenAI(
    model=os.getenv("MODEL_NAME"),
    api_key=os.getenv("API_KEY"),
    base_url=os.getenv("BASE_URL"),
)

#核心：全局状态管理，存储数据：旅行计划状态
class TravelPlanState(TypedDict):  # 整个图运行过程中，所需要的所有变量都放在类中
    city: str
    days: int
    budget: float
    user_preference: str
    attraction_plan: str
    food_plan: str
    total_cost: float
    is_budget_ok: bool
    final_plan: str
    conversation_history: list


#编辑工具函数
## 解析数字函数，因为预算上会有金额
def extract_numeric_value(s: str) -> float | None:
    """从字符串中提取最后一个数字（处理运算式/文字干扰）"""
    numbers = re.findall(r'\d+\.?\d*', s)
    if not numbers:
        return None
    last_num = numbers[-1]
    try:
        return float(last_num)
    except ValueError:
        return None
## 校验数字函数
def validate_numeric_input(input_str: str, input_type: str) -> int | float | None:
    """校验天数/预算输入合法性"""
    try:
        if input_type == "days":
            num = int(input_str)
            if num < 1 or num > 30:
                print("❌ 天数需在1-30之间，请重新输入！")
                return None
            return num
        elif input_type == "budget":
            num = float(input_str)
            if num < 100:
                print("❌ 预算需≥100元，请重新输入！")
                return None
            return num
    except ValueError:
        print(f"❌ 请输入合法的{input_type}数字！")
        return None

#核心函数：放在图的节点上
##获取用户偏好：网红，特种兵，穷游，打开。。。
def get_user_preference(state: TravelPlanState) -> TravelPlanState:
    """获取用户真实偏好输入"""
    if state.get("user_preference") and state["user_preference"].strip():
        return state

    print("\n📋 请补充你的旅行偏好（帮助我们生成更贴合的规划）")
    print("示例：亲子友好、偏爱本地小吃、性价比高、喜欢自然风光、网红打卡等")
    while True:
        preference = input("请输入你的旅行偏好（不能为空）：").strip()
        if preference:
            break
        print("❌ 偏好不能为空，请重新输入！")

    state["conversation_history"].append(f"用户输入偏好：{preference}")
    return {"user_preference": preference, "conversation_history": state["conversation_history"]}


#景点推荐师
def plan_attractions(state: TravelPlanState) -> TravelPlanState:
    """景点规划师"""
    prompt = f"""
    请为用户规划{state['city']} {state['days']}天的景点行程，要求：
    1. 贴合用户偏好：{state['user_preference']}
    2. 行程合理，不赶时间
    3. 给出每个景点的预估门票费用
    4. 最后汇总景点相关总费用（仅输出数字，单位元，不要加任何符号/文字）
    格式：
    行程：[详细行程描述]
    景点总费用：[纯数字]
    """
    response = llm.invoke([HumanMessage(content=prompt)])
    content = response.content

    plan_part = content.split("景点总费用：")[0].replace("行程：", "").strip()
    cost_part = content.split("景点总费用：")[1].strip()
    attraction_cost = extract_numeric_value(cost_part)
    if attraction_cost is None:
        attraction_cost = 0.0
        print(f"⚠️ 景点费用提取失败，默认赋值0元（原始字符串：{cost_part}）")

    state["conversation_history"].append(f"生成景点规划：{plan_part[:50]}...")
    return {
        "attraction_plan": plan_part,
        "total_cost": attraction_cost,
        "conversation_history": state["conversation_history"]
    }


#食物推荐师
def plan_food(state: TravelPlanState) -> TravelPlanState:
    """美食推荐师"""
    prompt = f"""
    请为用户规划{state['city']} {state['days']}天的美食行程，要求：
    1. 贴合用户偏好：{state['user_preference']}
    2. 推荐本地特色小吃/餐厅，标注人均消费
    3. 最后汇总美食相关总费用（仅输出数字，单位元，不要加任何符号/文字）
    格式：
    美食规划：[详细美食推荐]
    美食总费用：[纯数字]
    """
    response = llm.invoke([HumanMessage(content=prompt)])
    content = response.content

    food_plan_part = content.split("美食总费用：")[0].replace("美食规划：", "").strip()
    food_cost_part = content.split("美食总费用：")[1].strip()
    food_cost = extract_numeric_value(food_cost_part)
    if food_cost is None:
        food_cost = 0.0
        print(f"⚠️ 美食费用提取失败，默认赋值0元（原始字符串：{food_cost_part}）")

    total_cost = state["total_cost"] + food_cost
    state["conversation_history"].append(f"生成美食规划：{food_plan_part[:50]}...")
    return {
        "food_plan": food_plan_part,
        "total_cost": total_cost,
        "conversation_history": state["conversation_history"]
    }

#预算审核师：检查预算是否超了
def check_budget(state: TravelPlanState) -> TravelPlanState:
    """预算审核师"""
    budget = state["budget"]
    total_cost = state["total_cost"]
    is_budget_ok = total_cost <= budget

    reflection = f"预算{'达标' if is_budget_ok else '超支'}：预估{total_cost}元 {'≤' if is_budget_ok else '>'} 预算{budget}元"
    state["conversation_history"].append(f"预算审核：{reflection}")
    print(f"【预算审核】{reflection}")
    return {"is_budget_ok": is_budget_ok, "conversation_history": state["conversation_history"]}

#重新规划
def re_plan(state: TravelPlanState) -> TravelPlanState:
    """重新规划（预算超支时）"""
    prompt = f"""
    用户去{state['city']}旅行{state['days']}天，预算{state['budget']}元，当前预估{state['total_cost']}元（超支）。
    请优化景点+美食规划，降低成本至预算内，保留核心体验，贴合偏好：{state['user_preference']}。
    格式：
    优化后景点行程：[内容]
    优化后美食规划：[内容]
    优化后总费用：[纯数字]
    """
    response = llm.invoke([HumanMessage(content=prompt)])
    content = response.content

    attraction_plan = content.split("优化后景点行程：")[1].split("优化后美食规划：")[0].strip()
    food_plan = content.split("优化后美食规划：")[1].split("优化后总费用：")[0].strip()
    total_cost_part = content.split("优化后总费用：")[1].strip()

    total_cost = extract_numeric_value(total_cost_part)
    if total_cost is None:
        total_cost = 0.0
        print(f"⚠️ 优化后费用提取失败，默认赋值0元（原始字符串：{total_cost_part}）")

    state["conversation_history"].append(f"重新规划：优化后总费用{total_cost}元")
    return {
        "attraction_plan": attraction_plan,
        "food_plan": food_plan,
        "total_cost": total_cost,
        "is_budget_ok": total_cost <= state["budget"],
        "conversation_history": state["conversation_history"]
    }


#生成最终方案
def generate_final_plan(state: TravelPlanState) -> TravelPlanState:
    """生成最终旅行方案"""
    prompt = f"""
    请整合以下信息，生成一份完整、美观的{state['city']} {state['days']}天旅行方案：
    用户偏好：{state['user_preference']}
    预算：{state['budget']}元（实际预估：{state['total_cost']}元）
    景点行程：{state['attraction_plan']}
    美食规划：{state['food_plan']}
    要求：结构清晰，语言亲切，分模块展示（行程概览、每日安排、美食推荐、费用明细）。
    """
    final_plan = llm.invoke([HumanMessage(content=prompt)]).content
    state["conversation_history"].append("生成最终旅行方案")
    return {"final_plan": final_plan, "conversation_history": state["conversation_history"]}


#分支判断函数
def budget_check_branch(state: TravelPlanState) -> str:
    """预算审核分支判断"""
    return "generate_final_plan" if state["is_budget_ok"] else "re_plan"


#构建LangGraph
def build_travel_graph():
    """构建旅行规划图"""
    ###### 添加代码，画流程图#########
    generate_travel_graphviz()
    #构建graph：构建有状态的图，把TravelPlanState传入
    graph = StateGraph(TravelPlanState)

    #添加节点
    graph.add_node("get_user_preference", get_user_preference)
    graph.add_node("plan_attractions", plan_attractions)
    graph.add_node("plan_food", plan_food)
    graph.add_node("check_budget", check_budget)
    graph.add_node("re_plan", re_plan)
    graph.add_node("generate_final_plan", generate_final_plan)

    #设置入口点和边：连线
    graph.set_entry_point("get_user_preference")
    graph.add_edge("get_user_preference", "plan_attractions")
    graph.add_edge("plan_attractions", "plan_food")
    graph.add_edge("plan_food", "check_budget")
    graph.add_conditional_edges("check_budget", budget_check_branch)
    graph.add_edge("re_plan", "check_budget")
    graph.add_edge("generate_final_plan", END)

    #添加了节点--》节点连线完成--》编译--》构建好了有状态的图
    return graph.compile()


#交互逻辑--》纯python逻辑
def interactive_travel_planner():
    """交互式旅行规划系统"""
    print("=" * 10)
    print("🎫 AI 旅行规划师 - 生成流程图")
    print("=" * 10)

    # 1 初始化状态
    current_state = {
        "city": "",
        "days": 0,
        "budget": 0.0,
        "user_preference": "",
        "attraction_plan": "",
        "food_plan": "",
        "total_cost": 0.0,
        "is_budget_ok": False,
        "final_plan": "",
        "conversation_history": []
    }

    # 2 构建图
    travel_graph = build_travel_graph()

    # 3 交互循环
    while True:
        print("\n📌 请选择操作：")
        print("1. 输入/修改旅行城市")
        print("2. 输入/修改旅行天数")
        print("3. 输入/修改旅行预算")
        print("4. 生成旅行规划（会输出详细日志）")
        print("5. 查看对话记录")
        print("6. 退出系统")

        choice = input("请输入操作编号（1-6）：").strip()

        if choice == "1":
            city = input("请输入旅行城市：").strip()
            if not city:
                print("❌ 城市不能为空！")
                continue
            current_state["city"] = city
            current_state["conversation_history"].append(f"设置城市：{city}")
            print(f"✅ 已设置旅行城市：{city}")

        elif choice == "2":
            days_str = input("请输入旅行天数：").strip()
            days = validate_numeric_input(days_str, "days")
            if days:
                current_state["days"] = days
                current_state["conversation_history"].append(f"设置天数：{days}天")
                print(f"✅ 已设置旅行天数：{days}天")

        elif choice == "3":
            budget_str = input("请输入旅行预算（元）：").strip()
            budget = validate_numeric_input(budget_str, "budget")
            if budget:
                current_state["budget"] = budget
                current_state["conversation_history"].append(f"设置预算：{budget}元")
                print(f"✅ 已设置旅行预算：{budget}元")

        elif choice == "4":
            # 校验基础信息
            if not current_state["city"] or current_state["days"] == 0 or current_state["budget"] == 0.0:
                print("❌ 请先完善城市、天数、预算信息！")
                continue

            print("\n🔄 正在生成旅行规划（控制台会输出详细日志）...")
            # 执行图并获取结果（日志会自动输出）
            result = travel_graph.invoke(current_state)
            current_state = result

            # 展示最终结果
            print("\n" + "=" * 50)
            print("🎯 最终旅行规划方案")
            print("=" * 30)
            print(result["final_plan"])
            print("\n💰 费用明细：")
            print(f"预算：{current_state['budget']} 元 | 实际预估：{result['total_cost']} 元")
            print(f"预算是否达标：{'✅ 是' if result['is_budget_ok'] else '❌ 否'}")

        elif choice == "5":
            print("\n📝 对话记录：")
            if not current_state["conversation_history"]:
                print("暂无对话记录")
            else:
                for i, record in enumerate(current_state["conversation_history"], 1):
                    print(f"{i}. {record}")

        elif choice == "6":
            print("\n👋 感谢使用AI旅行规划师，再见！")
            break

        else:
            print("❌ 输入无效，请选择1-6的操作编号！")



#启动
if __name__ == "__main__":
    interactive_travel_planner()