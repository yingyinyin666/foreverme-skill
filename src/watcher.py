"""
Watcher Agent - 观察者
监控飞书数据流，提取相关信息
"""

import asyncio
import time
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta


class Signal:
    """信号类，表示Watcher发现的重要信息"""
    
    def __init__(self, signal_type: str, source: str, content: Any, priority: int = 1):
        self.type = signal_type  # message, document, calendar, task
        self.source = source     # 来源
        self.content = content   # 内容
        self.priority = priority # 优先级 1-5
        self.created_at = datetime.now()
        self.id = f"{signal_type}_{int(time.time() * 1000)}"
    
    def __repr__(self):
        return f"Signal({self.type}, priority={self.priority}, source={self.source})"


class Watcher:
    """
    Watcher Agent
    每隔几分钟扫描飞书数据流，提取相关信息
    """
    
    def __init__(self, config: Dict, memory, feishu):
        self.config = config
        self.memory = memory
        self.feishu = feishu
        self.interval = config.get("scheduler", {}).get("watcher_interval", 5)  # 分钟
        self.running = False
        self.signals: List[Signal] = []
        
        # 关键词过滤
        self.keywords = config.get("watcher", {}).get("keywords", [])
        self.at_me_patterns = config.get("watcher", {}).get("at_patterns", [])
    
    async def run(self):
        """运行Watcher"""
        print("👁️  Watcher 启动")
        self.running = True
        
        while self.running:
            try:
                await self.scan()
                await asyncio.sleep(self.interval * 60)
            except Exception as e:
                print(f"Watcher错误: {e}")
                await asyncio.sleep(60)
    
    async def scan(self):
        """扫描数据流"""
        print(f"🔍 Watcher 扫描中... {datetime.now().strftime('%H:%M:%S')}")
        
        # 1. 扫描群聊消息
        await self.scan_messages()
        
        # 2. 扫描文档更新
        await self.scan_documents()
        
        # 3. 扫描日历事件
        await self.scan_calendar()
        
        # 4. 扫描任务变更
        await self.scan_tasks()
    
    async def scan_messages(self):
        """扫描群聊消息"""
        try:
            messages = await self.feishu.get_recent_messages()
            
            for msg in messages:
                # 检查是否@我
                if self.is_at_me(msg):
                    signal = Signal(
                        signal_type="message",
                        source=msg.get("chat_name", "未知群聊"),
                        content=msg,
                        priority=5  # 最高优先级
                    )
                    self.add_signal(signal)
                
                # 检查关键词
                elif self.contains_keywords(msg):
                    signal = Signal(
                        signal_type="message",
                        source=msg.get("chat_name", "未知群聊"),
                        content=msg,
                        priority=3
                    )
                    self.add_signal(signal)
        
        except Exception as e:
            print(f"扫描消息失败: {e}")
    
    async def scan_documents(self):
        """扫描文档更新"""
        try:
            docs = await self.feishu.get_recent_documents()
            
            for doc in docs:
                # 检查是否与我相关
                if self.is_related_doc(doc):
                    signal = Signal(
                        signal_type="document",
                        source=doc.get("title", "未知文档"),
                        content=doc,
                        priority=2
                    )
                    self.add_signal(signal)
        
        except Exception as e:
            print(f"扫描文档失败: {e}")
    
    async def scan_calendar(self):
        """扫描日历事件"""
        try:
            events = await self.feishu.get_upcoming_events()
            
            for event in events:
                # 检查是否即将开始
                start_time = event.get("start_time")
                if start_time:
                    time_diff = start_time - datetime.now()
                    
                    # 30分钟内开始的会议
                    if timedelta(0) < time_diff < timedelta(minutes=30):
                        signal = Signal(
                            signal_type="calendar",
                            source=event.get("summary", "未知会议"),
                            content=event,
                            priority=4
                        )
                        self.add_signal(signal)
        
        except Exception as e:
            print(f"扫描日历失败: {e}")
    
    async def scan_tasks(self):
        """扫描任务变更"""
        try:
            tasks = await self.feishu.get_my_tasks()
            
            for task in tasks:
                # 检查截止日期
                due_date = task.get("due_date")
                if due_date:
                    time_diff = due_date - datetime.now()
                    
                    # 24小时内到期的任务
                    if timedelta(0) < time_diff < timedelta(hours=24):
                        signal = Signal(
                            signal_type="task",
                            source=task.get("title", "未知任务"),
                            content=task,
                            priority=4
                        )
                        self.add_signal(signal)
        
        except Exception as e:
            print(f"扫描任务失败: {e}")
    
    def is_at_me(self, msg: Dict) -> bool:
        """检查消息是否@我"""
        content = msg.get("content", "")
        mentions = msg.get("mentions", [])
        
        # 检查mentions
        for mention in mentions:
            if mention.get("is_me"):
                return True
        
        # 检查关键词
        for pattern in self.at_me_patterns:
            if pattern in content:
                return True
        
        return False
    
    def contains_keywords(self, msg: Dict) -> bool:
        """检查消息是否包含关键词"""
        content = msg.get("content", "")
        
        for keyword in self.keywords:
            if keyword in content:
                return True
        
        return False
    
    def is_related_doc(self, doc: Dict) -> bool:
        """检查文档是否与我相关"""
        # 检查我是否是作者或协作者
        authors = doc.get("authors", [])
        collaborators = doc.get("collaborators", [])
        
        return any(a.get("is_me") for a in authors + collaborators)
    
    def add_signal(self, signal: Signal):
        """添加信号"""
        self.signals.append(signal)
        print(f"  📡 发现信号: {signal}")
    
    def get_signals(self) -> List[Signal]:
        """获取并清空信号队列"""
        signals = self.signals.copy()
        self.signals.clear()
        return signals
    
    def stop(self):
        """停止Watcher"""
        print("👁️  Watcher 停止")
        self.running = False
