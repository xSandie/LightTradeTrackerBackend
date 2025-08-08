#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股市场管理CLI工具

提供A股市场数据的命令行管理功能，包括：
1. 初始化A股市场数据
2. 更新A股市场数据
3. 查询A股市场统计信息
4. 下载历史数据
"""

import sys
import os
import argparse
import logging
from datetime import datetime, timedelta

# 添加项目根目录到路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from config.database import db_manager
from services.init.init_a_stock_market import AStockMarketInitializer
from repositories.a_stock_market_repository import AStockMarketRepository


def setup_logging(verbose: bool = False):
    """设置日志"""
    level = logging.INFO if verbose else logging.WARNING
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )


def init_market_data(args):
    """初始化A股市场数据"""
    print("🚀 开始初始化A股市场数据...")
    
    try:
        initializer = AStockMarketInitializer()
        
        # 运行完整初始化
        success = initializer.run_full_initialization(years=args.years)
        
        if success:
            print("\n✅ A股市场数据初始化完成！")
            
            # 显示统计信息
            repo = AStockMarketRepository(db_manager)
            count = repo.get_stock_count()
            print(f"📊 总共初始化了 {count} 只A股股票")
            
            exchanges = repo.get_exchanges()
            print(f"📈 涵盖交易所: {', '.join(exchanges)}")
            
        else:
            print("\n❌ A股市场数据初始化失败")
            return 1
            
    except Exception as e:
        print(f"\n❌ 初始化过程中发生错误: {str(e)}")
        return 1
    
    return 0


def update_market_data(args):
    """更新A股市场数据"""
    print("🔄 开始更新A股市场数据...")
    
    try:
        initializer = AStockMarketInitializer()
        
        # 更新股票列表
        print("1. 更新股票列表...")
        success = initializer.init_a_stock_market_table(batch_size=args.batch_size, force=args.force)
        
        if not success:
            print("❌ 更新股票列表失败")
            return 1
        
        # 如果需要更新历史数据
        if args.update_history:
            print("2. 更新历史数据...")
            success = initializer.download_historical_data(
                years=args.years, 
                batch_size=args.batch_size
            )
            
            if not success:
                print("❌ 更新历史数据失败")
                return 1
        
        print("\n✅ A股市场数据更新完成！")
        
    except Exception as e:
        print(f"\n❌ 更新过程中发生错误: {str(e)}")
        return 1
    
    return 0


def show_stats(args):
    """显示A股市场统计信息"""
    print("📊 A股市场统计信息")
    print("=" * 50)
    
    try:
        repo = AStockMarketRepository(db_manager)
        
        # 基本统计
        total_count = repo.get_stock_count(is_active=False)
        active_count = repo.get_stock_count(is_active=True)
        
        print(f"📈 股票总数: {total_count}")
        print(f"📈 活跃股票: {active_count}")
        print(f"📈 停牌股票: {total_count - active_count}")
        
        # 交易所分布
        exchanges = repo.get_exchanges()
        print(f"\n🏢 交易所: {', '.join(exchanges)}")
        
        for exchange in exchanges:
            exchange_stocks = repo.get_stocks_by_exchange(exchange)
            print(f"   {exchange}: {len(exchange_stocks)} 只股票")
        
        # 行业分布
        industry_stats = repo.get_industry_stats()
        if industry_stats:
            print(f"\n🏭 行业分布 (前10个):")
            for i, stat in enumerate(industry_stats[:10]):
                print(f"   {i+1:2d}. {stat['industry']}: {stat['count']} 只股票")
        else:
            print("\n🏭 暂无行业信息")
        
        # 数据库信息
        db_info = db_manager.get_database_info()
        print(f"\n💾 数据库信息:")
        print(f"   文件大小: {db_info.get('file_size_mb', 0):.2f} MB")
        print(f"   表数量: {db_info.get('table_count', 0)}")
        
    except Exception as e:
        print(f"❌ 获取统计信息失败: {str(e)}")
        return 1
    
    return 0


def download_history(args):
    """下载历史数据"""
    print(f"📥 开始下载最近 {args.years} 年的历史数据...")
    
    try:
        initializer = AStockMarketInitializer()
        
        success = initializer.download_historical_data(
            years=args.years,
            batch_size=args.batch_size
        )
        
        if success:
            print("\n✅ 历史数据下载完成！")
        else:
            print("\n❌ 历史数据下载失败")
            return 1
            
    except Exception as e:
        print(f"\n❌ 下载过程中发生错误: {str(e)}")
        return 1
    
    return 0


def search_stocks(args):
    """搜索股票"""
    print(f"🔍 搜索股票: {args.keyword}")
    print("=" * 50)
    
    try:
        repo = AStockMarketRepository(db_manager)
        
        stocks = repo.search_stocks(args.keyword, is_active=not args.include_inactive)
        
        if not stocks:
            print("❌ 未找到匹配的股票")
            return 0
        
        print(f"📈 找到 {len(stocks)} 只股票:")
        print()
        
        for i, stock in enumerate(stocks[:args.limit]):
            status = "✅" if stock.is_active else "⏸️"
            industry = stock.industry or "未知"
            print(f"{i+1:3d}. {status} {stock.symbol} - {stock.name}")
            print(f"      行业: {industry} | 交易所: {stock.exchange}")
            if stock.listing_date:
                print(f"      上市日期: {stock.listing_date}")
            print()
        
        if len(stocks) > args.limit:
            print(f"... 还有 {len(stocks) - args.limit} 只股票未显示")
        
    except Exception as e:
        print(f"❌ 搜索失败: {str(e)}")
        return 1
    
    return 0


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="A股市场管理CLI工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  %(prog)s init --years 10                    # 初始化A股数据，下载10年历史数据
  %(prog)s update --update-history            # 更新股票列表和历史数据
  %(prog)s update --force                     # 强制刷新股票列表，忽略时间检查
  %(prog)s stats                              # 显示统计信息
  %(prog)s download --years 5                 # 下载5年历史数据
  %(prog)s search 平安                        # 搜索包含"平安"的股票
        """
    )
    
    parser.add_argument('-v', '--verbose', action='store_true', help='显示详细日志')
    
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    # 初始化命令
    init_parser = subparsers.add_parser('init', help='初始化A股市场数据')
    init_parser.add_argument('--years', type=int, default=10, help='下载历史数据的年数 (默认: 10)')
    init_parser.set_defaults(func=init_market_data)
    
    # 更新命令
    update_parser = subparsers.add_parser('update', help='更新A股市场数据')
    update_parser.add_argument('--update-history', action='store_true', help='同时更新历史数据')
    update_parser.add_argument('--years', type=int, default=1, help='更新历史数据的年数 (默认: 1)')
    update_parser.add_argument('--batch-size', type=int, default=50, help='批处理大小 (默认: 50)')
    update_parser.add_argument('--force', action='store_true', help='强制刷新股票列表，忽略时间检查')
    update_parser.set_defaults(func=update_market_data)
    
    # 统计命令
    stats_parser = subparsers.add_parser('stats', help='显示统计信息')
    stats_parser.set_defaults(func=show_stats)
    
    # 下载命令
    download_parser = subparsers.add_parser('download', help='下载历史数据')
    download_parser.add_argument('--years', type=int, default=1, help='下载历史数据的年数 (默认: 1)')
    download_parser.add_argument('--batch-size', type=int, default=20, help='批处理大小 (默认: 20)')
    download_parser.set_defaults(func=download_history)
    
    # 搜索命令
    search_parser = subparsers.add_parser('search', help='搜索股票')
    search_parser.add_argument('keyword', help='搜索关键词 (股票代码或名称)')
    search_parser.add_argument('--limit', type=int, default=20, help='显示结果数量限制 (默认: 20)')
    search_parser.add_argument('--include-inactive', action='store_true', help='包含停牌股票')
    search_parser.set_defaults(func=search_stocks)
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    # 设置日志
    setup_logging(args.verbose)
    
    # 执行命令
    try:
        return args.func(args)
    except KeyboardInterrupt:
        print("\n⚠️ 操作被用户中断")
        return 130
    except Exception as e:
        print(f"\n❌ 发生未预期的错误: {str(e)}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == '__main__':
    exit(main())