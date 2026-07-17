# =============================================================
# features/07_time_travel.py
# 讲解特性：时间旅行（Time Travel / Replay）
#   - 因为检查点保存了每一步的状态，可以「回到过去某个检查点」重新执行
#   - get_state_history(config) 查看历史快照（含每个快照的 config）
#   - update_state(历史config, 新值) 修改某个历史节点状态，再 invoke 重放（分支）
# 运行：python features/07_time_travel.py
# =============================================================

# 类型提示
from typing import TypedDict

# 图构建
from langgraph.graph import StateGraph, START, END

# 内存检查点
from langgraph.checkpoint.memory import MemorySaver


# ---- 1. 定义状态 ----
class State(TypedDict):
    """状态：一个数值及其翻倍过程。"""
    value: int   # 当前数值


# ---- 2. 定义节点：翻倍 ----
def double(state: State) -> dict:
    """节点：把 value 翻倍。"""
    nxt = state["value"] * 2
    print(f"[double] {state['value']} -> {nxt}")
    return {"value": nxt}


# ---- 3. 构建图 ----
builder = StateGraph(State)
builder.add_node("double", double)
builder.add_edge(START, "double")
builder.add_edge("double", END)
graph = builder.compile(checkpointer=MemorySaver())


# ---- 4. 运行 + 时间旅行 ----
if __name__ == "__main__":
    config = {"configurable": {"thread_id": "tt-1"}}

    # 先连续跑三步（1 -> 2 -> 4 -> 8），产生多个检查点
    print("=== 正常执行三步 ===")
    graph.invoke({"value": 1}, config)
    graph.invoke(None, config)
    graph.invoke(None, config)

    # 查看历史快照（从新到旧）
    print("\n=== 历史检查点（新->旧）===")
    history = list(graph.get_state_history(config))
    for i, snap in enumerate(history):
        # 打印每一步的状态、所处节点、以及该快照专属的 config（含 checkpoint id）
        print(f"  快照{i}: value={snap.values}  next={snap.next}")

    # 时间旅行：找到「double 还没执行」的那条历史快照（next 含 'double'），
    # 把它的起始值改成 100 后再从那里重放，预期翻倍为 200
    print("\n=== 回到 double 未执行的检查点，改成 100 后重新分支重放 ===")
    target = next(s for s in history if "double" in s.next)
    # update_state：用该历史快照专属的 config 定位，并把 value 覆盖为 100。
    # 改写后会生成一个新的「分支检查点」，成为该线程当前的最新状态。
    graph.update_state(target.config, {"value": 100})
    # 读取当前（最新）检查点的 config，从被改写的分支处继续
    current = graph.get_state(config)
    # 从该分支恢复执行：double 会从 value=100 继续往后跑（翻倍 -> 200）
    r = graph.invoke(None, current.config)
    print("分支重放结果：", r)
