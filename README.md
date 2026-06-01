# Harness 演示代码

这是一组围绕 Agent Harness Engineering 的 Python 演示脚本，用来展示如何用代码层的状态机、校验器、权限边界、人工确认和失败恢复机制约束大模型行为，而不是只依赖 Prompt。

## 项目内容

| 文件 | 说明 |
| --- | --- |
| `demo_harness_minimal.py` | 约 50 行的 Harness 最小闭环示例：状态、工具、模型、校验器、重试和兜底。 |
| `demo_harness.py` | 对比式演示 Harness 如何拦截工具失败，并引导模型切换备用方案。 |
| `demo_naked.py` | 无 Harness 的裸 Agent 示例，用于对比失败路径。 |
| `demo_harness_ep5.py` | 基于真实模型调用的 Harness 编排示例。 |
| `demo_naked_ep5.py` | 基于真实模型调用的裸 Agent 示例。 |
| `demo_episode2.py` | Prompt、Context、Harness 三者分工的演示。 |
| `demo_state_memory.py` | 状态记忆如何帮助模型从错误中恢复。 |
| `demo_fallback_recovery.py` | 结构化输出失败后的兜底恢复演示。 |
| `demo_amnesia_agent.py` | 模拟无状态 Agent 的失忆问题。 |
| `demo_dynamic_skills.py` | 动态 Skill 热插拔：根据阶段限制模型可见工具。 |
| `demo_human_in_the_loop.py` | Human-in-the-Loop 人工确认机制。 |
| `demo_jailbreak_anchor.py` | 面向越狱输入的工具权限边界演示。 |
| `demo_physical_locks.py` | 哈希验签、静态扫描、强类型参数校验等物理防线。 |
| `demo_sandbox_isolation.py` | 沙盒隔离与敏感能力限制演示。 |
| `langgragh项目示例.py` | LangGraph 旅行规划流程示例。 |

## 环境要求

- Python 3.10+
- 可选：Graphviz 系统程序，用于 `langgragh项目示例.py` 生成流程图
- 可选：OpenAI 兼容模型服务，用于真实大模型调用脚本

## 安装依赖

```bash
pip install -r requirements.txt
```

如果只运行 `demo_harness_minimal.py`、`demo_harness.py`、`demo_naked.py` 这类纯模拟脚本，可以不配置模型 API。

## 配置模型 API

需要真实模型调用的脚本会读取 `.env`：

```env
API_KEY=你的 API Key
BASE_URL=https://你的模型服务地址/v1
MODEL_NAME=你的模型名称
```


## 运行示例

```bash
python demo_harness_minimal.py
python demo_harness.py
python demo_dynamic_skills.py
```

Windows PowerShell 下也可以直接运行：

```powershell
python .\demo_harness_minimal.py
```



## 打赏支持

如果这个项目对你有帮助，欢迎随意打赏支持，完全自愿。

![微信打赏二维码](assets/wechat-reward.jpg)

## 说明

这些脚本主要用于学习、录屏和演示 Agent 工程化控制思路。真实生产环境中，请根据业务风险补充更严格的权限隔离、审计日志、异常处理和测试。
