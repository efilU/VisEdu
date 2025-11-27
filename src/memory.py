"""
现状： 目前的记忆是存储在 main.py 的 chat_history 列表变量里的。一旦你关闭终端或程序报错退出，所有记忆（包括生成的图片上下文）瞬间丢失。
作用： 利用 LangGraph 的 Checkpointer 机制（通常对接 SQLite 或 Postgres）。
持久化：即使服务器重启，用户下次回来，Agent 依然记得上次画了什么图。
Time Travel (时间旅行)：在调试 Meta-Agent 生成代码时，如果生成错了，你可以回滚到上一步状态重试，而不需要从头开始跑。
"""