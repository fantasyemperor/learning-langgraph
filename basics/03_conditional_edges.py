# =============================================================
# basics/03_conditional_edges.py
# 讲解特性：条件边（Conditional Edges）
#   - 用 routing 函数根据当前状态「动态决定」下一步去哪个节点
#   - 这是实现分支、判断、路由的核心机制
# 运行：python basics/03_conditional_edges.py
# =============================================================

# 类型提示
from typing import TypedDict

# LangGraph 图构建相关
from langgraph.graph import StateGraph, START, END


# ---- 1. 定义状态 ----
class State(TypedDict):
    """状态：一个数字，以及判断结果。"""
    number: int       # 待判断的数字
    verdict: str      # 判断结论（偶/奇）


# ---- 2. 定义路由函数（router）----
# 路由函数接收 state，返回一个「节点名」或 END，决定走哪条边
def route_by_parity(state: State) -> str:
    """根据数字是奇数还是偶数，决定下一个节点。

    Args:
        state: 当前状态
    Returns:
        目标节点的名称字符串
    """
    # 取状态里的数字
    n = state["number"]
    # 偶数 -> 去 "even" 节点；奇数 -> 去 "odd" 节点
    if n % 2 == 0:
        return "even"   # 返回偶数处理节点名
    else:
        return "odd"    # 返回奇数处理节点名


# ---- 3. 定义各分支节点 ----
def handle_even(state: State) -> dict:
    """偶数分支：标记 verdict 为 even。"""
    print(f"[handle_even] 数字 {state['number']} 是偶数")
    return {"verdict": "even"}


def handle_odd(state: State) -> dict:
    """奇数分支：标记 verdict 为 odd。"""
    print(f"[handle_odd] 数字 {state['number']} 是奇数")
    return {"verdict": "odd"}


# ---- 4. 构建图 ----
builder = StateGraph(State)
builder.add_node("even", handle_even)   # 偶数节点
builder.add_node("odd", handle_odd)     # 奇数节点

# 入口先连到一个「虚拟」分支点：用条件边根据路由函数分发
builder.add_conditional_edges(
    START,                 # 从 START 出发
    route_by_parity,       # 用这个函数决定走哪条分支
    # 把路由函数返回的字符串映射到具体节点（也可不写，默认就用返回值当节点名）
    {"even": "even", "odd": "odd"},
)

# 两个分支最终都汇聚到 END
builder.add_edge("even", END)
builder.add_edge("odd", END)
graph = builder.compile()


# ---- 5. 运行图 ----
if __name__ == "__main__":
    # 用偶数测试
    print("=== 测试偶数 ===")
    r1 = graph.invoke({"number": 4, "verdict": ""})
    print("结论：", r1["verdict"])

    # 用奇数测试
    print("\n=== 测试奇数 ===")
    r2 = graph.invoke({"number": 7, "verdict": ""})
    print("结论：", r2["verdict"])
