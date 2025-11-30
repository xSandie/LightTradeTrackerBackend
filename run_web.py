#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Web服务启动脚本
"""

import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from api import create_app

app = create_app()

if __name__ == "__main__":
    print("Starting Web Server...")
    app.run(host="0.0.0.0", port=8000, debug=True)
