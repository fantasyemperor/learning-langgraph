# =============================================================
# features/12_send_fanout.py
# 讲解特性：Send API 动态扇出（Dynamic Fan-out）
#   - 普通边只能连到「固定节点」，而 Send 可以在运行时动态生成
#     多个「同一节点 + 不同输入」的任务，并行分发
#   - 典型场景：把一个大任务拆成 N 个子任务，同时丢给 worker 处理
#   - 关键点：Send 列表必须来自「条件边的路由函数」的返回值，
#     而不是某个节点的返回值（节点返回值会被当作状态更新）
# 运行：python features/12_send_fanout.py
# =============================================================

# 类型提示
from typing import TypedDict, List, Annotated

# operator.add 用作列表归约器：多个 worker 返回的列表会被拼接起来
import operator

# Send 是 LangGraph 提供的「动态发送」对象：把 (节点名, 输入) 打包
from langgraph.types import Send

# 图构建
from langgraph.graph import StateGraph, START, END


# ---- 1. 定义状态 ----
class State(TypedDict):
    """状态：主题列表、子任务结果列表。"""
    topics: List[str]                              # 要并行处理的主题
    # results 用 operator.add 作为归约器：多个 worker 并行写回时会被拼接，而非互相覆盖
    results: Annotated[List[str], operator.add]


# ---- 2. 定义节点 ----
def orchestrator(state: State) -> dict:
    """节点：打印日志（真正的扇出逻辑放在下方的 fanout 路由函数里）。"""
    print(f"[orchestrator] 准备并行处理 {len(state['topics'])} 个主题")
    # 节点正常返回（这里不修改状态）
    return {}


def fanout(state: State) -> List[Send]:
    """条件边路由函数：根据 topics 动态生成多个 Send，把任务扇出给 worker。

    注意：Send 列表从这里（路由函数）返回，LangGraph 会自动并行调用 worker。
    """
    # 为每个主题生成一个 Send：目标节点 "worker"，输入为该主题的字典
    return [Send("worker", {"topic": t}) for t in state["topics"]]


def worker(state: dict) -> dict:
    """节点：处理单个 topic（这里用模拟处理）。"""
    topic = state["topic"]
    print(f"[worker] 正在处理主题：{topic}")
    # 返回该主题的处理结果（因 results 用了 operator.add 归约器，会被拼接进总状态）
    return {"results": [f"已处理《{topic}》"]}


# ---- 3. 构建图 ----
builder = StateGraph(State)
builder.add_node("orchestrator", orchestrator)
builder.add_node("worker", worker)

# 入口到 orchestrator
builder.add_edge(START, "orchestrator")
# orchestrator 之后用条件边，由 fanout 路由函数返回 Send 列表实现动态扇出
builder.add_conditional_edges("orchestrator", fanout)
# 每个 worker 完成后汇聚到 END（LangGraph 会等所有扇出任务结束）
builder.add_edge("worker", END)
graph = builder.compile()


# ---- 4. 运行 ----
if __name__ == "__main__":
    result = graph.invoke({"topics": ["人工智能", "区块链", "量子计算"], "results": []})
    print("\n汇总结果：")
    for r in result["results"]:
        print("  -", r)
