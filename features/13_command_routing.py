# =============================================================
# features/13_command_routing.py
# 讲解特性：Command 动态路由 + 状态更新
#   - 节点除了返回普通字典，还可以返回 Command(goto=..., update=...)
#   - goto 直接指定下一个节点（无需额外的路由函数）
#   - update 显式给出要合并进状态的值
#   - 这让「节点内部」就能完成条件判断与跳转，代码更紧凑
# 运行：python features/13_command_routing.py
# =============================================================

# 类型提示
from typing import TypedDict

# Command 用于在节点返回值里携带「跳转指令 + 状态更新」
from langgraph.types import Command

# 图构建
from langgraph.graph import StateGraph, START, END


# ---- 1. 定义状态 ----
class State(TypedDict):
    """状态：分数与等级。"""
    score: int     # 分数
    level: str     # 等级（初始为空）


# ---- 2. 定义节点（返回 Command）----
def evaluate(state: State) -> Command:
    """节点：根据分数直接决定去哪个节点，并写入 level。"""
    score = state["score"]
    if score >= 60:
        # 及格：跳到 "pass" 节点，并把 level 更新为 "PASS"
        return Command(goto="pass", update={"level": "PASS"})
    else:
        # 不及格：跳到 "fail" 节点，level 更新为 "FAIL"
        return Command(goto="fail", update={"level": "FAIL"})


def pass_node(state: State) -> dict:
    """及格处理节点。"""
    print(f"[pass_node] 分数 {state['score']} 及格，等级 {state['level']}")
    return {}


def fail_node(state: State) -> dict:
    """不及格处理节点。"""
    print(f"[fail_node] 分数 {state['score']} 不及格，等级 {state['level']}")
    return {}


# ---- 3. 构建图 ----
builder = StateGraph(State)
builder.add_node("evaluate", evaluate)
builder.add_node("pass", pass_node)
builder.add_node("fail", fail_node)
builder.add_edge(START, "evaluate")
# evaluate 通过 Command(goto=...) 自己决定去 pass 还是 fail
builder.add_edge("pass", END)
builder.add_edge("fail", END)
graph = builder.compile()


# ---- 4. 运行 ----
if __name__ == "__main__":
    print("=== 及格案例 ===")
    graph.invoke({"score": 85, "level": ""})
    print("\n=== 不及格案例 ===")
    graph.invoke({"score": 42, "level": ""})
