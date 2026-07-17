# =============================================================
# basics/04_cycles.py
# 讲解特性：循环图（Cycles / Loops）
#   - LangGraph 允许节点之间形成「环」，实现反复迭代（如反复改写、反复尝试）
#   - 配合条件边，可在满足条件时跳出循环（连到 END）
# 运行：python basics/04_cycles.py
# =============================================================

# 类型提示
from typing import TypedDict, Annotated

# 消息归约器（从 langgraph.graph 导入）+ 消息类型（AI 消息）
from langgraph.graph import add_messages
from langchain_core.messages import AIMessage

# 图构建
from langgraph.graph import StateGraph, START, END


# ---- 1. 定义状态 ----
class State(TypedDict):
    """状态：对话消息 + 当前迭代轮次。"""
    messages: Annotated[list, add_messages]  # 消息列表（追加）
    rounds: int                               # 已经迭代的轮次


# ---- 2. 定义节点 ----
def agent_step(state: State) -> dict:
    """节点：模拟一次 agent 思考，并把轮次 +1。"""
    # 计算下一轮次
    nxt = state["rounds"] + 1
    # 打印当前轮次
    print(f"[agent_step] 第 {nxt} 轮思考中……")
    # 追加一条 AI 消息并返回轮次更新
    return {
        "messages": [AIMessage(content=f"第 {nxt} 轮：我还在努力分析")],
        "rounds": nxt,
    }


def should_continue(state: State) -> str:
    """路由函数：轮次达到上限就结束，否则继续循环。"""
    # 如果已经迭代 3 轮，则结束
    if state["rounds"] >= 3:
        return "end"
    # 否则回到 agent_step 继续循环
    return "loop"


# ---- 3. 构建带环的图 ----
builder = StateGraph(State)
builder.add_node("agent", agent_step)   # 注册 agent 节点

# 从 START 进入 agent
builder.add_edge(START, "agent")

# 从 agent 出发用条件边：根据 should_continue 决定是循环还是结束
builder.add_conditional_edges(
    "agent",                  # 起点：agent 节点
    should_continue,          # 路由函数
    {"loop": "agent", "end": END},  # "loop" 回到自己形成环；"end" 退出
)
graph = builder.compile()


# ---- 4. 运行图 ----
if __name__ == "__main__":
    # 初始：空消息 + 0 轮
    result = graph.invoke({"messages": [], "rounds": 0})
    # 打印最终轮次与消息数
    print("\n最终轮次：", result["rounds"])
    print("最终消息数：", len(result["messages"]))
