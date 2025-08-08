#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试A股市场初始化功能

这个脚本用于测试A股市场初始化功能，包括：
1. 测试获取A股股票列表
2. 测试创建A股市场表
3. 测试初始化少量股票数据
"""

import sys
import os
import logging
from datetime import datetime, timedelta

# 添加项目根目录到路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__)))
sys.path.insert(0, project_root)

from config.database import db_manager
from core.models import AStockMarket
from services.init.init_a_stock_market import AStockMarketInitializer
from repositories.a_stock_market_repository import AStockMarketRepository


def test_get_stock_list():
    """测试获取A股股票列表"""
    print("\n=== 测试获取A股股票列表 ===")
    
    try:
        initializer = AStockMarketInitializer()
        stocks = initializer.get_all_a_stock_list()
        
        if stocks:
            print(f"✅ 成功获取A股股票列表，共 {len(stocks)} 只股票")
            print("\n前10只股票示例:")
            for i, stock in enumerate(stocks[:10]):
                print(f"{i+1:2d}. {stock['symbol']} - {stock['name']} ({stock['exchange']})")
            return True
        else:
            print("❌ 未获取到A股股票列表")
            return False
            
    except Exception as e:
        print(f"❌ 获取A股股票列表失败: {str(e)}")
        return False


def test_create_tables():
    """测试创建数据库表"""
    print("\n=== 测试创建数据库表 ===")
    
    try:
        db_manager.create_tables()
        print("✅ 数据库表创建成功")
        return True
    except Exception as e:
        print(f"❌ 创建数据库表失败: {str(e)}")
        return False


def test_init_sample_stocks():
    """测试初始化少量股票数据"""
    print("\n=== 测试初始化少量股票数据 ===")
    
    try:
        initializer = AStockMarketInitializer()
        
        # 获取前20只股票进行测试
        all_stocks = initializer.get_all_a_stock_list()
        if not all_stocks:
            print("❌ 无法获取股票列表")
            return False
        
        sample_stocks = all_stocks[:20]  # 只取前20只进行测试
        print(f"准备初始化 {len(sample_stocks)} 只股票...")
        
        success_count = 0
        
        with db_manager.get_session() as session:
            for i, stock in enumerate(sample_stocks):
                try:
                    # 检查是否已存在
                    existing = session.query(AStockMarket).filter_by(symbol=stock['symbol']).first()
                    if existing:
                        print(f"{i+1:2d}. {stock['symbol']} - 已存在，跳过")
                        continue
                    
                    # 获取详细信息
                    detail_info = initializer.get_stock_detail_info(stock['symbol'])
                    
                    # 创建股票记录
                    a_stock = AStockMarket(
                        symbol=stock['symbol'],
                        name=stock['name'],
                        industry=detail_info.get('industry'),
                        listing_date=initializer._parse_date(detail_info.get('listing_date')),
                        total_share=detail_info.get('total_share'),
                        market_cap=detail_info.get('market_cap'),
                        exchange=stock['exchange'],
                        is_active=True
                    )
                    
                    session.add(a_stock)
                    session.commit()
                    
                    success_count += 1
                    print(f"{i+1:2d}. {stock['symbol']} - {stock['name']} ✅")
                    
                except Exception as e:
                    print(f"{i+1:2d}. {stock['symbol']} - 失败: {str(e)}")
                    session.rollback()
                    continue
        
        print(f"\n✅ 成功初始化 {success_count}/{len(sample_stocks)} 只股票")
        return success_count > 0
        
    except Exception as e:
        print(f"❌ 初始化股票数据失败: {str(e)}")
        return False


def test_repository_operations():
    """测试仓储操作"""
    print("\n=== 测试仓储操作 ===")
    
    try:
        repo = AStockMarketRepository(db_manager)
        
        # 测试获取股票总数
        count = repo.get_stock_count()
        print(f"✅ 股票总数: {count}")
        
        if count > 0:
            # 测试获取所有股票
            stocks = repo.get_all_stocks()
            print(f"✅ 获取所有股票: {len(stocks)} 只")
            
            if stocks:
                # 测试获取单个股票
                first_stock = stocks[0]
                stock_detail = repo.get_stock_by_symbol(first_stock.symbol)
                if stock_detail:
                    print(f"✅ 获取股票详情: {stock_detail.symbol} - {stock_detail.name}")
                
                # 测试搜索功能
                search_results = repo.search_stocks(first_stock.symbol[:2])
                print(f"✅ 搜索功能: 找到 {len(search_results)} 只股票")
            
            # 测试获取行业列表
            industries = repo.get_industries()
            print(f"✅ 行业列表: {len(industries)} 个行业")
            if industries:
                print(f"   示例行业: {', '.join(industries[:5])}")
            
            # 测试获取交易所列表
            exchanges = repo.get_exchanges()
            print(f"✅ 交易所列表: {exchanges}")
            
            # 测试行业统计
            industry_stats = repo.get_industry_stats()
            print(f"✅ 行业统计: {len(industry_stats)} 个行业")
            if industry_stats:
                print("   前5个行业:")
                for stat in industry_stats[:5]:
                    print(f"     {stat['industry']}: {stat['count']} 只股票")
        
        return True
        
    except Exception as e:
        print(f"❌ 仓储操作测试失败: {str(e)}")
        return False


def test_download_sample_data():
    """测试下载少量历史数据"""
    print("\n=== 测试下载少量历史数据 ===")
    
    try:
        repo = AStockMarketRepository(db_manager)
        stocks = repo.get_all_stocks()
        
        if not stocks:
            print("❌ 没有找到股票数据")
            return False
        
        # 只测试前3只股票
        test_stocks = stocks[:3]
        print(f"准备下载 {len(test_stocks)} 只股票的历史数据...")
        
        initializer = AStockMarketInitializer()
        
        # 下载最近1年的数据进行测试
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=365)
        
        start_date_str = start_date.strftime('%Y-%m-%d')
        end_date_str = end_date.strftime('%Y-%m-%d')
        
        success_count = 0
        
        for i, stock in enumerate(test_stocks):
            try:
                print(f"{i+1}. 下载 {stock.symbol} ({stock.name}) 的历史数据...")
                
                from utils.data_fetcher import fetch_stock_data_with_date_range
                
                df = fetch_stock_data_with_date_range(
                    symbol=stock.symbol,
                    market='cn',
                    start_date=start_date_str,
                    end_date=end_date_str
                )
                
                if not df.empty:
                    # 保存到数据库
                    initializer._save_stock_data_to_db(stock.symbol, 'cn', df)
                    success_count += 1
                    print(f"   ✅ 成功下载 {len(df)} 条数据")
                else:
                    print(f"   ⚠️ 未获取到数据")
                
            except Exception as e:
                print(f"   ❌ 下载失败: {str(e)}")
                continue
        
        print(f"\n✅ 成功下载 {success_count}/{len(test_stocks)} 只股票的历史数据")
        return success_count > 0
        
    except Exception as e:
        print(f"❌ 下载历史数据测试失败: {str(e)}")
        return False


def main():
    """主测试函数"""
    print("🚀 开始A股市场初始化功能测试")
    print("=" * 50)
    
    # 配置日志
    logging.basicConfig(
        level=logging.WARNING,  # 只显示警告和错误
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    test_results = []
    
    # 1. 测试获取股票列表
    test_results.append(test_get_stock_list())
    
    # 2. 测试创建表
    test_results.append(test_create_tables())
    
    # 3. 测试初始化少量股票
    test_results.append(test_init_sample_stocks())
    
    # 4. 测试仓储操作
    test_results.append(test_repository_operations())
    
    # 5. 测试下载历史数据
    test_results.append(test_download_sample_data())
    
    # 总结
    print("\n" + "=" * 50)
    print("📊 测试结果总结:")
    
    test_names = [
        "获取A股股票列表",
        "创建数据库表",
        "初始化股票数据",
        "仓储操作",
        "下载历史数据"
    ]
    
    passed = 0
    for i, (name, result) in enumerate(zip(test_names, test_results)):
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{i+1}. {name}: {status}")
        if result:
            passed += 1
    
    print(f"\n总体结果: {passed}/{len(test_results)} 项测试通过")
    
    if passed == len(test_results):
        print("\n🎉 所有测试通过！A股市场初始化功能正常")
        return 0
    else:
        print("\n⚠️ 部分测试失败，请检查相关功能")
        return 1


if __name__ == "__main__":
    exit(main())