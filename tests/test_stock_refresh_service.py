#!/usr/bin/env python3
"""测试重构后的 StockRefreshService"""

import sys
import os
from datetime import datetime, timedelta

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.stock_refresh_service import StockRefreshService


def test_refresh_with_date_range():
    """测试使用日期范围刷新股票数据"""
    print("=" * 60)
    print("测试 StockRefreshService 日期范围刷新功能")
    print("=" * 60)
    
    # 创建服务实例
    service = StockRefreshService()
    
    # 测试参数
    symbol = 'AAPL'
    market = 'us'
    start_date = '2024-12-01'
    end_date = '2024-12-10'
    
    print(f"\n1. 测试指定日期范围刷新: {symbol} ({market})")
    print(f"   日期范围: {start_date} ~ {end_date}")
    
    try:
        # 使用新的 range 模式
        result = service.refresh_stock_data(
            symbol=symbol,
            market=market,
            mode='range',
            start_date=start_date,
            end_date=end_date
        )
        
        print(f"   结果: {'成功' if result['success'] else '失败'}")
        print(f"   消息: {result['message']}")
        if result['success']:
            print(f"   新增记录: {result['records_added']}")
            print(f"   更新记录: {result['records_updated']}")
            print(f"   最新日期: {result['latest_date']}")
            print(f"   耗时: {result['duration_seconds']:.2f} 秒")
        
    except Exception as e:
        print(f"   错误: {str(e)}")
    
    print(f"\n2. 测试增量刷新: {symbol} ({market})")
    print(f"   模式: incremental, 追溯天数: 5")
    
    try:
        # 测试增量刷新
        result = service.refresh_stock_data(
            symbol=symbol,
            market=market,
            mode='incremental',
            days_back=5
        )
        
        print(f"   结果: {'成功' if result['success'] else '失败'}")
        print(f"   消息: {result['message']}")
        if result['success']:
            print(f"   新增记录: {result['records_added']}")
            print(f"   更新记录: {result['records_updated']}")
            print(f"   最新日期: {result['latest_date']}")
        
    except Exception as e:
        print(f"   错误: {str(e)}")
    
    print(f"\n3. 测试A股日期范围刷新: 000001 (cn)")
    print(f"   日期范围: {start_date} ~ {end_date}")
    
    try:
        # 测试A股
        result = service.refresh_stock_data(
            symbol='000001',
            market='cn',
            mode='range',
            start_date=start_date,
            end_date=end_date
        )
        
        print(f"   结果: {'成功' if result['success'] else '失败'}")
        print(f"   消息: {result['message']}")
        if result['success']:
            print(f"   新增记录: {result['records_added']}")
            print(f"   更新记录: {result['records_updated']}")
            print(f"   最新日期: {result['latest_date']}")
        
    except Exception as e:
        print(f"   错误: {str(e)}")
    
    print(f"\n4. 测试批量刷新")
    stock_list = [('AAPL', 'us'), ('000001', 'cn')]
    print(f"   股票列表: {stock_list}")
    print(f"   日期范围: {start_date} ~ {end_date}")
    
    try:
        # 测试批量刷新
        results = service.batch_refresh_stocks(
            stock_list=stock_list,
            mode='range',
            start_date=start_date,
            end_date=end_date
        )
        
        print(f"   批量刷新完成，处理了 {len(results)} 只股票")
        for result in results:
            status = '成功' if result['success'] else '失败'
            print(f"   - {result['symbol']} ({result['market']}): {status}")
            if result['success']:
                print(f"     新增: {result.get('records_added', 0)}, 更新: {result.get('records_updated', 0)}")
        
    except Exception as e:
        print(f"   错误: {str(e)}")
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)


def test_refresh_status():
    """测试获取刷新状态"""
    print("\n测试获取刷新状态功能")
    print("-" * 40)
    
    service = StockRefreshService()
    
    test_stocks = [('AAPL', 'us'), ('000001', 'cn')]
    
    for symbol, market in test_stocks:
        try:
            status = service.get_refresh_status(symbol, market)
            print(f"\n{symbol} ({market}):")
            print(f"  有数据: {status.get('has_data', False)}")
            if status.get('has_data'):
                print(f"  总记录数: {status.get('total_records', 0)}")
                print(f"  最新日期: {status.get('latest_date', 'N/A')}")
                print(f"  落后天数: {status.get('days_behind', 'N/A')}")
                print(f"  需要更新: {status.get('needs_update', False)}")
                print(f"  数据质量: {status.get('data_quality', 'unknown')}")
            else:
                print(f"  消息: {status.get('message', 'N/A')}")
        except Exception as e:
            print(f"  错误: {str(e)}")


if __name__ == '__main__':
    test_refresh_with_date_range()
    test_refresh_status()