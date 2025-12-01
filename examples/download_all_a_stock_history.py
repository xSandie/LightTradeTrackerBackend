#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
为AStockMarket表中所有股票下载10年历史数据

如果股票已有历史数据则跳过，只下载缺失的数据。
"""

import sys
import os
import logging
import argparse
from datetime import datetime

# 添加项目根目录到路径
project_root = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, project_root)

from config.database import db_manager
from services.init.init_a_stock_market import AStockMarketInitializer
from repositories.a_stock_market_repository import AStockMarketRepository


def setup_logging():
    """设置日志"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='为AStockMarket表中所有股票下载历史数据')
    parser.add_argument('--years', type=int, default=10, help='下载多少年的历史数据 (默认: 10)')
    parser.add_argument('--batch-size', type=int, default=20, help='批处理大小 (默认: 20)')
    parser.add_argument('--auto-confirm', action='store_true', help='自动确认，不询问用户')
    parser.add_argument('--verbose', action='store_true', help='显示详细日志')
    
    args = parser.parse_args()
    
    print(f"📈 开始为所有A股下载{args.years}年历史数据...")
    print("=" * 60)
    
    setup_logging()
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        # 初始化服务
        initializer = AStockMarketInitializer()
        repo = AStockMarketRepository(db_manager)
        
        # 获取统计信息
        total_stocks = repo.get_stock_count(is_active=True)
        print(f"📊 当前活跃股票总数: {total_stocks}")
        
        if total_stocks == 0:
            print("❌ 未找到活跃股票，请先初始化A股市场数据")
            return 1
        
        # 确认是否继续
        if not args.auto_confirm:
            print(f"\n⚠️  即将为 {total_stocks} 只股票下载{args.years}年历史数据")
            print("   这可能需要较长时间，建议在网络稳定时进行")
            
            response = input("\n是否继续？(y/N): ").strip().lower()
            if response not in ['y', 'yes', '是']:
                print("❌ 操作已取消")
                return 0
        
        print("\n🚀 开始下载历史数据...")
        
        # 下载历史数据
        success = initializer.download_historical_data(
            years=args.years,
            batch_size=args.batch_size
        )
        
        if success:
            print("\n✅ 历史数据下载完成！")
            
            # 显示最终统计
            print("\n📊 最终统计信息:")
            print("-" * 40)
            
            # 这里可以添加更详细的统计信息
            # 比如有多少股票成功下载了数据等
            
        else:
            print("\n❌ 历史数据下载失败")
            return 1
            
    except KeyboardInterrupt:
        print("\n⚠️ 操作被用户中断")
        return 130
    except Exception as e:
        print(f"\n❌ 发生错误: {str(e)}")
        logging.exception("下载历史数据时发生异常")
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())