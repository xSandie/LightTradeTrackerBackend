#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
策略运行命令行工具

用于执行回测策略的命令行接口，支持单只股票和多只股票回测。
"""

import argparse
import json
import os
import sys
from datetime import datetime
from typing import List, Optional

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../..'))

from services.strategies import LiftingBacktestService
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def parse_arguments():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description='策略回测命令行工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 单只股票回测
  python run_strategy.py --symbol 000001 --market cn --start 2024-01-01 --end 2024-12-31
  
  # 多只股票回测
  python run_strategy.py --symbols 000001,000002,002230 --market cn --start 2024-01-01 --end 2024-12-31
  
  # 从文件批量回测 (文件在 data/imports/ 目录)
  python run_strategy.py --batch-file example_stocks.txt --market cn
  
  # 自定义参数回测
  python run_strategy.py --symbol 000001 --market cn --capital 200000 --position 0.3 --hold-days 15
  
  # 保存结果到文件 (保存到 data/exports/ 目录)
  python run_strategy.py --symbol 000001 --market cn --output result.json
        """
    )
    
    # 股票参数
    stock_group = parser.add_mutually_exclusive_group(required=True)
    stock_group.add_argument('--symbol', '-s', type=str, help='单只股票代码')
    stock_group.add_argument('--symbols', '-S', type=str, help='多只股票代码，用逗号分隔')
    stock_group.add_argument('--batch-file', '-f', type=str,
                        help='批量回测文件路径，支持 .txt/.csv/.json 格式。如果是相对路径，将从 data/imports/ 目录查找')
    
    parser.add_argument('--market', '-m', type=str, default='cn', 
                       choices=['cn', 'us', 'hk'],
                       help='市场代码 (默认: cn)')
    
    # 时间参数
    parser.add_argument('--start', type=str, default='2016-01-01',
                       help='开始日期 YYYY-MM-DD (默认: 2016-01-01)')
    parser.add_argument('--end', type=str, default='2025-08-04',
                       help='结束日期 YYYY-MM-DD (默认: 2025-08-04)')
    
    # 回测参数
    parser.add_argument('--capital', '-c', type=float, default=100000.0,
                       help='初始资金 (默认: 100000)')
    parser.add_argument('--position', '-p', type=float, default=0.1,
                       help='仓位大小 0-1 (默认: 0.1)')
    
    # 策略参数
    parser.add_argument('--min-points', type=int, default=3,
                       help='最小点数 (默认: 3)')
    parser.add_argument('--window', type=int, default=20,
                       help='窗口大小 (默认: 20)')
    parser.add_argument('--min-gap', type=int, default=2,
                       help='最小间隔 (默认: 2)')
    parser.add_argument('--max-range', type=float, default=0.1,
                       help='最大波动范围 (默认: 0.1)')
    parser.add_argument('--span', type=int, default=2,
                       help='跨度 (默认: 2)')
    parser.add_argument('--hold-days', type=int, default=10,
                       help='持有天数 (默认: 10)')
    
    # 输出参数
    parser.add_argument('--output', '-o', type=str,
                       help='输出文件路径 (JSON格式)。如果是相对路径，将保存到 data/exports/ 目录')
    parser.add_argument('--quiet', '-q', action='store_true',
                       help='静默模式，只输出关键结果')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='详细模式，输出更多信息')
    
    return parser.parse_args()

def validate_arguments(args):
    """验证参数"""
    # 检查股票参数
    if not args.symbol and not args.symbols and not args.batch_file:
        raise ValueError("必须指定股票代码 (--symbol 或 --symbols) 或批量文件 (--batch-file)")
    
    # 确保只指定一种输入方式
    input_methods = sum([bool(args.symbol), bool(args.symbols), bool(args.batch_file)])
    if input_methods > 1:
        raise ValueError("只能指定一种输入方式 (--symbol, --symbols 或 --batch-file)")
    
    # 验证批量文件
    if args.batch_file:
        # 处理批量文件路径
        if not os.path.isabs(args.batch_file):
            # 相对路径，从 data/imports 目录查找
            project_root = os.path.join(os.path.dirname(__file__), '../../..')
            imports_dir = os.path.join(project_root, 'data', 'imports')
            args.batch_file = os.path.join(imports_dir, args.batch_file)
        
        if not os.path.exists(args.batch_file):
            raise ValueError(f"批量文件不存在: {args.batch_file}")
        
        # 检查文件扩展名
        valid_extensions = ['.txt', '.csv', '.json']
        file_ext = os.path.splitext(args.batch_file)[1].lower()
        if file_ext not in valid_extensions:
            raise ValueError(f"不支持的文件格式 {file_ext}，支持的格式: {', '.join(valid_extensions)}")
    
    # 验证日期格式
    if args.start:
        try:
            datetime.strptime(args.start, '%Y-%m-%d')
        except ValueError:
            raise ValueError("开始日期格式错误，应为 YYYY-MM-DD")
    
    if args.end:
        try:
            datetime.strptime(args.end, '%Y-%m-%d')
        except ValueError:
            raise ValueError("结束日期格式错误，应为 YYYY-MM-DD")
    
    # 验证资金和仓位
    if args.capital <= 0:
        raise ValueError("初始资金必须大于0")
    
    if not 0 < args.position <= 1:
        raise ValueError("仓位大小必须在0-1之间")
    
    # 验证策略参数
    if args.min_points < 2:
        raise ValueError("最小点数必须大于等于2")
    
    if args.window < 5:
        raise ValueError("窗口大小必须大于等于5")
    
    if args.hold_days < 0:
        raise ValueError("持有天数必须大于等于0")

def run_single_stock_strategy(args, backtest_service):
    """运行单只股票策略"""
    if not args.quiet:
        print(f"\n开始运行策略: {args.symbol} ({args.market})")
        print("-" * 50)
    
    # 准备策略参数
    strategy_params = {
        'min_points': args.min_points,
        'window': args.window,
        'min_gap': args.min_gap,
        'max_range': args.max_range,
        'span': args.span,
        'hold_days': args.hold_days
    }
    
    result = backtest_service.run_strategy_backtest(
        symbol=args.symbol,
        market=args.market,
        start_date=args.start,
        end_date=args.end,
        initial_capital=args.capital,
        position_size=args.position,
        **strategy_params
    )
    
    if not args.quiet:
        backtest_service.print_backtest_result(result)
    else:
        # 静默模式只输出关键指标
        stats = result['backtest_result']['statistics']
        print(f"{args.symbol}: 交易{stats['total_trades']}次, "
              f"胜率{stats['win_rate']:.1f}%, "
              f"总收益{result['backtest_result']['total_return']:.2f}%")
    
    return result

def run_multiple_stocks_strategy(args, backtest_service):
    """运行多只股票策略"""
    symbols = [s.strip() for s in args.symbols.split(',')]
    stocks = [(symbol, args.market) for symbol in symbols]
    
    if not args.quiet:
        print(f"\n开始运行策略: {len(stocks)} 只股票")
        print("-" * 50)
    
    # 准备策略参数
    strategy_params = {
        'min_points': args.min_points,
        'window': args.window,
        'min_gap': args.min_gap,
        'max_range': args.max_range,
        'span': args.span,
        'hold_days': args.hold_days
    }
    
    results = []
    total_trades = 0
    total_winning = 0
    total_profits = []
    
    for symbol, market in stocks:
        try:
            result = backtest_service.run_strategy_backtest(
                symbol=symbol,
                market=market,
                start_date=args.start,
                end_date=args.end,
                initial_capital=args.capital,
                position_size=args.position,
                **strategy_params
            )
            results.append(result)
            
            # 累计统计
            stats = result['backtest_result']['statistics']
            total_trades += stats['total_trades']
            total_winning += stats['winning_trades']
            
            for trade in result['backtest_result']['trades']:
                total_profits.append(trade['profit'])
                
        except Exception as e:
            if args.verbose:
                print(f"股票 {symbol} 策略运行失败: {e}")
            continue
    
    # 计算汇总统计
    summary_stats = {
        'total_stocks': len(stocks),
        'successful_runs': len(results),
        'total_trades': total_trades,
        'total_winning_trades': total_winning,
        'overall_win_rate': (total_winning / total_trades * 100) if total_trades > 0 else 0,
        'total_profit': sum(total_profits) if total_profits else 0
    }
    
    if not args.quiet:
        # 打印汇总结果
        print("\n多只股票策略运行汇总:")
        print("=" * 40)
        print(f"总股票数: {summary_stats['total_stocks']}")
        print(f"成功运行: {summary_stats['successful_runs']}")
        print(f"总交易次数: {summary_stats['total_trades']}")
        print(f"整体胜率: {summary_stats['overall_win_rate']:.1f}%")
        print(f"总收益: {summary_stats['total_profit']:.2f} 元")
        
        # 打印各股票简要结果
        print("\n各股票结果:")
        print("-" * 60)
        print(f"{'股票':<10} {'交易次数':<10} {'胜率':<12} {'总收益率':<10}")
        print("-" * 60)
        
        # 按总收益率排序（从高到低）
        sorted_results = sorted(results, key=lambda x: x['backtest_result']['total_return'], reverse=True)
        
        for result in sorted_results:
            stats = result['backtest_result']['statistics']
            total_return = result['backtest_result']['total_return']
            print(f"{result['symbol']:<10} {stats['total_trades']:<10} "
                  f"{stats['win_rate']:<8.1f}%{'':<3} {total_return:<8.2f}%")
    else:
        # 静默模式
        print(f"多股票策略: {summary_stats['successful_runs']}/{summary_stats['total_stocks']} 成功, "
              f"总交易{summary_stats['total_trades']}次, "
              f"胜率{summary_stats['overall_win_rate']:.1f}%, "
              f"总收益{summary_stats['total_profit']:.2f}元")
    
    return {
        'individual_results': results,
        'summary_statistics': summary_stats
    }

def save_result_to_file(result, output_path):
    """保存结果到文件"""
    try:
        # 处理输出文件路径
        if not os.path.isabs(output_path):
            # 相对路径，保存到 data/exports 目录
            project_root = os.path.join(os.path.dirname(__file__), '../../..')
            exports_dir = os.path.join(project_root, 'data', 'exports')
            output_path = os.path.join(exports_dir, output_path)
        
        # 确保输出目录存在
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        # 转换日期对象为字符串
        def convert_dates(obj):
            if isinstance(obj, dict):
                return {k: convert_dates(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_dates(item) for item in obj]
            elif hasattr(obj, 'strftime'):
                return obj.strftime('%Y-%m-%d')
            else:
                return obj
        
        result_json = convert_dates(result)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result_json, f, ensure_ascii=False, indent=2)
        
        print(f"\n结果已保存到: {output_path}")
        
    except Exception as e:
        print(f"保存结果失败: {e}")

def main():
    """主函数"""
    try:
        # 解析参数
        args = parse_arguments()
        validate_arguments(args)
        
        # 创建策略服务
        backtest_service = LiftingBacktestService()
        
        # 运行回测
        if args.symbol:
            result = run_single_stock_strategy(args, backtest_service)
        elif args.symbols:
            result = run_multiple_stocks_strategy(args, backtest_service)
        elif args.batch_file:
            result = run_batch_from_file(args, backtest_service)
        else:
            print("错误: 未指定有效的输入方式")
            sys.exit(1)
        
        # 保存结果
        if args.output:
            save_result_to_file(result, args.output)
        
        if not args.quiet:
            print("\n策略运行完成！")
        
    except KeyboardInterrupt:
        print("\n用户中断操作")
        sys.exit(1)
    except Exception as e:
        print(f"策略运行失败: {e}")
        if args.verbose if 'args' in locals() else False:
            import traceback
            traceback.print_exc()
        sys.exit(1)

def run_batch_from_file(args, backtest_service):
    """从文件读取股票列表进行批量回测"""
    try:
        # 读取文件内容
        with open(args.batch_file, 'r', encoding='utf-8') as f:
            content = f.read().strip()
        
        # 支持多种文件格式
        stocks = []
        
        if args.batch_file.endswith('.json'):
            # JSON格式文件
            data = json.loads(content)
            if isinstance(data, list):
                # 简单列表格式: ["000001", "000002", ...]
                stocks = [(symbol, args.market) for symbol in data]
            elif isinstance(data, dict):
                # 字典格式: {"symbol": "market", ...} 或 {"stocks": [{"symbol": "000001", "market": "cn"}, ...]}
                if 'stocks' in data:
                    for item in data['stocks']:
                        symbol = item.get('symbol')
                        market = item.get('market', args.market)
                        if symbol:
                            stocks.append((symbol, market))
                else:
                    for symbol, market in data.items():
                        stocks.append((symbol, market or args.market))
        
        elif args.batch_file.endswith('.csv'):
            # CSV格式文件
            lines = content.split('\n')
            for line in lines:
                line = line.strip()
                if line and not line.startswith('#'):  # 跳过空行和注释
                    parts = line.split(',')
                    symbol = parts[0].strip()
                    market = parts[1].strip() if len(parts) > 1 else args.market
                    if symbol:
                        stocks.append((symbol, market))
        
        else:
            # 纯文本格式，每行一个股票代码
            lines = content.split('\n')
            for line in lines:
                symbol = line.strip()
                if symbol and not symbol.startswith('#'):  # 跳过空行和注释
                    stocks.append((symbol, args.market))
        
        if not stocks:
            print(f"错误: 文件 {args.batch_file} 中未找到有效的股票代码")
            return None
        
        if not args.quiet:
            print(f"\n从文件读取到 {len(stocks)} 只股票")
            print(f"文件: {args.batch_file}")
            print("-" * 50)
        
        # 准备策略参数
        strategy_params = {
            'min_points': args.min_points,
            'window': args.window,
            'min_gap': args.min_gap,
            'max_range': args.max_range,
            'span': args.span,
            'hold_days': args.hold_days
        }
        
        results = []
        total_trades = 0
        total_winning = 0
        total_profits = []
        failed_stocks = []
        
        for i, (symbol, market) in enumerate(stocks, 1):
            try:
                if not args.quiet:
                    print(f"\n[{i}/{len(stocks)}] 处理股票: {symbol} ({market})")
                
                result = backtest_service.run_strategy_backtest(
                    symbol=symbol,
                    market=market,
                    start_date=args.start,
                    end_date=args.end,
                    initial_capital=args.capital,
                    position_size=args.position,
                    **strategy_params
                )
                results.append(result)
                
                # 累计统计
                stats = result['backtest_result']['statistics']
                total_trades += stats['total_trades']
                total_winning += stats['winning_trades']
                
                for trade in result['backtest_result']['trades']:
                    total_profits.append(trade['profit'])
                
                if not args.quiet:
                    print(f"  交易: {stats['total_trades']}次, 胜率: {stats['win_rate']:.1f}%, 收益: {result['backtest_result']['total_return']:.2f}%")
                    
            except Exception as e:
                failed_stocks.append((symbol, market, str(e)))
                if args.verbose:
                    print(f"  股票 {symbol} ({market}) 处理失败: {e}")
                continue
        
        # 计算汇总统计
        summary_stats = {
            'total_stocks': len(stocks),
            'successful_runs': len(results),
            'failed_runs': len(failed_stocks),
            'total_trades': total_trades,
            'total_winning_trades': total_winning,
            'overall_win_rate': (total_winning / total_trades * 100) if total_trades > 0 else 0,
            'total_profit': sum(total_profits) if total_profits else 0,
            'batch_file': args.batch_file
        }
        
        if not args.quiet:
            # 打印汇总结果
            print("\n" + "=" * 60)
            print("批量回测汇总结果")
            print("=" * 60)
            print(f"文件: {args.batch_file}")
            print(f"总股票数: {summary_stats['total_stocks']}")
            print(f"成功处理: {summary_stats['successful_runs']}")
            print(f"处理失败: {summary_stats['failed_runs']}")
            print(f"总交易次数: {summary_stats['total_trades']}")
            print(f"整体胜率: {summary_stats['overall_win_rate']:.1f}%")
            print(f"总收益: {summary_stats['total_profit']:.2f} 元")
            
            # 显示失败的股票
            if failed_stocks and args.verbose:
                print("\n处理失败的股票:")
                print("-" * 40)
                for symbol, market, error in failed_stocks:
                    print(f"  {symbol} ({market}): {error}")
            
            # 打印成功股票的简要结果
            if results:
                print("\n成功处理的股票结果:")
                print("-" * 70)
                print(f"{'股票':<10} {'市场':<6} {'交易次数':<10} {'胜率':<12} {'总收益率':<10}")
                print("-" * 70)
                
                # 按总收益率排序（从高到低）
                sorted_results = sorted(results, key=lambda x: x['backtest_result']['total_return'], reverse=True)
                
                for result in sorted_results:
                    stats = result['backtest_result']['statistics']
                    total_return = result['backtest_result']['total_return']
                    print(f"{result['symbol']:<10} {result['market']:<6} {stats['total_trades']:<10} "
                          f"{stats['win_rate']:<8.1f}%{'':<3} {total_return:<8.2f}%")
        else:
            # 静默模式
            print(f"批量回测完成: {summary_stats['successful_runs']}/{summary_stats['total_stocks']} 成功, "
                  f"总交易{summary_stats['total_trades']}次, "
                  f"胜率{summary_stats['overall_win_rate']:.1f}%, "
                  f"总收益{summary_stats['total_profit']:.2f}元")
        
        return {
            'individual_results': results,
            'summary_statistics': summary_stats,
            'failed_stocks': failed_stocks
        }
        
    except FileNotFoundError:
        print(f"错误: 找不到文件 {args.batch_file}")
        return None
    except json.JSONDecodeError as e:
        print(f"错误: JSON文件格式错误 - {e}")
        return None
    except Exception as e:
        print(f"错误: 读取文件失败 - {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return None

if __name__ == "__main__":
    main()