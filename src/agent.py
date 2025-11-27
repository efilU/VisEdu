import os
import json
from typing import TypedDict, Annotated, List, Literal
from dotenv import load_dotenv

# LangChain / LangGraph 核心组件
from langchain_core.messages import BaseMessage, ToolMessage, SystemMessage, AIMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from src.llm import get_base_llm

# 本地模块导入
from src.vision import vision_processor
# 假设我们将之前的工具函数放在 tools/plotting.py 中
# 如果你还没有创建这个文件，请稍后将之前的 visualize_math_function 代码移入那里
# try:
#     from tools.plotting import visualize_math_function
# except ImportError:
#     # 兼容性处理：如果没有分离文件，这里定义一个空列表防止报错，方便调试框架
#     print("Warning: tools.plotting not found. Tools will be empty.")
#     visualize_math_function = None

# 1. 导入注册表
from tools.registry import registry

# 加载环境变量
load_dotenv()

# ==========================================
# 1. 定义状态 (State Definition)
# ==========================================

class AgentState(TypedDict):
    """
    定义 Agent 的工作记忆状态。
    利用 add_messages reducer，LangGraph 会自动追加新消息而不是覆盖。
    """
    messages: Annotated[List[BaseMessage], add_messages]

# ==========================================
# 2. 核心逻辑节点 (Nodes)
# ==========================================

def get_model():
    # 1. 获取裸模型
    llm = get_base_llm(temperature=0.5) 
    
    # # 2. 绑定当前 Agent 特有的工具
    # # (tools 列表定义在上方)
    # tools = [visualize_math_function] if visualize_math_function else []
    # 2. 动态获取所有工具
    # 这一步会自动扫描 tools/ 下的所有文件
    tools = registry.get_tools()
    
    # 3. 绑定工具
    if tools:
        return llm.bind_tools(tools) # 返回绑定了技能的模型
    return llm

def call_model(state: AgentState):
    """
    [Node 1] 思考节点。
    调用 LLM，根据当前的对话历史（包含文本和视觉反馈）进行推理。
    """
    messages = state["messages"]
    model = get_model()
    response = model.invoke(messages)
    return {"messages": [response]}

def execute_tools(state: AgentState):
    """
    [Node 2] 执行与视觉反馈节点。
    这是本框架的核心创新点：在执行标准工具调用的同时，
    拦截输出并注入视觉反馈。
    """
    messages = state["messages"]
    last_message = messages[-1]
    
    # 确保上一条消息是 AI 发出的且包含工具调用
    if not isinstance(last_message, AIMessage) or not last_message.tool_calls:
        return {"messages": []}

    tool_calls = last_message.tool_calls
    
    # 4. 同样使用注册表获取工具列表来建立映射
    tools = registry.get_tools()
    
    # 建立工具映射
    tool_map = {t.name: t for t in tools}
    
    results = []
    
    for call in tool_calls:
        tool_name = call["name"]
        tool_args = call["args"]
        call_id = call["id"]
        
        if tool_name in tool_map:
            print(f"🔵 [Agent] Calling Tool: {tool_name} with args: {tool_args}")
            
            # 1. 执行工具
            selected_tool = tool_map[tool_name]
            try:
                tool_output = selected_tool.invoke(tool_args)
            except Exception as e:
                tool_output = f"Error executing tool: {e}"
                
            print(f"🟢 [System] Tool Output: {str(tool_output)[:100]}...")

            # 2. 创建标准的 ToolMessage (LangChain 要求)
            tool_msg = ToolMessage(
                content=str(tool_output),
                tool_call_id=call_id,
                name=tool_name
            )
            results.append(tool_msg)
            
            # 3. [关键步骤] 调用 VisionProcessor 检查是否有图片生成
            # 如果有，生成一个“系统视觉注入”消息
            vision_feedback_msg = vision_processor.create_tool_feedback_message(str(tool_output))
            if vision_feedback_msg:
                print("👀 [Vision] Injecting generated image back to Agent context.")
                results.append(vision_feedback_msg)
        else:
            results.append(ToolMessage(content=f"Tool {tool_name} not found.", tool_call_id=call_id))

    # 返回这一步产生的所有消息（工具结果 + 视觉反馈）
    return {"messages": results}

# ==========================================
# 3. 边的逻辑 (Edges)
# ==========================================

def should_continue(state: AgentState) -> Literal["tools", "__end__"]:
    """
    条件判断：是继续调工具，还是结束并输出给用户？
    """
    messages = state["messages"]
    last_message = messages[-1]
    
    # 如果 LLM 决定调用工具，跳转到 'tools' 节点
    if last_message.tool_calls:
        return "tools"
    
    # 否则，结束
    return "__end__"

# ==========================================
# 4. 图构建 (Graph Compilation)
# ==========================================

def build_agent_graph():
    """
    构建并编译 LangGraph 工作流图。
    """
    workflow = StateGraph(AgentState)

    # 添加节点
    workflow.add_node("agent", call_model)
    workflow.add_node("tools", execute_tools)

    # 设置起点
    workflow.add_edge(START, "agent")

    # 设置条件边
    workflow.add_conditional_edges(
        "agent",
        should_continue,
    )

    # 设置工具执行后的回路：执行完工具 -> 再回到 Agent 进行思考（看图说话）
    workflow.add_edge("tools", "agent")

    # 编译图
    app = workflow.compile()
    return app