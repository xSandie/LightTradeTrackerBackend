#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""股票数据刷新命令行工具

提供命令行接口来刷新指定股票的数据。

使用示例:
    python refresh_stock_cli.py AAPL us --mode incremental
    python refresh_stock_cli.py TSLA us --mode full
    python refresh_stock_cli.py 000001 cn --days-back 60
"""

import argparse
import sys
import os
from datetime import datetime
import json

# 添加项目根目录到路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from services.stock_refresh_service import StockRefreshService
from config.database import db_manager


def format_result(result):
    """格式化输出结果"""
    print("\n" + "="*60)
    print(f"股票代码: {result['symbol']} ({result['market'].upper()})")
    print(f"刷新模式: {result['mode']}")
    print(f"执行状态: {'✓ 成功' if result['success'] else '✗ 失败'}")
    
    if result['success']:
        print(f"新增记录: {result['records_added']} 条")
        print(f"更新记录: {result['records_updated']} 条")
        print(f"最新日期: {result['latest_date']}")
    
    print(f"执行时间: {result.get('duration_seconds', 0):.2f} 秒")
    print(f"消息: {result['message']}")
    print("="*60)


def format_status(status):
    """格式化状态信息"""
    print("\n" + "-"*50)
    print(f"股票代码: {status['symbol']} ({status['market'].upper()})")
    
    if not status['has_data']:
        print("状态: 暂无数据")
        if 'error' in status:
            print(f"错误: {status['error']}")
    else:
        print(f"总记录数: {status['total_records']}")
        print(f"数据范围: {status['date_range']}")
        print(f"最新日期: {status['latest_date']}")
        print(f"落后天数: {status['days_behind']} 天")
        print(f"数据质量: {status['data_quality']}")
        print(f"需要更新: {'是' if status['needs_update'] else '否'}")
    
    print("-"*50)


def main():
    parser = argparse.ArgumentParser(
        description='股票数据刷新工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  %(prog)s AAPL us                    # 增量刷新苹果股票数据
  %(prog)s TSLA us --mode full        # 全量刷新特斯拉股票数据
  %(prog)s 000001 cn --days-back 60   # 刷新平安银行，向前追溯60天
  %(prog)s AAPL us --status           # 查看苹果股票数据状态
        """
    )
    
    parser.add_argument('symbol', help='股票代码')
    parser.add_argument('market', choices=['us', 'hk', 'cn'], help='市场代码')
    parser.add_argument('--mode', choices=['incremental', 'full'], 
                       default='incremental', help='刷新模式 (默认: incremental)')
    parser.add_argument('--days-back', type=int, default=30, 
                       help='增量更新时向前追溯的天数 (默认: 30)')
    parser.add_argument('--status', action='store_true', 
                       help='仅查看数据状态，不执行刷新')
    parser.add_argument('--json', action='store_true', 
                       help='以JSON格式输出结果')
    parser.add_argument('--verbose', '-v', action='store_true', 
                       help='显示详细日志')
    
    args = parser.parse_args()
    
    # 设置日志级别
    if args.verbose:
        import logging
        logging.basicConfig(level=logging.DEBUG)
    
    try:
        # 初始化服务
        refresh_service = StockRefreshService(db_manager)
        
        if args.status:
            # 查看状态
            print(f"正在查看 {args.symbol} ({args.market.upper()}) 的数据状态...")
            status = refresh_service.get_refresh_status(args.symbol, args.market)
            
            if args.json:
                print(json.dumps(status, indent=2, ensure_ascii=False, default=str))
            else:
                format_status(status)
        else:
            # 执行刷新
            print(f"正在刷新 {args.symbol} ({args.market.upper()}) 的数据...")
            print(f"模式: {args.mode}, 追溯天数: {args.days_back}")
            
            result = refresh_service.refresh_stock_data(
                symbol=args.symbol,
                market=args.market,
                mode=args.mode,
                days_back=args.days_back
            )
            
            if args.json:
                print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
            else:
                format_result(result)
            
            # 返回适当的退出码
            sys.exit(0 if result['success'] else 1)
            
    except KeyboardInterrupt:
        print("\n操作被用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n错误: {str(e)}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()