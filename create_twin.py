#!/usr/bin/env python3
"""
数字分身创建脚本
根据用户输入和数据源生成分身配置
"""

import os
import sys
import yaml
import argparse
from pathlib import Path
from typing import Dict, List, Optional


def get_user_input() -> Dict:
    """获取用户输入的基本信息"""
    print("=" * 50)
    print("🎭 数字分身创建工具")
    print("=" * 50)
    print()
    
    name = input("请输入你的名字: ").strip()
    title = input("请输入你的职级（如：字节 2-1 后端工程师）: ").strip()
    tags = input("请输入性格标签（用逗号分隔，如：INTJ,技术宅,甩锅高手）: ").strip()
    
    print()
    print("选择数据来源:")
    print("1. 飞书自动采集（推荐）")
    print("2. 手动导入文件")
    print("3. 直接粘贴描述")
    
    source_choice = input("请输入选项 (1-3): ").strip()
    
    source_map = {
        "1": "feishu",
        "2": "manual",
        "3": "description"
    }
    
    return {
        "name": name,
        "title": title,
        "tags": [t.strip() for t in tags.split(",") if t.strip()],
        "source": source_map.get(source_choice, "feishu")
    }


def generate_slug(name: str) -> str:
    """生成slug"""
    import re
    slug = re.sub(r'[^\w\s-]', '', name).strip().lower()
    slug = re.sub(r'[-\s]+', '-', slug)
    return slug or "my-twin"


def create_twin_config(user_info: Dict) -> Dict:
    """创建分身配置"""
    slug = generate_slug(user_info["name"])
    
    config = {
        "name": user_info["name"] or "我的分身",
        "slug": slug,
        "version": "1.0.0",
        "metadata": {
            "title": user_info["title"],
            "tags": user_info["tags"],
            "created_at": "auto-generated",
            "source": user_info["source"]
        },
        "work": {
            "tech_stack": ["Go", "Python", "Kubernetes", "MySQL", "Redis"],
            "code_style": [
                "强制错误处理",
                "接口必须文档化",
                "单测覆盖率>80%"
            ],
            "workflow": [
                "需求评审→技术方案→开发→CR→测试→上线",
                "灰度发布：1%→5%→20%→全量"
            ],
            "domain_knowledge": [],
            "code_review_rules": [
                "检查错误处理是否完善",
                "检查并发安全问题",
                "检查性能瓶颈"
            ],
            "meeting_prep": {
                "auto_create_doc": True,
                "reminder_time": "30min",
                "include_history": True
            }
        },
        "persona": {
            "hard_rules": [
                "代码必须有单测",
                "API必须文档化",
                "生产变更必须灰度"
            ],
            "identity": user_info["title"] or "工程师",
            "expression": "直接、技术导向、喜欢用数据说话",
            "decision_mode": "先看数据→评估风险→再做决定",
            "interpersonal": "主动同步进度、遇到问题先调研再求助"
        },
        "data_sources": {
            "feishu": {
                "enabled": user_info["source"] == "feishu",
                "messages": True,
                "documents": True,
                "calendar": True,
                "tasks": True
            },
            "manual": {
                "github_commits": False,
                "email_exports": False,
                "markdown_notes": False
            }
        }
    }
    
    # 根据标签调整persona
    tags = [t.lower() for t in user_info["tags"]]
    
    if "intj" in tags:
        config["persona"]["expression"] = "理性、逻辑严密、追求效率"
        config["persona"]["decision_mode"] = "基于逻辑分析→评估长期影响→果断决策"
    
    if "甩锅高手" in user_info["tags"] or "甩锅" in tags:
        config["persona"]["interpersonal"] = "善于保护自己、留痕意识强、不轻易背锅"
        config["work"]["code_review_rules"].append("检查是否有背锅风险")
    
    if "字节范" in user_info["tags"] or "字节" in tags:
        config["work"]["code_style"].append("追求极致")
        config["work"]["code_style"].append("开放谦逊")
        config["persona"]["hard_rules"].append("始终创业")
    
    return config


def save_config(config: Dict, output_dir: str = "./twins"):
    """保存配置到文件"""
    slug = config["slug"]
    output_path = Path(output_dir) / f"{slug}.yaml"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, "w", encoding="utf-8") as f:
        yaml.dump(config, f, allow_unicode=True, sort_keys=False)
    
    return output_path


def main():
    parser = argparse.ArgumentParser(description="创建数字分身")
    parser.add_argument("--name", help="你的名字")
    parser.add_argument("--title", help="职级（如：字节 2-1 后端工程师）")
    parser.add_argument("--tags", help="性格标签（逗号分隔）")
    parser.add_argument("--source", choices=["feishu", "manual", "description"], 
                        help="数据来源")
    parser.add_argument("--output", default="./twins", help="输出目录")
    
    args = parser.parse_args()
    
    # 如果提供了命令行参数，使用参数；否则交互式输入
    if args.name:
        user_info = {
            "name": args.name,
            "title": args.title or "",
            "tags": [t.strip() for t in (args.tags or "").split(",") if t.strip()],
            "source": args.source or "feishu"
        }
    else:
        user_info = get_user_input()
    
    # 创建配置
    config = create_twin_config(user_info)
    
    # 保存配置
    output_path = save_config(config, args.output)
    
    print()
    print("=" * 50)
    print(f"✅ 数字分身配置已创建: {output_path}")
    print("=" * 50)
    print()
    print("配置摘要:")
    print(f"  名称: {config['name']}")
    print(f"  Slug: {config['slug']}")
    print(f"  职级: {config['metadata']['title']}")
    print(f"  标签: {', '.join(config['metadata']['tags'])}")
    print()
    print("下一步:")
    print(f"  1. 编辑配置文件: {output_path}")
    print(f"  2. 配置环境变量: FEISHU_APP_ID, FEISHU_APP_SECRET")
    print(f"  3. 运行: python run_twin.py --slug {config['slug']}")
    print()


if __name__ == "__main__":
    main()
