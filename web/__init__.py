"""
ATIS Web服务启动器

简化启动流程，支持后台运行
"""

import argparse
import sys
import os
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from web.dashboard import run_dashboard


def main():
    parser = argparse.ArgumentParser(description='ATIS Web监控面板')
    parser.add_argument('--host', default='0.0.0.0', help='绑定地址 (默认: 0.0.0.0)')
    parser.add_argument('--port', type=int, default=8080, help='端口 (默认: 8080)')
    parser.add_argument('--debug', action='store_true', help='调试模式')
    
    args = parser.parse_args()
    
    print("""
╔═══════════════════════════════════════════════════════════════╗
║                   ATIS 监控面板                                ║
║        Agent Tool Iteration Strategy - Dashboard              ║
╚═══════════════════════════════════════════════════════════════╝
    """)
    
    run_dashboard(host=args.host, port=args.port, debug=args.debug)


if __name__ == '__main__':
    main()
