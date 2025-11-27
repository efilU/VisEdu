import os
import sys
import warnings

# === 屏蔽 LangGraph/LangChain 的版本警告，保持界面整洁 ===
warnings.filterwarnings("ignore")

from dotenv import load_dotenv
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage

# === 引入 CLI 交互库 (解决中文输入问题) ===
from prompt_toolkit import PromptSession
from prompt_toolkit.styles import Style
from prompt_toolkit.formatted_text import HTML

# === 引入我们构建的模块 ===
from src.agent import build_agent_graph
from src.vision import vision_processor

# 加载环境变量
load_dotenv()

# ==========================================
# 配置与初始化
# ==========================================

# 定义界面样式 (青色提示符，看起来更专业)
style = Style.from_dict({
    'prompt': 'ansicyan bold',
    'info': '#888888',
})

# 系统提示词 (System Prompt)
# 明确定义 Agent 的角色、能力和视觉反思机制
SYS_PROMPT = (
    "你是一个 Edu-Vis 智能助教，致力于解决教育中的'模态鸿沟'。"
    "你的核心能力是：通过调用可视化工具，将抽象概念具象化。"
    "\n"
    "工作原则："
    "1. **优先画图**：当解释数学、几何或数据趋势时，必须调用 `visualize_math_function`。"
    "2. **视觉反思**：你会'看见'自己生成的图片（系统会自动注入）。请务必结合图片内容（如交点坐标、曲线走势）进行讲解，不要空谈。"
    "3. **多模态理解**：如果用户上传了图片路径，请读取并分析图片内容来辅助回答。"
)

def main():
    # 1. 检查环境变量
    if not os.getenv("INFLY_API_KEY"):
        print("❌ 错误: 未找到 INFLY_API_KEY。请检查 .env 文件。")
        return

    print("\n========== Edu-Vis Agent (v1.0 Engineering Framework) ==========")
    print("功能支持：")
    print("  1. 🖼️  自动检测输入图片路径 (支持拖拽)")
    print("  2. 🎨 自动绘图并回看 (Visual Feedback Loop)")
    print("  3. 🚀 Cursor 自动弹窗预览")
    print("----------------------------------------------------------------")
    print("提示：输入 'exit', 'quit', 'q' 退出；输入 'reset' 清空历史。")
    print("----------------------------------------------------------------\n")

    # 2. 初始化 Agent 图
    print("⚙️  正在初始化 Agent Graph...")
    try:
        agent = build_agent_graph()
    except Exception as e:
        print(f"❌ Agent 初始化失败: {e}")
        return

    # 3. 初始化会话历史
    # 使用 PromptSession 可以记住你按上下键输入的历史命令
    session = PromptSession()
    chat_history = [SystemMessage(content=SYS_PROMPT)]
    
    # 重置视觉处理器状态
    vision_processor.reset()

    # ==========================================
    # 主交互循环
    # ==========================================
    while True:
        try:
            # A. 获取用户输入 (使用 prompt_toolkit)
            user_input = session.prompt("User: ", style=style)
            
            # 处理特殊指令
            if user_input.lower() in ['q', 'exit', 'quit']:
                print("Bye!")
                break
            
            if user_input.lower() == 'reset':
                chat_history = [SystemMessage(content=SYS_PROMPT)]
                vision_processor.reset()
                print("🔄 [系统] 对话历史与视觉缓存已清空。")
                continue
            
            if not user_input.strip():
                continue

            print("\n🧠 [Agent 正在思考...]")

            # B. 视觉预处理 (Vision Pre-processing)
            # 使用 src/vision.py 自动检测文本中是否包含图片路径
            # 如果有，它会返回包含 Image Block 的多模态消息；否则返回普通文本消息
            human_msg = vision_processor.create_user_message(user_input)
            chat_history.append(human_msg)

            # C. 执行 Agent 工作流
            final_response = None
            
            # 使用 stream_mode="values" 获取每一步的状态更新
            for event in agent.stream({"messages": chat_history}, stream_mode="values"):
                current_messages = event["messages"]
                latest_msg = current_messages[-1]

                # --- 实时日志输出 ---
                
                # 情况 1: Agent 决定调用工具
                if isinstance(latest_msg, AIMessage) and latest_msg.tool_calls:
                    tool_name = latest_msg.tool_calls[0]['name']
                    tool_args = latest_msg.tool_calls[0]['args']
                    print(f"🔵 [Action] 调用工具: {tool_name}")
                    print(f"   参数: {tool_args}")

                # 情况 2: 工具执行完毕
                elif isinstance(latest_msg, ToolMessage):
                    # 注意：src/agent.py 里的 execute_tools 节点已经处理了视觉注入
                    # 这里只需要打印简短的提示
                    content_preview = str(latest_msg.content)[:80] + "..." if len(str(latest_msg.content)) > 80 else latest_msg.content
                    print(f"🟢 [Observation] 工具执行完成。")
                    # 如果内容里有 png，提示一下
                    if ".png" in str(latest_msg.content):
                        print("   (图片已生成并注入 Agent 视觉上下文)")

            # D. 同步历史记录 & 输出最终回答
            # 将 LangGraph 处理后的完整历史同步回本地变量
            chat_history = event["messages"]
            final_response = chat_history[-1].content

            print(f"\n🎓 [Agent]:\n{final_response}\n")
            print("-" * 60)

        except KeyboardInterrupt:
            # 允许按 Ctrl+C 取消当前输入而不退出程序
            continue
        except Exception as e:
            print(f"❌ 运行时错误: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    main()