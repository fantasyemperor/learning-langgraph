# =============================================================
# features/09_tools_react.py
# 讲解特性：工具调用（Tools）+ 预置 ReAct 智能体
#   - 用 @tool 装饰器把普通函数声明为「工具」
#   - ToolNode 负责执行模型决定调用的工具
#   - create_react_agent 是 LangGraph 预置的「推理-行动」循环智能体，
#     内部自动完成：模型思考 -> 调用工具 -> 观察结果 -> 再思考 的循环
# 运行：python features/09_tools_react.py
# =============================================================

# 把项目根目录加入模块搜索路径，保证从子目录直接运行也能导入 models 等模块
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 解决 Windows 控制台默认 GBK 编码无法打印 emoji/特殊符号的问题：把标准输出改为 UTF-8
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

# 类型提示
from typing import Annotated

# tool 装饰器：把一个函数变成 LangChain 工具
from langchain_core.tools import tool

# 预置 ReAct 智能体（开箱即用的 agent 图）。
# 注意：LangGraph V1.0 起该函数在 langgraph.prebuilt 中已标记弃用，
# 未来版本建议改用 `from langchain.agents import create_agent`（需安装 langchain 包）；
# 当前版本仍可正常使用，故本项目沿用此导入。
from langgraph.prebuilt import create_react_agent

# 导入本项目的 DeepSeek 模型
from models.llm import get_deepseek_llm


# ---- 1. 定义一个工具 ----
@tool
def get_weather(city: str) -> str:
    """查询指定城市的天气（这里用模拟数据演示）。

    Args:
        city: 城市名称，例如 "北京"
    Returns:
        一段天气描述文本
    """
    # 模拟天气数据（真实场景可在此调用天气 API）
    return f"{city} 今天晴，气温 25 摄氏度，适合外出。"


# ---- 2. 构造 ReAct 智能体 ----
# 准备工具列表
tools = [get_weather]

# 创建智能体：
# - model：底层的 LLM（DeepSeek）
# - tools：可调用工具集合
# create_react_agent 内部会自动构建「思考-调工具-观察」循环图
agent = create_react_agent(get_deepseek_llm(), tools)


# ---- 3. 运行智能体 ----
if __name__ == "__main__":
    # 用人类消息发起提问（要求模型自己决定要不要调用天气工具）
    messages = [{"role": "user", "content": "请告诉我北京的天气怎么样？"}]
    # 调用智能体
    result = agent.invoke({"messages": messages})

    # 打印完整消息链，可看到：人类提问 -> AI 调用工具 -> 工具结果 -> AI 总结
    print("=== 对话轨迹 ===")
    for m in result["messages"]:
        # 对每条消息打印角色与内容
        role = type(m).__name__
        # 工具调用类消息单独标注
        print(f"[{role}] {m.content}")
