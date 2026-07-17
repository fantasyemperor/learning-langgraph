# =============================================================
# basics/01_state_graph.py
# 讲解特性：最基础的 StateGraph（状态图）
#   - 用 TypedDict 定义图的「状态（State）」
#   - 用节点（node）处理状态，用边（edge）连接节点
#   - START / END 是 LangGraph 内置的特殊端点
# 运行：python basics/01_state_graph.py
# =============================================================

# 把项目根目录加入模块搜索路径，保证从子目录直接运行也能导入 models 等模块
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 导入类型提示工具（用于定义状态结构）
from typing import TypedDict

# START 表示图的入口，END 表示图的出口（终点）
from langgraph.graph import StateGraph, START, END

# 导入本项目的 DeepSeek 模型
from models.llm import get_deepseek_llm


# ---- 1. 定义状态（State）----
# TypedDict 用来声明图在整个运行过程中共享的「状态」形状。
# 这里状态只有一个字段：count（一个整数计数器）。
class State(TypedDict):
    """图的共享状态：只有一个累加计数器。"""
    count: int  # 记录当前计数


# ---- 2. 定义节点（node）----
# 节点就是普通的 Python 函数，接收当前 state，返回要「更新」的状态片段。
def increment(state: State) -> dict:
    """节点：把计数器 +1。

    Args:
        state: 当前图状态
    Returns:
        一个字典，表示要合并回状态的增量（这里把 count 加 1）
    """
    # 读取当前计数
    current = state["count"]
    # 打印以便观察
    print(f"[increment] 当前 count={current}，准备 +1")
    # 返回要更新的值（LangGraph 会把它合并进总状态）
    return {"count": current + 1}


def finish(state: State) -> dict:
    """节点：打印最终结果。

    Args:
        state: 当前图状态
    Returns:
        空字典（本节点不修改状态）
    """
    # 打印最终计数
    print(f"[finish] 最终 count={state['count']}")
    # 返回空字典表示不修改状态
    return {}


# ---- 3. 构建图 ----
# 创建状态图构建器，并指定状态类型
builder = StateGraph(State)

# 向图中注册两个节点，分别起名 "inc" 和 "fin"
builder.add_node("inc", increment)   # 注册 increment 节点
builder.add_node("fin", finish)      # 注册 finish 节点

# 设置入口边：从 START 直接连到 "inc" 节点
builder.add_edge(START, "inc")
# 顺序边："inc" 完成后连到 "fin"
builder.add_edge("inc", "fin")
# 出口边："fin" 完成后连到 END（图结束）
builder.add_edge("fin", END)

# 编译图，得到可执行的 graph 对象（编译后才能 invoke/stream）
graph = builder.compile()


# ---- 4. 运行图 ----
if __name__ == "__main__":
    # 准备初始状态
    initial_state = {"count": 0}
    # 调用图：传入初始状态，得到最终状态
    result = graph.invoke(initial_state)
    # 打印最终返回的状态
    print("返回的最终状态：", result)
