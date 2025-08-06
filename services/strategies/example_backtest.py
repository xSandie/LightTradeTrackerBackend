#!/usr/bin/env python3
"""回测服务使用示例"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from services.strategies import LiftingBacktestService
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def single_stock_backtest_example():
    """单只股票回测示例"""
    print("\n" + "="*60)
    print("单只股票回测示例")
    print("="*60)
    
    # 创建回测服务
    backtest_service = LiftingBacktestService()
    
    # 运行回测
    try:
        result = backtest_service.run_strategy_backtest(
            symbol="000001",  # 平安银行
            market="cn",
            start_date="2024-01-01",
            end_date="2024-12-31",
            initial_capital=100000.0,  # 10万初始资金
            position_size=0.2  # 20%仓位
        )
        
        # 打印结果
        backtest_service.print_backtest_result(result)
        
    except Exception as e:
        print(f"回测失败: {e}")

def multiple_stocks_backtest_example():
    """多只股票回测示例"""
    print("\n" + "="*60)
    print("多只股票回测示例")
    print("="*60)
    
    # 创建回测服务
    backtest_service = LiftingBacktestService()
    
    # 定义股票列表
    stocks = [
        ("000001", "cn"),  # 平安银行
        ("000002", "cn"),  # 万科A
        ("000858", "cn"),  # 五粮液
        ("002230", "cn"),  # 科大讯飞
        ("300033", "cn"),  # 同花顺
    ]
    
    try:
        result = backtest_service.run_multiple_stocks_backtest(
            stocks=stocks,
            start_date="2024-01-01",
            end_date="2024-12-31",
            initial_capital=100000.0,
            position_size=0.1  # 10%仓位
        )
        
        # 打印汇总结果
        print("\n多只股票回测汇总结果:")
        print("-" * 40)
        summary = result['summary_statistics']
        print(f"总股票数: {summary['total_stocks']}")
        print(f"成功回测数: {summary['successful_backtests']}")
        print(f"总交易次数: {summary['total_trades']}")
        print(f"总盈利交易: {summary['total_winning_trades']}")
        print(f"整体胜率: {summary['overall_win_rate']:.1f}%")
        print(f"平均每笔收益: {summary['avg_profit_per_trade']:.2f} 元")
        print(f"总收益: {summary['total_profit']:.2f} 元")
        
        # 打印每只股票的详细结果
        print("\n各股票详细结果:")
        for individual_result in result['individual_results']:
            backtest_service.print_backtest_result(individual_result)
            
    except Exception as e:
        print(f"多股票回测失败: {e}")

def custom_parameters_example():
    """自定义参数回测示例"""
    print("\n" + "="*60)
    print("自定义参数回测示例")
    print("="*60)
    
    # 创建回测服务
    backtest_service = LiftingBacktestService()
    
    try:
        # 加载数据
        data = backtest_service.load_stock_data(
            symbol="000858",  # 五粮液
            market="cn",
            start_date="2024-06-01",
            end_date="2024-12-31"
        )
        
        print(f"\n数据加载成功:")
        print(f"股票代码: 000858 (五粮液)")
        print(f"数据期间: {data['date'].iloc[0].strftime('%Y-%m-%d')} ~ {data['date'].iloc[-1].strftime('%Y-%m-%d')}")
        print(f"数据条数: {len(data)}")
        print(f"价格范围: {data['close'].min():.2f} ~ {data['close'].max():.2f}")
        
        # 运行回测
        result = backtest_service.run_strategy_backtest(
            symbol="000858",
            market="cn",
            start_date="2024-06-01",
            end_date="2024-12-31",
            initial_capital=200000.0,  # 20万初始资金
            position_size=0.3  # 30%仓位
        )
        
        # 打印结果
        backtest_service.print_backtest_result(result)
        
    except Exception as e:
        print(f"自定义参数回测失败: {e}")

if __name__ == "__main__":
    print("回测服务使用示例")
    print("请选择要运行的示例:")
    print("1. 单只股票回测")
    print("2. 多只股票回测")
    print("3. 自定义参数回测")
    print("4. 运行所有示例")
    
    choice = input("\n请输入选择 (1-4): ").strip()
    
    if choice == "1":
        single_stock_backtest_example()
    elif choice == "2":
        multiple_stocks_backtest_example()
    elif choice == "3":
        custom_parameters_example()
    elif choice == "4":
        single_stock_backtest_example()
        multiple_stocks_backtest_example()
        custom_parameters_example()
    else:
        print("无效选择，运行默认示例...")
        single_stock_backtest_example()
    
    print("\n示例运行完成！")