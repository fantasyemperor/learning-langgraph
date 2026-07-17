# =============================================================
# models/llm.py
# 作用：封装 DeepSeek 大模型客户端。
#       DeepSeek 提供 OpenAI 兼容接口，因此复用 langchain-openai 的
#       ChatOpenAI，只需把 api_key / base_url / model 指向 DeepSeek 即可。
# =============================================================

# 把项目根目录加入模块搜索路径，确保从子目录直接运行本文件时
# 仍能正确导入 config 等顶层模块（脚本运行时的 sys.path[0] 是其所在目录）
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 从 langchain_openai 导入 OpenAI 聊天模型封装
from langchain_openai import ChatOpenAI

# 导入本项目的配置（DeepSeek 的 key、模型名、base_url）
from config import settings


def get_deepseek_llm(temperature: float = 0.0, **kwargs) -> ChatOpenAI:
    """构造一个 DeepSeek 的聊天模型实例。

    Args:
        temperature: 采样温度，越低越确定（0 表示尽量确定）
        **kwargs: 透传给 ChatOpenAI 的其他参数（如 max_tokens 等）
    Returns:
        配置好的 ChatOpenAI 实例（实际指向 DeepSeek）
    """
    # 创建 ChatOpenAI 实例：
    # - model：使用 settings 中配置的模型名
    # - api_key：DeepSeek 的 key
    # - base_url：DeepSeek 的 OpenAI 兼容地址
    # - temperature：采样温度
    llm = ChatOpenAI(
        model=settings.DEEPSEEK_MODEL,          # 例如 "deepseek-v4-pro"
        api_key=settings.DEEPSEEK_API_KEY,      # DeepSeek 密钥
        base_url=settings.DEEPSEEK_BASE_URL,    # DeepSeek 接口地址
        temperature=temperature,                # 采样温度
        **kwargs,                               # 其他可选参数
    )
    # 返回构造好的模型实例
    return llm


# 模块被直接运行时，做一次简单的连通性测试
if __name__ == "__main__":
    # 获取模型实例
    llm = get_deepseek_llm()
    # 发起一次简单提问
    response = llm.invoke("你好，请用一句话介绍你自己。")
    # 打印模型回复内容
    print("模型回复：", response.content)
