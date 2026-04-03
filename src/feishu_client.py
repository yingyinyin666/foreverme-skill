"""
Feishu Client - 飞书API客户端
封装飞书API调用（支持官方CLI和API两种方式）
"""

import os
import subprocess
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta


class FeishuClient:
    """
    飞书API客户端
    支持消息、文档、日历、任务等API调用
    支持官方CLI和API两种方式
    """
    
    def __init__(self, config: Dict):
        self.config = config
        self.app_id = config.get("app_id")
        self.app_secret = config.get("app_secret")
        self.enabled = config.get("enabled", False)
        
        # 飞书CLI配置
        self.use_cli = config.get("use_cli", False)
        self.cli_path = config.get("cli_path", "lark-cli")
        
        self.access_token = None
        self.token_expires_at = None
    
    async def get_access_token(self) -> str:
        """获取访问令牌"""
        if self.access_token and self.token_expires_at:
            if datetime.now() < self.token_expires_at:
                return self.access_token
        
        if not self.app_id or not self.app_secret:
            raise Exception("飞书App ID或Secret未配置")
        
        import requests
        
        url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
        headers = {"Content-Type": "application/json"}
        data = {
            "app_id": self.app_id,
            "app_secret": self.app_secret
        }
        
        response = requests.post(url, headers=headers, json=data)
        result = response.json()
        
        if result.get("code") != 0:
            raise Exception(f"获取token失败: {result.get('msg')}")
        
        self.access_token = result.get("tenant_access_token")
        self.token_expires_at = datetime.now() + timedelta(seconds=result.get("expire", 7200) - 300)
        
        return self.access_token
    
    async def api_request(self, method: str, path: str, params: Dict = None, data: Dict = None) -> Dict:
        """发起API请求"""
        import requests
        
        token = await self.get_access_token()
        
        url = f"https://open.feishu.cn/open-apis{path}"
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        
        if method.upper() == "GET":
            response = requests.get(url, headers=headers, params=params)
        elif method.upper() == "POST":
            response = requests.post(url, headers=headers, json=data)
        elif method.upper() == "PUT":
            response = requests.put(url, headers=headers, json=data)
        elif method.upper() == "DELETE":
            response = requests.delete(url, headers=headers, params=params)
        else:
            raise Exception(f"不支持的HTTP方法: {method}")
        
        result = response.json()
        
        if result.get("code") != 0:
            raise Exception(f"API请求失败: {result.get('msg')}")
        
        return result.get("data", {})
    
    def _run_cli_command(self, command: List[str]) -> Optional[Dict]:
        """运行飞书CLI命令"""
        try:
            full_command = [self.cli_path] + command
            result = subprocess.run(
                full_command,
                capture_output=True,
                text=True,
                check=True
            )
            
            import json
            return json.loads(result.stdout)
        except Exception as e:
            print(f"CLI命令执行失败: {e}")
            return None
    
    async def get_recent_messages(self, limit: int = 50) -> List[Dict]:
        """获取最近消息"""
        if not self.enabled:
            return []
        
        # 优先使用CLI
        if self.use_cli:
            try:
                result = self._run_cli_command(["im", "message", "list", "--limit", str(limit)])
                if result and "data" in result:
                    messages = result["data"].get("items", [])
                    return [
                        {
                            "id": msg.get("message_id"),
                            "content": msg.get("body", {}).get("content", ""),
                            "chat_id": msg.get("chat_id"),
                            "chat_name": msg.get("chat_name"),
                            "sender": msg.get("sender", {}).get("id"),
                            "create_time": msg.get("create_time")
                        }
                        for msg in messages
                    ]
            except Exception as e:
                print(f"CLI获取消息失败: {e}")
        
        # 回退到API方式
        try:
            data = await self.api_request(
                "GET",
                "/im/v1/messages",
                params={"page_size": limit}
            )
            
            messages = data.get("items", [])
            return [
                {
                    "id": msg.get("message_id"),
                    "content": msg.get("body", {}).get("content", ""),
                    "chat_id": msg.get("chat_id"),
                    "chat_name": msg.get("chat_name"),
                    "sender": msg.get("sender", {}).get("id"),
                    "create_time": msg.get("create_time")
                }
                for msg in messages
            ]
        except Exception as e:
            print(f"API获取消息失败: {e}")
            return []
    
    async def send_message(self, content: str, receive_id: str = None, receive_id_type: str = "open_id") -> Dict:
        """发送消息"""
        if not self.enabled:
            print(f"发送消息: {content}")
            return {}
        
        # 优先使用CLI
        if self.use_cli:
            try:
                result = self._run_cli_command([
                    "im", "message", "send",
                    "--type", "text",
                    "--content", content,
                    "--receive-id", receive_id or "",
                    "--receive-id-type", receive_id_type
                ])
                if result and "data" in result:
                    return result["data"]
            except Exception as e:
                print(f"CLI发送消息失败: {e}")
        
        # 回退到API方式
        try:
            data = await self.api_request(
                "POST",
                "/im/v1/messages",
                params={"receive_id_type": receive_id_type},
                data={
                    "receive_id": receive_id,
                    "msg_type": "text",
                    "content": '{"text":"' + content.replace('"', '\\"') + '"}'
                }
            )
            
            return data
        except Exception as e:
            print(f"API发送消息失败: {e}")
            return {}
    
    async def get_recent_documents(self, limit: int = 20) -> List[Dict]:
        """获取最近的文档"""
        if not self.enabled:
            return []
        
        # 优先使用CLI
        if self.use_cli:
            try:
                result = self._run_cli_command(["drive", "file", "list", "--limit", str(limit)])
                if result and "data" in result:
                    files = result["data"].get("files", [])
                    return [
                        {
                            "id": f.get("token"),
                            "title": f.get("name"),
                            "type": f.get("type"),
                            "url": f.get("url"),
                            "updated_at": f.get("last_modified_time")
                        }
                        for f in files
                    ]
            except Exception as e:
                print(f"CLI获取文档失败: {e}")
        
        # 回退到API方式
        try:
            data = await self.api_request(
                "GET",
                "/drive/v1/files",
                params={"page_size": limit}
            )
            
            files = data.get("files", [])
            return [
                {
                    "id": f.get("token"),
                    "title": f.get("name"),
                    "type": f.get("type"),
                    "url": f.get("url"),
                    "updated_at": f.get("last_modified_time")
                }
                for f in files
            ]
        except Exception as e:
            print(f"API获取文档失败: {e}")
            return []
    
    async def create_document(self, content: str) -> Dict:
        """创建文档"""
        if not self.enabled:
            return {"url": "模拟文档链接"}
        
        # 优先使用CLI
        if self.use_cli:
            try:
                result = self._run_cli_command([
                    "drive", "file", "create",
                    "--title", "会议纪要",
                    "--content", content,
                    "--type", "docx"
                ])
                if result and "data" in result:
                    doc_token = result["data"].get("document_id")
                    return {"url": f"https://feishu.cn/docx/{doc_token}"}
            except Exception as e:
                print(f"CLI创建文档失败: {e}")
        
        # 回退到API方式
        try:
            doc_data = await self.api_request(
                "POST",
                "/docx/v1/documents",
                data={"title": "会议纪要"}
            )
            
            doc_token = doc_data.get("document", {}).get("document_id")
            
            blocks = [
                {
                    "block_type": 2,
                    "text": {
                        "elements": [{"text_run": {"content": content}}],
                        "style": {}
                    }
                }
            ]
            
            await self.api_request(
                "POST",
                f"/docx/v1/documents/{doc_token}/blocks",
                data={"children": blocks}
            )
            
            return {"url": f"https://feishu.cn/docx/{doc_token}"}
        except Exception as e:
            print(f"API创建文档失败: {e}")
            return {"url": "创建失败"}
    
    async def get_upcoming_events(self, hours: int = 24) -> List[Dict]:
        """获取即将到来的日历事件"""
        if not self.enabled:
            return []
        
        try:
            now = datetime.now()
            end_time = now + timedelta(hours=hours)
            
            data = await self.api_request(
                "GET",
                "/calendar/v4/calendars/primary/events",
                params={
                    "start_time": int(now.timestamp()),
                    "end_time": int(end_time.timestamp()),
                    "page_size": 50
                }
            )
            
            events = data.get("items", [])
            return [
                {
                    "id": event.get("event_id"),
                    "summary": event.get("summary", "无标题"),
                    "description": event.get("description", ""),
                    "start_time": datetime.fromtimestamp(event.get("start_time", 0)),
                    "end_time": datetime.fromtimestamp(event.get("end_time", 0)),
                    "attendees": [a.get("display_name") for a in event.get("attendees", [])],
                    "location": event.get("location", {}).get("name", "")
                }
                for event in events
            ]
        except Exception as e:
            print(f"获取日历事件失败: {e}")
            return []
    
    async def get_my_tasks(self, limit: int = 20) -> List[Dict]:
        """获取我的任务"""
        if not self.enabled:
            return []
        
        try:
            data = await self.api_request(
                "GET",
                "/task/v2/tasks",
                params={"page_size": limit}
            )
            
            tasks = data.get("tasks", [])
            return [
                {
                    "id": task.get("guid"),
                    "title": task.get("summary", "无标题"),
                    "status": task.get("completion", {}).get("is_completed", False),
                    "due_date": datetime.fromtimestamp(task.get("due", {}).get("timestamp", 0)) 
                                if task.get("due") else None,
                    "creator": task.get("creator", {}).get("name")
                }
                for task in tasks
            ]
        except Exception as e:
            print(f"获取任务失败: {e}")
            return []
