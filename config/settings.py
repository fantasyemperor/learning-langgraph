# =============================================================
# config/settings.py
# 作用：集中加载 .env 里的密钥与配置，供所有示例文件统一引用。
#       这样业务代码里不会散落硬编码的 key，也方便整体调整。
# =============================================================

# 导入 dotenv 用于把 .env 文件中的变量加载进环境变量
from dotenv import load_dotenv

# os 模块用于读取环境变量
import os

# 在导入本模块时就把 .env 加载到环境中（只加载一次，重复调用安全）
load_dotenv()


def _get_env(key: str, default: str = "") -> str:
    """从环境变量中读取配置项的小工具函数。

    Args:
        key: 环境变量的名称
        default: 取不到时返回的默认值
    Returns:
        读取到的字符串值（去掉首尾空白）
    """
    # os.getenv 读取环境变量；取不到时使用默认值
    return os.getenv(key, default).strip()


# ---- LangSmith 配置 ----
# LangSmith API Key，用于向 LangSmith 平台上报运行链路
LANGSMITH_API_KEY = _get_env("LANGSMITH_API_KEY")

# 是否开启链路追踪（"true" 才生效）
LANGCHAIN_TRACING_V2 = _get_env("LANGCHAIN_TRACING_V2", "true")

# LangSmith 项目名称
LANGCHAIN_PROJECT = _get_env("LANGCHAIN_PROJECT", "langgraph-learning")

# LangSmith 上报端点
LANGCHAIN_ENDPOINT = _get_env("LANGCHAIN_ENDPOINT", "https://api.smith.langchain.com")


# ---- DeepSeek 配置 ----
# DeepSeek API Key
DEEPSEEK_API_KEY = _get_env("DEEPSEEK_API_KEY")

# 模型名称
DEEPSEEK_MODEL = _get_env("DEEPSEEK_MODEL", "deepseek-v4-pro")

# DeepSeek 的 OpenAI 兼容接口地址
DEEPSEEK_BASE_URL = _get_env("DEEPSEEK_BASE_URL", "https://api.deepseek.com")


# 把 LangSmith 相关环境变量显式同步到 os.environ，
# 确保 langsmith / langchain 在运行时能读取到（部分环境需显式设置）
os.environ["LANGSMITH_API_KEY"] = LANGSMITH_API_KEY
os.environ["LANGCHAIN_TRACING_V2"] = LANGCHAIN_TRACING_V2
os.environ["LANGCHAIN_PROJECT"] = LANGCHAIN_PROJECT
os.environ["LANGCHAIN_ENDPOINT"] = LANGCHAIN_ENDPOINT


# 一个统一的「运行时配置」字典，可作为 LangGraph 的 config["configurable"] 使用
def make_runtime_config(thread_id: str = "default-thread") -> dict:
    """生成 LangGraph 运行所需的 config 字典。

    LangGraph 用 config 来携带线程 ID（用于持久化/记忆隔离）等信息。

    Args:
        thread_id: 线程标识，相同 thread_id 共享同一份记忆/检查点
    Returns:
        形如 {"configurable": {"thread_id": "..."}} 的字典
    """
    # 返回一个嵌套字典，configurable 里放可调参数
    return {"configurable": {"thread_id": thread_id}}
