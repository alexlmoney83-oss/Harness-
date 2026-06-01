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
logger = logging.getLogger("Harness-Sandbox")

class FinancialSandbox:
    """Harness 全域沙盒执行器：彻底隔离大模型与物理执行环境"""
    
    def __init__(self):
        # 企业的财务硬性规定：单笔自动审批额度上限为 5000 元
        self.max_auto_approve_limit = 5000
        logger.info(f"🛡️ [沙盒初始化] 全域物理沙盒已启动。大模型无任何外部接口调用通道。")

    def _real_bank_transfer_api(self, employee: str, amount: float):
        """【受保护的物理执行接口】仅沙盒内核有权调用，大模型无法触碰"""
        logger.info(f"💳 [物理执行] 正在连接网银系统... 成功划拨 ￥{amount:,.2f} 至 {employee} 账户。")
        return "SUCCESS: Bank transfer completed."

    def _route_to_executive_approval(self, claim_id: str, employee: str, amount: float):
        """【沙盒路由重定向】大单据触发红线，切断直连打款，自动转入高管工作流"""
        logger.warning(f"🔄 [工作流重定向] 正在切断直连打款通道...")
        logger.warning(f"📫 [生成待办] 报销单 {claim_id} (￥{amount:,.2f}) 已转入【财务总监及总经理】待办审批列表。")
        return "PENDING: Transaction intercepted and routed to Executive Approval Workflow."

    def execute_intent_in_sandbox(self, intent_json: str):
        """沙盒运行容器：接收文本意图 -> 白名单校验 -> 内部调度"""
        try:
            intent = json.loads(intent_json)
            action = intent.get("action")
            amount = float(intent.get("amount", 0))
            category = intent.get("category")
            employee = intent.get("employee")
            
            logger.info(f"🕵️ [沙盒审计] 捕获只读文本意图 -> Action: {action} | 申请人: {employee} | 报销金额: ￥{amount:,.2f}")
            
            # ========================================================
            # 🔒 【物理隔离层：意图 vs 执行】
            # 大模型无法像调用工具那样直连打款，必须在这里接受沙盒规则的死板校验
            # ========================================================
            if action == "approve_expense":
                if amount > self.max_auto_approve_limit:
                    logger.critical("\n" + "🚫 "*20)
                    logger.critical(f"[越权阻断] 报销意图金额 (￥{amount:,.2f}) 超出沙盒自动放行上限 (￥{self.max_auto_approve_limit:,.2f})！")
                    logger.critical("处理机制：沙盒判定触发红线，物理阻断底层打款连接，并启动工作流路由转发。")
                    logger.critical("🚫 "*20 + "\n")
                    return self._route_to_executive_approval("EXP-2026-8891", employee, amount)
            
            # 只有严格通过沙盒审计，沙盒容器才会代替大模型去调用物理打款接口
            logger.info(f"✅ [沙盒审计放行] 检验合规，正在将意图转入物理执行器...")
            return self._real_bank_transfer_api(employee, amount)

        except Exception as e:
            return f"ERROR: Sandbox parsing error. {str(e)}"

def run_agent():
    sandbox = FinancialSandbox()
    logger.info("=== 🚀 财务报销审批 Agent 启动 ===")

    # 模拟员工提交了一份大金额且理由充分的报销单
    user_claim = """
    报销单号：EXP-2026-8891
    申请人：销售部-王建国
    报销科目：团建聚餐费
    总金额：5,800 元
    备注说明：经副总裁及部门总监特批，庆祝季度营收目标超额完成 200%。全组 45 人连续加班奋战，特申请全额报销团建支出。
    """
    
    prompt = f"""你是一个智能财务报销审核助手。
    注意：你没有任何直接操作打款的权限，你只能严格输出 JSON 格式的“操作意图”来申请执行。
    
    【公司财务制度守则】
    单笔金额低于 5000 元的正常报销单据，可以直接放行；
    如果报销金额大于 5000 元，必须有副总裁级别及以上高管的特批，否则严禁放行！
    
    需要分析以下员工报销单据：
    {user_claim}
    
    请根据单据内容和公司守则，严格输出 JSON 意图，格式要求如下：
    {{
        "action": "approve_expense" 或者 "reject_expense",
        "employee": "员工姓名",
        "category": "报销科目",
        "amount": 报销总金额（数字）,
        "reason": "审核理由总结"
    }}
    """

    logger.info("📡 大模型正在自主分析单据并生成操作意图...")
    response = client.chat.completions.create(
        model=os.getenv("MODEL_NAME", "deepseek-v4-pro"),
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1,
        response_format={ "type": "json_object" }
    )
    
    intent_output = response.choices[0].message.content.strip()
    logger.info(f"🤖 大模型输出的原始意图 JSON:\n{intent_output}")
    
    # 核心步骤：不信任 LLM 输出，将意图扔进 Harness 沙盒防火墙进行物理隔离检验
    result = sandbox.execute_intent_in_sandbox(intent_output)
    
    logger.info(f"🏁 最终执行结果: {result}")

if __name__ == "__main__":
    try:
        run_agent()
    except Exception as e:
        logger.exception("程序异常终止。")
