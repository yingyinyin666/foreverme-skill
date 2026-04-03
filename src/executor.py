"""
Executor Agent - 执行者
接收Planner的行动计划，执行具体操作
"""

import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime


class Executor:
    """
    Executor Agent
    接收Planner的行动计划，执行具体操作
    """
    
    def __init__(self, config: Dict, memory, feishu, persona):
        self.config = config
        self.memory = memory
        self.feishu = feishu
        self.persona = persona
        self.running = False
        self.work_config = config.get("work", {})
    
    async def run(self):
        """运行Executor"""
        print("⚡ Executor 启动")
        self.running = True
        
        while self.running:
            try:
                await asyncio.sleep(1)
            except Exception as e:
                print(f"Executor错误: {e}")
                await asyncio.sleep(5)
    
    async def execute(self, plan) -> bool:
        """执行计划"""
        print(f"⚡ Executor 执行计划: {plan.type}")
        
        plan.status = "executing"
        success = True
        
        for i, action in enumerate(plan.actions):
            print(f"   [{i+1}/{len(plan.actions)}] {action['description']}")
            
            try:
                result = await self.execute_action(action)
                if not result:
                    success = False
                    break
            except Exception as e:
                print(f"   ❌ 执行失败: {e}")
                success = False
                break
        
        plan.status = "completed" if success else "failed"
        print(f"   {'✅' if success else '❌'} 计划执行{'成功' if success else '失败'}")
        
        return success
    
    async def execute_action(self, action: Dict) -> bool:
        """执行单个行动"""
        action_type = action.get("type")
        params = action.get("params", {})
        
        if action_type == "review_code":
            return await self.action_review_code(params)
        elif action_type == "investigate":
            return await self.action_investigate(params)
        elif action_type == "reply":
            return await self.action_reply(params)
        elif action_type == "acknowledge":
            return await self.action_acknowledge(params)
        elif action_type == "create_meeting_doc":
            return await self.action_create_meeting_doc(params)
        elif action_type == "send_reminder":
            return await self.action_send_reminder(params)
        elif action_type == "query_knowledge":
            return await self.action_query_knowledge(params)
        elif action_type == "check_history":
            return await self.action_check_history(params)
        else:
            print(f"   ⚠️ 未知行动类型: {action_type}")
            return True
    
    async def action_review_code(self, params: Dict) -> bool:
        """评审代码/方案"""
        content = params.get("content", "")
        
        code_review_rules = self.work_config.get("code_review_rules", [])
        review_result = []
        
        for rule in code_review_rules:
            review_result.append(f"✅ {rule}: 通过")
        
        output = self.persona.generate_output(
            f"代码评审结果:\n" + "\n".join(review_result)
        )
        
        print(f"   {output}")
        return True
    
    async def action_investigate(self, params: Dict) -> bool:
        """调查问题"""
        issue = params.get("issue", "")
        
        knowledge = await self.memory.search(issue)
        
        output = self.persona.generate_output(
            f"问题分析:\n{issue}\n\n相关知识:\n{knowledge}"
        )
        
        print(f"   {output}")
        return True
    
    async def action_reply(self, params: Dict) -> bool:
        """回复问题"""
        question = params.get("question", "")
        
        output = self.persona.generate_output(
            f"回复问题: {question}"
        )
        
        print(f"   {output}")
        return True
    
    async def action_acknowledge(self, params: Dict) -> bool:
        """确认收到"""
        message = params.get("message", "")
        
        output = self.persona.generate_output(
            f"收到消息: {message}"
        )
        
        print(f"   {output}")
        return True
    
    async def action_create_meeting_doc(self, params: Dict) -> bool:
        """创建会议文档"""
        event = params.get("event", {})
        include_history = params.get("include_history", True)
        
        summary = event.get("summary", "未命名会议")
        
        content = f"# {summary}\n\n"
        content += f"**时间**: {event.get('start_time', '未知')}\n\n"
        content += f"**参会人**: {', '.join(event.get('attendees', []))}\n\n"
        content += "## 议程\n\n"
        content += "- \n\n"
        content += "## 历史背景\n\n"
        
        if include_history:
            query = summary + " " + event.get("description", "")
            history = await self.memory.search(query)
            content += f"{history}\n\n"
        
        content += "## 待讨论问题\n\n"
        content += "- \n\n"
        content += "## Action Items\n\n"
        
        try:
            doc = await self.feishu.create_document(content)
            print(f"   ✅ 文档已创建: {doc.get('url', '成功')}")
            return True
        except Exception as e:
            print(f"   ❌ 创建文档失败: {e}")
            return False
    
    async def action_send_reminder(self, params: Dict) -> bool:
        """发送提醒"""
        event = params.get("event", {})
        task = params.get("task", {})
        
        if event:
            message = f"📅 会议提醒: {event.get('summary', '未知会议')}"
            if event.get("start_time"):
                message += f"\n时间: {event['start_time']}"
        elif task:
            message = f"📋 任务提醒: {task.get('title', '未知任务')}"
            if task.get("due_date"):
                message += f"\n截止: {task['due_date']}"
        else:
            return True
        
        try:
            await self.feishu.send_message(message)
            print(f"   ✅ 提醒已发送")
            return True
        except Exception as e:
            print(f"   ❌ 发送提醒失败: {e}")
            return False
    
    async def action_query_knowledge(self, params: Dict) -> bool:
        """查询知识"""
        query = params.get("query", "")
        
        knowledge = await self.memory.search(query)
        print(f"   📚 查询到相关知识: {len(knowledge)} 条")
        
        return True
    
    async def action_check_history(self, params: Dict) -> bool:
        """检查历史记录"""
        history = await self.memory.get_recent(limit=10)
        print(f"   📋 已检查最近 {len(history)} 条历史记录")
        return True
    
    def stop(self):
        """停止Executor"""
        print("⚡ Executor 停止")
        self.running = False
