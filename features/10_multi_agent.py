# =============================================================
# features/10_multi_agent.py
# 讲解特性：多智能体编排（Multi-Agent: Supervisor 模式）
#   - 一个「主管（supervisor）」根据任务决定交给哪个「worker」处理
#   - 各 worker 用预置 ReAct 智能体实现，各自擅长不同领域
#   - 主管通过条件边在 worker 间路由，最后可汇总/结束
# 运行：python features/10_multi_agent.py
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
from typing import Annotated, TypedDict, Literal

# 消息类型（来自 langchain_core）与归约器（来自 langgraph.graph）
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.graph import add_messages

# 工具装饰器
from langchain_core.tools import tool

# 预置 ReAct 智能体（每个 worker 用一个）。
# 注：LangGraph V1.0 起 create_react_agent 在 langgraph.prebuilt 中已标记弃用，
# 未来可改用 `from langchain.agents import create_agent`（需安装 langchain 包）。
from langgraph.prebuilt import create_react_agent

# 图构建
from langgraph.graph import StateGraph, START, END

# 本项目 DeepSeek 模型
from models.llm import get_deepseek_llm


# ---- 1. 两个 worker 各自专属的工具 ----
@tool
def math_tool(expression: str) -> str:
    """安全地计算简单数学表达式（仅演示用 eval，真实场景需加沙箱）。

    Args:
        expression: 如 "3 * (4 + 5)"
    Returns:
        计算结果字符串
    """
    try:
        # 用 eval 计算（演示性质，注意安全风险）
        return str(eval(expression, {"__builtins__": {}}, {}))
    except Exception as e:  # 出错时返回错误信息
        return f"计算出错: {e}"


@tool
def joke_tool(topic: str) -> str:
    """返回一个关于某主题的简单笑话（模拟，纯 ASCII 以避免控制台编码问题）。"""
    return f"关于{topic}的笑话：为什么程序员总分不清万圣节和圣诞节？因为 Oct 31 == Dec 25。"


# ---- 2. 构建两个 worker 智能体 ----
math_agent = create_react_agent(get_deepseek_llm(), [math_tool])   # 数学 worker
joke_agent = create_react_agent(get_deepseek_llm(), [joke_tool])   # 笑话 worker


# ---- 3. 定义共享状态 ----
class State(TypedDict):
    """状态：对话消息 + 当前应该由谁处理。"""
    messages: Annotated[list, add_messages]
    next: str   # 下一个处理者：math / joke / FINISH


# ---- 4. supervisor 节点：决定下一个 worker ----
def supervisor(state: State) -> dict:
    """主管节点：根据最近的用户需求，决定派给 math、joke 还是结束。"""
    # 取最近一条消息
    last_msg = state["messages"][-1] if state["messages"] else None
    print(f"[supervisor] 最近消息类型：{type(last_msg).__name__}")

    # 关键防环：如果最近一条是 worker 产出的 AI 消息，说明已给出答案，直接结束；
    # 否则（人类新需求）才进行路由。否则会陷入「答案仍含关键词 -> 再次派发」的死循环。
    if isinstance(last_msg, AIMessage):
        print("[supervisor] 已有答案，路由到：FINISH")
        return {"next": "FINISH"}

    # 取最近一条人类消息的内容作为判断依据
    last = last_msg.content if last_msg else ""
    print(f"[supervisor] 收到需求：{last}")

    # 用关键词判断（真实场景可用 LLM 做分类路由）
    if any(k in last for k in ["算", "计算", "加", "乘", "等于", "*", "+"]):
        nxt = "math"      # 含数学相关词 -> 数学 worker
    elif "笑话" in last:
        nxt = "joke"      # 含笑话 -> 笑话 worker
    else:
        nxt = "FINISH"    # 否则结束
    print(f"[supervisor] 路由到：{nxt}")
    return {"next": nxt}


# ---- 5. worker 包装节点：把子 agent 当作节点调用 ----
def call_math(state: State) -> dict:
    """节点：调用数学 worker 智能体。"""
    # 把当前消息传给 math_agent 并得到结果
    res = math_agent.invoke({"messages": state["messages"]})
    # 取子 agent 最后一条 AI 消息追加回主状态
    return {"messages": [res["messages"][-1]]}


def call_joke(state: State) -> dict:
    """节点：调用笑话 worker 智能体。"""
    res = joke_agent.invoke({"messages": state["messages"]})
    return {"messages": [res["messages"][-1]]}


# ---- 6. 构建图 ----
builder = StateGraph(State)
builder.add_node("supervisor", supervisor)
builder.add_node("math", call_math)
builder.add_node("joke", call_joke)

# 入口到 supervisor
builder.add_edge(START, "supervisor")

# supervisor 之后用条件边按 next 字段路由
builder.add_conditional_edges(
    "supervisor",
    # 路由函数：直接读 state["next"] 决定去哪
    lambda s: s["next"],
    {"math": "math", "joke": "joke", "FINISH": END},
)

# 每个 worker 完成后回到 supervisor 再判断（形成编排循环）
builder.add_edge("math", "supervisor")
builder.add_edge("joke", "supervisor")
graph = builder.compile()


# ---- 7. 运行 ----
if __name__ == "__main__":
    # 数学任务
    print("=== 任务1：数学 ===")
    r1 = graph.invoke({"messages": [HumanMessage(content="帮我算一下 3*(4+5) 等于多少")], "next": ""})
    print("最终回复：", r1["messages"][-1].content)

    # 笑话任务
    print("\n=== 任务2：笑话 ===")
    r2 = graph.invoke({"messages": [HumanMessage(content="给我讲个程序员笑话")], "next": ""})
    print("最终回复：", r2["messages"][-1].content)
