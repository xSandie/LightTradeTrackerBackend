#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Celery Worker启动脚本
"""

import sys
import subprocess
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def run_celery_worker():
    """启动Celery Worker"""
    print("Starting Celery Worker...")
    
    # 构建celery命令
    # 使用 api.celery_app.celery 指向具体的Celery实例
    cmd = [
        "celery",
        "-A", "api.celery_app",
        "worker",
        "--loglevel=info"
    ]
    
    try:
        # 使用subprocess运行命令，保持输出直接显示在终端
        subprocess.run(cmd, check=True)
    except KeyboardInterrupt:
        print("\nCelery Worker stopped.")
    except subprocess.CalledProcessError as e:
        print(f"Celery Worker failed with error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    run_celery_worker()
