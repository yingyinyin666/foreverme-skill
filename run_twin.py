#!/usr/bin/env python3
"""
数字分身运行脚本
启动分身服务，包括Watcher、Planner、Executor三个核心Agent
"""

import os
import sys
import yaml
import argparse
import asyncio
from pathlib import Path
from typing import Dict, Optional
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 添加src到路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

from watcher import Watcher
from planner import Planner
from executor import Executor
from memory import MemorySystem
from persona import PersonaEngine
from feishu_client import FeishuClient


class DigitalTwin:
    """数字分身主类"""
    
    def __init__(self, config_path: str):
        self.config = self.load_config(config_path)
        self.memory = MemorySystem(self.config.get("memory", {}))
        self.persona = PersonaEngine(self.config.get("persona", {}))
        self.feishu = FeishuClient(self.config.get("data_sources", {}).get("feishu", {}))
        
        # 初始化三个核心Agent
        self.watcher = Watcher(
            config=self.config,
            memory=self.memory,
            feishu=self.feishu
        )
        self.planner = Planner(
            config=self.config,
            memory=self.memory,
            persona=self.persona
        )
        self.executor = Executor(
            config=self.config,
            memory=self.memory,
            feishu=self.feishu,
            persona=self.persona
        )
        
        self.running = False
    
    def load_config(self, config_path: str) -> Dict:
        """加载配置文件"""
        with open(config_path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
        
        # 替换环境变量
        config = self.replace_env_vars(config)
        return config
    
    def replace_env_vars(self, obj):
        """递归替换配置中的环境变量"""
        if isinstance(obj, dict):
            return {k: self.replace_env_vars(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self.replace_env_vars(item) for item in obj]
        elif isinstance(obj, str) and obj.startswith("${") and obj.endswith("}"):
            env_var = obj[2:-1]
            return os.getenv(env_var, obj)
        return obj
    
    async def start(self):
        """启动分身服务"""
        print(f"🎭 启动数字分身: {self.config['name']}")
        print(f"   Slug: {self.config['slug']}")
        print(f"   版本: {self.config['version']}")
        print()
        
        self.running = True
        
        # 启动三个核心Agent
        await asyncio.gather(
            self.watcher.run(),
            self.planner.run(),
            self.executor.run(),
            self.main_loop()
        )
    
    async def main_loop(self):
        """主循环"""
        while self.running:
            try:
                # 检查Watcher的新信号
                signals = self.watcher.get_signals()
                for signal in signals:
                    # 传递给Planner
                    plan = await self.planner.create_plan(signal)
                    if plan:
                        # 传递给Executor
                        await self.executor.execute(plan)
                
                await asyncio.sleep(1)
            except Exception as e:
                print(f"主循环错误: {e}")
                await asyncio.sleep(5)
    
    def stop(self):
        """停止分身服务"""
        print("\n🛑 停止数字分身...")
        self.running = False
        self.watcher.stop()
        self.planner.stop()
        self.executor.stop()


def find_config(slug: str) -> Optional[str]:
    """查找配置文件"""
    # 可能的配置路径
    paths = [
        f"./twins/{slug}.yaml",
        f"./twins/{slug}.yml",
        f"./config/{slug}.yaml",
        f"./config.yaml",
    ]
    
    for path in paths:
        if os.path.exists(path):
            return path
    
    return None


def main():
    parser = argparse.ArgumentParser(description="运行数字分身")
    parser.add_argument("--slug", required=True, help="分身slug")
    parser.add_argument("--config", help="配置文件路径（可选）")
    
    args = parser.parse_args()
    
    # 查找配置文件
    if args.config:
        config_path = args.config
    else:
        config_path = find_config(args.slug)
    
    if not config_path or not os.path.exists(config_path):
        print(f"❌ 找不到配置文件: {args.slug}")
        print("请先运行: python create_twin.py")
        sys.exit(1)
    
    print(f"📄 加载配置: {config_path}")
    
    # 创建并启动分身
    twin = DigitalTwin(config_path)
    
    try:
        asyncio.run(twin.start())
    except KeyboardInterrupt:
        twin.stop()
        print("👋 再见！")


if __name__ == "__main__":
    main()
