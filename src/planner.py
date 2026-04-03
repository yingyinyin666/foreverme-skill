"""
Planner Agent - 规划者
接收Watcher的信号，做优先级排序和行动规划
"""

import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime


class Plan:
    """计划类，表示Planner制定的行动计划"""
    
    def __init__(self, plan_type: str, signal_id: str, actions: List[Dict], priority: int = 1):
        self.type = plan_type
        self.signal_id = signal_id
        self.actions = actions
        self.priority = priority
        self.created_at = datetime.now()
        self.status = "pending"
    
    def __repr__(self):
        return f"Plan({self.type}, priority={self.priority}, actions={len(self.actions)})"


class Planner:
    """
    Planner Agent
    接收Watcher的信号，做优先级排序和行动规划
    """
    
    def __init__(self, config: Dict, memory, persona):
        self.config = config
        self.memory = memory
        self.persona = persona
        self.interval = config.get("scheduler", {}).get("planner_interval", 30)
        self.running = False
        self.plans: List[Plan] = []
        self.work_config = config.get("work", {})
    
    async def run(self):
        """运行Planner"""
        print("🧠 Planner 启动")
        self.running = True
        
        while self.running:
            try:
                await self.organize_plans()
                await asyncio.sleep(self.interval * 60)
            except Exception as e:
                print(f"Planner错误: {e}")
                await asyncio.sleep(60)
    
    async def create_plan(self, signal) -> Optional[Plan]:
        """根据信号创建计划"""
        print(f"📝 Planner 处理信号: {signal.type}")
        
        attitude = self.persona.judge_attitude(signal)
        print(f"   Persona态度: {attitude}")
        
        if signal.type == "message":
            plan = await self.plan_for_message(signal, attitude)
        elif signal.type == "calendar":
            plan = await self.plan_for_calendar(signal, attitude)
        elif signal.type == "document":
            plan = await self.plan_for_document(signal, attitude)
        elif signal.type == "task":
            plan = await self.plan_for_task(signal, attitude)
        else:
            plan = None
        
        if plan:
            self.plans.append(plan)
            print(f"   创建计划: {plan}")
        
        return plan
    
    async def plan_for_message(self, signal, attitude: str) -> Optional[Plan]:
        """为消息创建计划"""
        content = signal.content
        msg_text = content.get("content", "")
        
        actions = []
        
        if "review" in msg_text.lower() or "评审" in msg_text:
            actions.append({
                "type": "review_code",
                "description": "评审代码/方案",
                "params": {"content": msg_text}
            })
        
        elif "bug" in msg_text.lower() or "问题" in msg_text:
            actions.append({
                "type": "investigate",
                "description": "调查问题原因",
                "params": {"issue": msg_text}
            })
        
        elif "?" in msg_text or "？" in msg_text or "吗" in msg_text:
            actions.append({
                "type": "reply",
                "description": "回复问题",
                "params": {"question": msg_text}
            })
        
        else:
            actions.append({
                "type": "acknowledge",
                "description": "确认收到",
                "params": {"message": msg_text}
            })
        
        if "甩锅" in attitude:
            actions.insert(0, {
                "type": "check_history",
                "description": "检查历史记录保护自己",
                "params": {}
            })
        
        return Plan(
            plan_type="reply",
            signal_id=signal.id,
            actions=actions,
            priority=signal.priority
        )
    
    async def plan_for_calendar(self, signal, attitude: str) -> Optional[Plan]:
        """为日历事件创建计划"""
        event = signal.content
        actions = []
        
        prep_config = self.work_config.get("meeting_prep", {})
        
        if prep_config.get("auto_create_doc", True):
            actions.append({
                "type": "create_meeting_doc",
                "description": f"创建会议文档: {event.get('summary', '')}",
                "params": {
                    "event": event,
                    "include_history": prep_config.get("include_history", True)
                }
            })
        
        actions.append({
            "type": "send_reminder",
            "description": "发送会议提醒",
            "params": {
                "event": event,
                "reminder_time": prep_config.get("reminder_time", "30min")
            }
        })
        
        actions.append({
            "type": "query_knowledge",
            "description": "查询会议相关知识",
            "params": {
                "query": event.get("summary", "") + " " + event.get("description", "")
            }
        })
        
        return Plan(
            plan_type="prepare",
            signal_id=signal.id,
            actions=actions,
            priority=signal.priority
        )
    
    async def plan_for_document(self, signal, attitude: str) -> Optional[Plan]:
        """为文档更新创建计划"""
        doc = signal.content
        
        if "不急" in attitude or "稍后" in attitude:
            print("   Planner判断: 不紧急，放入待阅读队列")
            return None
        
        actions = [
            {
                "type": "read_document",
                "description": f"阅读文档: {doc.get('title', '')}",
                "params": {"doc": doc}
            },
            {
                "type": "extract_key_points",
                "description": "提取关键信息",
                "params": {"doc": doc}
            },
            {
                "type": "update_knowledge",
                "description": "更新知识库",
                "params": {"doc": doc}
            }
        ]
        
        return Plan(
            plan_type="review",
            signal_id=signal.id,
            actions=actions,
            priority=signal.priority
        )
    
    async def plan_for_task(self, signal, attitude: str) -> Optional[Plan]:
        """为任务创建计划"""
        task = signal.content
        
        actions = [
            {
                "type": "check_task_status",
                "description": f"检查任务状态: {task.get('title', '')}",
                "params": {"task": task}
            },
            {
                "type": "send_reminder",
                "description": "发送任务提醒",
                "params": {"task": task}
            }
        ]
        
        if task.get("status") != "completed":
            actions.append({
                "type": "suggest_action",
                "description": "建议下一步行动",
                "params": {"task": task}
            })
        
        return Plan(
            plan_type="execute",
            signal_id=signal.id,
            actions=actions,
            priority=signal.priority
        )
    
    async def organize_plans(self):
        """整理计划队列"""
        if not self.plans:
            return
        
        self.plans.sort(key=lambda p: p.priority, reverse=True)
        
        self.plans = [p for p in self.plans if p.status != "completed"]
    
    def get_next_plan(self) -> Optional[Plan]:
        """获取下一个待执行的计划"""
        pending_plans = [p for p in self.plans if p.status == "pending"]
        if pending_plans:
            return pending_plans[0]
        return None
    
    def stop(self):
        """停止Planner"""
        print("🧠 Planner 停止")
        self.running = False
