import os
import re
import base64
import mimetypes
from typing import List, Dict, Union, Optional, Tuple
from langchain_core.messages import HumanMessage, BaseMessage

class VisionProcessor:
    """
    Edu-Vis 视觉处理核心模块。
    负责处理所有与图片相关的 I/O 操作：路径检测、Base64编码、多模态消息构造。
    """

    def __init__(self):
        # 支持的图片扩展名
        self.valid_extensions = {'.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp'}
        # 用于记录已处理过的图片路径，防止在多轮对话中重复注入同一张图
        self.processed_images = set()

    def _is_image_file(self, filepath: str) -> bool:
        """检查文件后缀是否为支持的图片格式"""
        ext = os.path.splitext(filepath)[1].lower()
        return ext in self.valid_extensions

    def _get_mime_type(self, filepath: str) -> str:
        """获取标准的 MIME type (如 image/png)"""
        mime_type, _ = mimetypes.guess_type(filepath)
        return mime_type or "image/png"  # 默认 fallback

    def encode_image(self, image_path: str) -> Optional[str]:
        """
        读取本地图片并转换为 Base64 字符串。
        """
        if not os.path.exists(image_path):
            return None
        
        try:
            with open(image_path, "rb") as image_file:
                return base64.b64encode(image_file.read()).decode('utf-8')
        except Exception as e:
            print(f"[Vision Error] Failed to encode image {image_path}: {e}")
            return None

    def detect_image_paths(self, text: str) -> List[str]:
        """
        使用正则从文本中提取可能是图片的文件路径。
        逻辑：
        1. 匹配常见的图片后缀。
        2. 验证文件在本地系统是否真实存在。
        """
        # 匹配任何非空白字符序列，以图片后缀结尾
        # 例如: ./graphs/plot_1.png 或 /tmp/image.jpg
        pattern = r"(\S+\.(?:png|jpg|jpeg|bmp|gif|webp))"
        potential_paths = re.findall(pattern, text, re.IGNORECASE)
        
        valid_paths = []
        for path in potential_paths:
            # 清理路径中可能包含的引号或标点
            clean_path = path.strip("'\",;。")
            if os.path.exists(clean_path) and self._is_image_file(clean_path):
                valid_paths.append(clean_path)
        
        return valid_paths

    def create_user_message(self, user_text: str) -> HumanMessage:
        """
        【输入端核心】构造用户的多模态消息。
        如果文本中包含图片路径，会自动将其转换为 (Text + Image) 的格式。
        """
        image_paths = self.detect_image_paths(user_text)
        
        # 如果没有检测到有效图片，直接返回纯文本消息
        if not image_paths:
            return HumanMessage(content=user_text)

        # 构造多模态内容列表 (OpenAI 兼容格式)
        content_blocks = [{"type": "text", "text": user_text}]
        
        print(f"👀 [Vision] Detected {len(image_paths)} image(s) in user input.")
        
        for path in image_paths:
            b64_str = self.encode_image(path)
            if b64_str:
                mime_type = self._get_mime_type(path)
                content_blocks.append({
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:{mime_type};base64,{b64_str}"
                    }
                })
        
        return HumanMessage(content=content_blocks)

    def create_tool_feedback_message(self, tool_output: str) -> Optional[HumanMessage]:
        """
        【反馈端核心】分析工具的输出文本，看是否生成了新图片。
        如果有，构造一个“系统视觉反馈”消息，让 Agent 看到自己画的图。
        """
        # 1. 从工具输出中检测路径
        image_paths = self.detect_image_paths(tool_output)
        
        new_images = []
        for path in image_paths:
            if path not in self.processed_images:
                new_images.append(path)
                self.processed_images.add(path) # 标记为已处理
        
        if not new_images:
            return None

        # 2. 构造反馈消息
        # 这里我们用 HumanMessage 来模拟“环境反馈”，告诉 Agent 这是结果
        content_blocks = [
            {"type": "text", "text": "【系统视觉反馈】这是你刚刚调用工具生成的图片。请仔细观察图片内容（趋势、交点、结构等），并据此回答用户的问题。"}
        ]
        
        for path in new_images:
            b64_str = self.encode_image(path)
            if b64_str:
                mime_type = self._get_mime_type(path)
                content_blocks.append({
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:{mime_type};base64,{b64_str}"
                    }
                })
                print(f"👀 [Vision] Injected visual feedback for: {path}")

        return HumanMessage(content=content_blocks)

    def reset(self):
        """重置状态（如在清空历史对话时调用）"""
        self.processed_images.clear()

# 单例模式：方便在不同模块中直接 import vision_processor 使用
vision_processor = VisionProcessor()