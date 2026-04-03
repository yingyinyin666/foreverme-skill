"""
Persona Engine - 人格特质引擎
管理数字分身的人格特质和行为模式
"""

from typing import Dict, List, Any, Optional


class PersonaEngine:
    """
    Persona Engine
    管理5层人格结构：硬规则 → 身份 → 表达风格 → 决策模式 → 人际行为
    """
    
    def __init__(self, config: Dict):
        self.config = config
        
        self.hard_rules = config.get("hard_rules", [])
        self.identity = config.get("identity", "")
        self.expression = config.get("expression", "")
        self.decision_mode = config.get("decision_mode", "")
        self.interpersonal = config.get("interpersonal", "")
    
    def judge_attitude(self, signal) -> str:
        """
        判断对信号的态度
        返回态度描述
        """
        priority = signal.priority
        
        if priority >= 4:
            return "紧急重要，需要立即处理"
        elif priority == 3:
            return "中等优先级，可以稍后处理"
        else:
            return "低优先级，可以放进队列"
    
    def should_escalate(self, context: Dict) -> bool:
        """
        判断是否需要升级
        """
        urgent_keywords = ["紧急", "马上", "立刻", "ASAP", "critical"]
        content = context.get("content", "")
        
        for keyword in urgent_keywords:
            if keyword in content:
                return True
        
        return False
    
    def check_hard_rules(self, action: Dict) -> tuple[bool, str]:
        """
        检查是否违反硬规则
        返回 (是否通过, 原因)
        """
        action_type = action.get("type", "")
        content = str(action.get("params", {}))
        
        for rule in self.hard_rules:
            if "单测" in rule or "测试" in rule:
                if "单测" not in content and "test" not in content.lower():
                    if action_type == "review_code":
                        return False, "违反规则: 代码必须包含测试"
            
            if "文档" in rule or "文档化" in rule:
                if "文档" not in content and "doc" not in content.lower():
                    if action_type == "review_code":
                        return False, "违反规则: API必须文档化"
            
            if "灰度" in rule:
                if "灰度" not in content and "gray" not in content.lower():
                    if action_type in ["deploy", "release"]:
                        return False, "违反规则: 生产变更必须灰度"
        
        return True, "通过"
    
    def decide_urgency(self, context: Dict) -> str:
        """
        判断紧急程度
        """
        sender = context.get("sender", "")
        priority = context.get("priority", 1)
        
        leader_titles = ["老板", "领导", "manager", "总监", "VP"]
        is_leader = any(title in sender for title in leader_titles)
        
        if is_leader and priority >= 3:
            return "P0-最高"
        elif priority >= 4:
            return "P1-紧急"
        elif priority >= 3:
            return "P2-重要"
        elif priority >= 2:
            return "P3-普通"
        else:
            return "P4-低"
    
    def generate_output(self, base_content: str) -> str:
        """
        根据人格特质生成输出
        """
        output = base_content
        
        if "直接" in self.expression:
            output = self.make_direct(output)
        elif "委婉" in self.expression:
            output = self.make_gentle(output)
        
        if "数据" in self.expression or "数据" in self.decision_mode:
            output = self.add_data_focus(output)
        
        return output
    
    def make_direct(self, content: str) -> str:
        """使输出更直接"""
        lines = content.split("\n")
        direct_lines = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            if line.startswith("-"):
                direct_lines.append(line)
            else:
                line = line.replace("我认为", "").replace("我觉得", "")
                direct_lines.append(line)
        
        return "\n".join(direct_lines)
    
    def make_gentle(self, content: str) -> str:
        """使输出更委婉"""
        replacements = {
            "错误": "可以优化的地方",
            "问题": "可以改进的点",
            "失败": "还有提升空间",
            "不行": "可能需要再考虑一下"
        }
        
        for old, new in replacements.items():
            content = content.replace(old, new)
        
        return content
    
    def add_data_focus(self, content: str) -> str:
        """增加数据关注"""
        if "数据" not in content and "指标" not in content:
            content += "\n\n📊 建议补充相关数据指标以支撑判断。"
        
        return content
    
    def decide_with_style(self, options: List[str], context: Dict) -> int:
        """
        根据决策模式选择
        返回选择的索引
        """
        if "先看数据" in self.decision_mode:
            if "数据" in context:
                return 0
        elif "风险" in self.decision_mode:
            if "风险" in context:
                return 1
        
        return 0
    
    def get_interpersonal_style(self) -> str:
        """获取人际交往风格"""
        return self.interpersonal
    
    def should_protect_self(self) -> bool:
        """是否应该保护自己（甩锅）"""
        return "保护自己" in self.interpersonal or "不轻易背锅" in self.interpersonal
    
    def format_response(self, content: str, style: str = "default") -> str:
        """
        格式化回复
        """
        if style == "code_review":
            return self.format_code_review(content)
        elif style == "meeting_prep":
            return self.format_meeting_prep(content)
        elif style == "task_reminder":
            return self.format_task_reminder(content)
        else:
            return content
    
    def format_code_review(self, content: str) -> str:
        """格式化Code Review输出"""
        lines = ["🔍 Code Review 结果:\n"]
        
        for line in content.split("\n"):
            line = line.strip()
            if not line:
                continue
            
            if "✅" in line:
                lines.append(f"  {line}")
            elif "❌" in line or "问题" in line or "bug" in line.lower():
                lines.append(f"  ⚠️ {line}")
            else:
                lines.append(f"  {line}")
        
        return "\n".join(lines)
    
    def format_meeting_prep(self, content: str) -> str:
        """格式化会议准备输出"""
        lines = ["📋 会议准备:\n"]
        
        sections = content.split("## ")
        for section in sections:
            if not section.strip():
                continue
            
            lines.append(f"\n### {section.split(chr(10))[0]}")
            lines.append(section.split(chr(10), 1)[1] if "\n" in section else "")
        
        return "\n".join(lines)
    
    def format_task_reminder(self, content: str) -> str:
        """格式化任务提醒输出"""
        return f"📌 任务提醒:\n{content}"
