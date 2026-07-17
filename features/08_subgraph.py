# =============================================================
# features/08_subgraph.py
# 讲解特性：子图（Subgraph）
#   - 把一个完整的图「打包」成单个节点，嵌入到更大的父图中
#   - 好处：复用复杂子流程、隐藏内部细节、独立测试
# 运行：python features/08_subgraph.py
# =============================================================

# 类型提示
from typing import TypedDict

# 图构建
from langgraph.graph import StateGraph, START, END


# ---- 1. 定义状态 ----
# 父图与子图共享同一套状态字段（子图读写父图状态）
class State(TypedDict):
    """状态：文本 + 内部计数。"""
    text: str   # 文本
    n: int      # 计数


# ---- 2. 构建子图（一段「加工」流程）----
def sub_a(state: State) -> dict:
    """子图节点 A：给文本加前缀。"""
    print("[sub_a] 子图处理：加前缀")
    return {"text": "【已处理】" + state["text"], "n": state["n"] + 1}


def sub_b(state: State) -> dict:
    """子图节点 B：再追加后缀。"""
    print("[sub_b] 子图处理：加后缀")
    return {"text": state["text"] + "（完成）", "n": state["n"] + 1}


# 子图构建器
sub_builder = StateGraph(State)
sub_builder.add_node("a", sub_a)
sub_builder.add_node("b", sub_b)
sub_builder.add_edge(START, "a")
sub_builder.add_edge("a", "b")
sub_builder.add_edge("b", END)
# 编译出子图（它本身是一个可独立运行/也可被嵌入的图）
subgraph = sub_builder.compile()


# ---- 3. 构建父图，并把子图作为单个节点嵌入 ----
def parent_start(state: State) -> dict:
    """父图起点节点：打印原始输入。"""
    print(f"[parent_start] 收到原始文本：{state['text']}")
    return {}


builder = StateGraph(State)
builder.add_node("parent_start", parent_start)
# 关键：把编译好的子图整体作为一个节点加入（子图内部步骤对父图透明）
builder.add_node("sub_pipeline", subgraph)
builder.add_edge(START, "parent_start")
builder.add_edge("parent_start", "sub_pipeline")
builder.add_edge("sub_pipeline", END)
graph = builder.compile()


# ---- 4. 运行 ----
if __name__ == "__main__":
    result = graph.invoke({"text": "原始内容", "n": 0})
    print("\n最终结果：", result)
