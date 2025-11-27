import os
import sys
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

def get_base_llm(temperature: float = 0.5):
    """
    返回一个基础的、未绑定任何工具的 LLM 对象。
    集中管理 Infly/OpenAI 的连接参数。
    """
    infly_key = os.getenv("INFLY_API_KEY")
    model_name = os.getenv("MODEL_NAME", "gpt-4o")

    if not infly_key:
        print("❌ 错误: 未找到 INFLY_API_KEY")
        sys.exit(1)

    llm = ChatOpenAI(
        model=model_name,
        temperature=temperature,
        base_url="http://openai.infly.tech/v1/",
        api_key="no-modify",
        default_headers={"apikey": infly_key}
    )
    return llm