"""
Memory System - 记忆系统
管理短期记忆和长期记忆
"""

import os
import sqlite3
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from pathlib import Path


class ShortTermMemory:
    """短期记忆 - 使用SQLite存储"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.conn = None
        self.init_db()
    
    def init_db(self):
        """初始化数据库"""
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        
        cursor = self.conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS short_term_memory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key TEXT NOT NULL,
                value TEXT NOT NULL,
                category TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        self.conn.commit()
    
    def set(self, key: str, value: Any, category: str = "general"):
        """设置记忆"""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO short_term_memory (key, value, category, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        """, (key, str(value), category))
        self.conn.commit()
    
    def get(self, key: str) -> Optional[str]:
        """获取记忆"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT value FROM short_term_memory
            WHERE key = ?
            ORDER BY updated_at DESC
            LIMIT 1
        """, (key,))
        
        row = cursor.fetchone()
        return row["value"] if row else None
    
    def get_by_category(self, category: str, limit: int = 10) -> List[Dict]:
        """按类别获取记忆"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM short_term_memory
            WHERE category = ?
            ORDER BY updated_at DESC
            LIMIT ?
        """, (category, limit))
        
        return [dict(row) for row in cursor.fetchall()]
    
    def delete(self, key: str):
        """删除记忆"""
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM short_term_memory WHERE key = ?", (key,))
        self.conn.commit()
    
    def clear_old(self, days: int = 7):
        """清理旧记忆"""
        cursor = self.conn.cursor()
        cursor.execute("""
            DELETE FROM short_term_memory
            WHERE updated_at < datetime('now', '-' || ? || ' days')
        """, (days,))
        self.conn.commit()


class LongTermMemory:
    """长期记忆 - 使用向量数据库"""
    
    def __init__(self, db_path: str, collection_name: str = "digital_twin"):
        self.db_path = db_path
        self.collection_name = collection_name
        self.collection = None
        self.init_db()
    
    def init_db(self):
        """初始化向量数据库"""
        try:
            import chromadb
            from chromadb.config import Settings
            
            Path(self.db_path).mkdir(parents=True, exist_ok=True)
            
            client = chromadb.PersistentClient(path=self.db_path)
            self.collection = client.get_or_create_collection(
                name=self.collection_name,
                metadata={"description": "数字分身长期记忆"}
            )
        except ImportError:
            print("⚠️ ChromaDB未安装，长期记忆将使用SQLite模拟")
            self.collection = None
    
    def add(self, text: str, metadata: Dict = None):
        """添加记忆"""
        if not self.collection:
            return
        
        import uuid
        
        metadata = metadata or {}
        metadata["created_at"] = datetime.now().isoformat()
        
        self.collection.add(
            documents=[text],
            metadatas=[metadata],
            ids=[str(uuid.uuid4())]
        )
    
    def search(self, query: str, limit: int = 5) -> List[Dict]:
        """搜索记忆"""
        if not self.collection:
            return []
        
        results = self.collection.query(
            query_texts=[query],
            n_results=limit
        )
        
        memories = []
        if results["documents"]:
            for i, doc in enumerate(results["documents"][0]):
                memories.append({
                    "content": doc,
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                    "distance": results["distances"][0][i] if results["distances"] else 0
                })
        
        return memories
    
    def delete(self, id: str):
        """删除记忆"""
        if not self.collection:
            return
        
        self.collection.delete(ids=[id])


class MemorySystem:
    """记忆系统主类"""
    
    def __init__(self, config: Dict):
        short_term_config = config.get("short_term", {})
        long_term_config = config.get("long_term", {})
        
        self.short_term = ShortTermMemory(
            db_path=short_term_config.get("path", "./data/short_term.db")
        )
        self.long_term = LongTermMemory(
            db_path=long_term_config.get("path", "./data/long_term"),
            collection_name=long_term_config.get("collection_name", "digital_twin")
        )
    
    def store_today_todos(self, todos: List[Dict]):
        """存储今日待办"""
        for todo in todos:
            self.short_term.set(
                key=f"todo_{todo.get('id')}",
                value=str(todo),
                category="todos"
            )
    
    def get_today_todos(self) -> List[Dict]:
        """获取今日待办"""
        todos = self.short_term.get_by_category("todos")
        return [eval(t["value"]) for t in todos]
    
    def store_pending_reply(self, chat_id: str, message: str):
        """存储待回复消息"""
        key = f"pending_reply_{chat_id}_{int(datetime.now().timestamp())}"
        self.short_term.set(key, message, category="pending_replies")
    
    def get_pending_replies(self) -> List[str]:
        """获取待回复消息"""
        replies = self.short_term.get_by_category("pending_replies", limit=20)
        return [r["value"] for r in replies]
    
    def store_meeting_prep(self, meeting_id: str, prep_content: str):
        """存储会议准备"""
        self.long_term.add(
            text=prep_content,
            metadata={
                "type": "meeting_prep",
                "meeting_id": meeting_id,
                "created_at": datetime.now().isoformat()
            }
        )
    
    def search(self, query: str, limit: int = 5) -> str:
        """搜索记忆"""
        memories = self.long_term.search(query, limit)
        
        if not memories:
            return "未找到相关记忆"
        
        result = []
        for m in memories:
            result.append(f"- {m['content'][:200]}")
        
        return "\n".join(result)
    
    def store_daily_digest(self, digest: str):
        """存储每日摘要"""
        self.long_term.add(
            text=digest,
            metadata={
                "type": "daily_digest",
                "date": datetime.now().date().isoformat()
            }
        )
    
    def get_recent(self, limit: int = 10) -> List[Dict]:
        """获取最近记忆"""
        return self.short_term.get_by_category("todos", limit=limit)
    
    def cleanup(self):
        """清理旧记忆"""
        self.short_term.clear_old(days=7)
