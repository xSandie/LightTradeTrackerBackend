#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
涨停板扫描命令

扫描所有A股，找出今日接近涨停或已经涨停的股票。
涨停板通常是10%的涨幅（ST股票为5%）。
"""

import os
import sys
import json
import csv
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from cli.commands.scan.base_scan_command import BaseScanCommand
from config.settings import settings
from indicators.two_day_gain import TwoDayGainIndicator
from models.scan_interface import ScanResult, StockInfo
from models.scan_result_factory import ScanResultFactory
from utils import format_utils


class LimitUpScanResultItem:
    """涨停板扫描结果项"""
    
    def __init__(self, stock_info: StockInfo, current_price: float, 
                 prev_price: float, gain_pct: float, gain_amount: float,
                 signal_strength: float, is_limit_up: bool, trade_date: str,
                 prev_date: str, recommendation: str, target_gain_pct: float,
                 min_gain_pct: float, max_gain_pct: float):
        self.stock_info = stock_info
        self.current_price = current_price
        self.prev_price = prev_price
        self.gain_pct = gain_pct
        self.gain_amount = gain_amount
        self.signal_strength = signal_strength
        self.is_limit_up = is_limit_up
        self.trade_date = trade_date
        self.prev_date = prev_date
        self.recommendation = recommendation
        self.target_gain_pct = target_gain_pct
        self.min_gain_pct = min_gain_pct
        self.max_gain_pct = max_gain_pct
    
    def get_signal_count(self) -> int:
        """获取信号数量"""
        return 1  # 每个符合条件的股票算作1个信号
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        signal_name = "涨停/接近涨停"
        
        base_dict = {
            # --- 标准统一字段 ---
            'symbol': self.stock_info.symbol,
            'name': self.stock_info.name,
            'market': self.stock_info.market,
            'stock_name': self.stock_info.name,
            'price': self.current_price,
            'signal_date': self.trade_date,
            'signal_type': 'BUY',
            'signal_name': signal_name,
            
            # --- 原有特有字段 (保持兼容) ---
            'current_price': self.current_price,
            'prev_price': self.prev_price,
            'gain_pct': self.gain_pct,
            'gain_amount': self.gain_amount,
            'signal_strength': self.signal_strength,
            'is_limit_up': self.is_limit_up,
            'trade_date': self.trade_date,
            'prev_date': self.prev_date,
            'recommendation': self.recommendation,
            'target_gain_pct': self.target_gain_pct,
            'min_gain_pct': self.min_gain_pct,
            'max_gain_pct': self.max_gain_pct
        }
        
        base_dict['details'] = {
            'prev_price': self.prev_price,
            'gain_pct': self.gain_pct,
            'gain_amount': self.gain_amount,
            'signal_strength': self.signal_strength,
            'is_limit_up': self.is_limit_up,
            'trade_date': self.trade_date,
            'prev_date': self.prev_date,
            'recommendation': self.recommendation,
            'target_gain_pct': self.target_gain_pct,
            'min_gain_pct': self.min_gain_pct,
            'max_gain_pct': self.max_gain_pct
        }
        
        return base_dict


class LimitUpScanParameters:
    """涨停板扫描参数"""
    
    def __init__(self, min_gain_pct: float = 9.5, max_gain_pct: float = 11.0,
                 min_price: float = 5.0, max_price: float = 100.0,
                 exclude_st: bool = True, target_gain_pct: float = 10.0,
                 source: Optional[str] = None, market: Optional[str] = None,
                 refresh_data: bool = True, scan_scope: str = 'all'):
        self.min_gain_pct = min_gain_pct
        self.max_gain_pct = max_gain_pct
        self.min_price = min_price
        self.max_price = max_price
        self.exclude_st = exclude_st
        self.target_gain_pct = target_gain_pct
        self.source = source
        self.market = market
        self.refresh_data = refresh_data
        self.scan_scope = scan_scope
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'min_gain_pct': self.min_gain_pct,
            'max_gain_pct': self.max_gain_pct,
            'min_price': self.min_price,
            'max_price': self.max_price,
            'exclude_st': self.exclude_st,
            'target_gain_pct': self.target_gain_pct,
            'source': self.source,
            'market': self.market,
            'refresh_data': self.refresh_data,
            'scan_scope': self.scan_scope
        }


class LimitUpScanCommand(BaseScanCommand):
    """涨停板扫描命令类"""
    
    def _setup_indicators(self) -> None:
        """设置涨停板技术指标实例"""
        self.indicator = TwoDayGainIndicator()
    
    def _get_scan_parameters(self, **kwargs) -> Dict[str, Any]:
        """获取扫描参数"""
        return LimitUpScanParameters(
            min_gain_pct=kwargs.get('min_gain_pct', 9.5),
            max_gain_pct=kwargs.get('max_gain_pct', 11.0),
            min_price=kwargs.get('min_price', 0.5),
            max_price=kwargs.get('max_price', 1000.0),
            exclude_st=kwargs.get('exclude_st', True),
            target_gain_pct=kwargs.get('target_gain_pct', 10.0),
            source=kwargs.get('source'),
            market=kwargs.get('market'),
            refresh_data=kwargs.get('refresh_data', True),
            scan_scope=kwargs.get('scan_scope', 'all')
        )

    def _scan_single_stock(self, stock: Dict[str, Any], data, **kwargs) -> Any:
        scan_params = self._get_scan_parameters(**kwargs)
        min_gain_pct = scan_params.min_gain_pct
        max_gain_pct = scan_params.max_gain_pct
        min_price = scan_params.min_price
        max_price = scan_params.max_price
        exclude_st = scan_params.exclude_st
        target_gain_pct = scan_params.target_gain_pct

        stock_name = stock.get('name') or ''
        if exclude_st and ('ST' in stock_name or 'st' in stock_name.lower()):
            return None

        result = self.indicator.analyze_stock(
            symbol=stock['symbol'],
            market=stock['market'],
            data=data,
            curr_day_limit_threshold=min_gain_pct,
            prev_day_limit_threshold=min_gain_pct,
        )

        if not result.get('data_sufficient', False):
            return None

        curr_close = float(result.get('curr_close', 0) or 0)
        prev_close = float(result.get('prev_close', 0) or 0)
        curr_day_gain_pct = float(result.get('curr_day_gain_pct', 0) or 0)

        if not (min_gain_pct <= curr_day_gain_pct <= max_gain_pct and min_price <= curr_close <= max_price):
            return None

        return {
            'symbol': stock['symbol'],
            'market': stock['market'],
            'name': stock_name,
            'source': stock.get('source'),
            'current_price': curr_close,
            'prev_price': prev_close,
            'gain_pct': curr_day_gain_pct,
            'gain_amount': float(result.get('curr_day_gain_amount', 0) or 0),
            'signal_strength': float(result.get('signal_strength', 0) or 0),
            'is_limit_up': curr_day_gain_pct >= 9.9,
            'trade_date': result.get('curr_date'),
            'prev_date': result.get('prev_date'),
            'recommendation': result.get('recommendation'),
            'target_gain_pct': target_gain_pct,
            'min_gain_pct': min_gain_pct,
            'max_gain_pct': max_gain_pct,
        }
    
    def _scan_stocks(self, stocks: List[Dict[str, Any]], **kwargs) -> List[Any]:
        """执行具体的股票扫描逻辑"""
        # 获取扫描参数对象
        scan_params = self._get_scan_parameters(**kwargs)
        min_gain_pct = scan_params.min_gain_pct
        max_gain_pct = scan_params.max_gain_pct
        min_price = scan_params.min_price
        max_price = scan_params.max_price
        exclude_st = scan_params.exclude_st
        target_gain_pct = scan_params.target_gain_pct
        
        qualified_stocks = []
        total_stocks = len(stocks)
        
        print(f"\n3. 开始扫描涨停板股票（涨幅范围: {min_gain_pct:.1f}%-{max_gain_pct:.1f}%）...")
        
        for i, stock in enumerate(stocks, 1):
            print(f"  [{i}/{total_stocks}] 分析 {stock['symbol']} ({stock['market']}) {stock['name']}...", end="")
            
            try:
                # 排除ST股票
                if exclude_st and ('ST' in stock['name'] or 'st' in stock['name'].lower()):
                    print(f"\n    - 跳过ST股票")
                    continue
                
                data = self._get_stock_data(stock['symbol'], stock['market'], force_update=kwargs.get('force_update', False))
                if data is None or getattr(data, "empty", False):
                    print(f"\n    - 数据为空")
                    continue

                result = self.indicator.analyze_stock(
                    symbol=stock['symbol'],
                    market=stock['market'],
                    data=data,
                    curr_day_limit_threshold=min_gain_pct,
                    prev_day_limit_threshold=min_gain_pct,
                )
                
                # 检查是否满足条件
                if not result.get('data_sufficient', False):
                    reason = result.get('reason', '数据不足')
                    print(f"\n    - {reason}")
                    continue
                
                actual_gain_pct = result.get('curr_day_gain_pct', 0)
                curr_close = result.get('curr_close', 0)
                
                # 应用筛选条件
                if not (min_gain_pct <= actual_gain_pct <= max_gain_pct and
                        min_price <= curr_close <= max_price):
                    print(f"\n    - 不符合条件(涨幅{actual_gain_pct:.2f}%, 价格{curr_close:.2f})")
                    continue
                
                # 符合条件
                qualified_stock = {
                    'symbol': stock['symbol'],
                    'market': stock['market'],
                    'name': stock['name'],
                    'source': stock['source'],
                    'current_price': result['curr_close'],
                    'prev_price': result['prev_close'],
                    'gain_pct': result['curr_day_gain_pct'],
                    'gain_amount': result['curr_day_gain_amount'],
                    'signal_strength': result['signal_strength'],
                    'is_limit_up': actual_gain_pct >= 9.9,  # 接近涨停
                    'trade_date': result['curr_date'],
                    'prev_date': result['prev_date'],
                    'recommendation': result['recommendation'],
                    'target_gain_pct': target_gain_pct,
                    'min_gain_pct': min_gain_pct,
                    'max_gain_pct': max_gain_pct
                }
                qualified_stocks.append(qualified_stock)
                status = "涨停" if qualified_stock['is_limit_up'] else "接近涨停"
                print(f"\n    ✓ 符合条件 ({status}: {result['actual_gain_pct']:.2f}%, 价格: {result['curr_close']:.2f})")
                
            except Exception as e:
                print(f"\n    - 分析失败: {str(e)}")
                continue
        
        # 按涨幅从高到低排序
        qualified_stocks.sort(key=lambda x: x['gain_pct'], reverse=True)
        
        return qualified_stocks
    
    def _create_scan_result(self, scan_items: List[Any], 
                           total_scanned: int, 
                           scan_parameters: Any) -> Any:
        """创建扫描结果对象"""
        # 创建结果项
        result_items = []
        for stock in scan_items:
            stock_info = StockInfo(
                symbol=stock['symbol'],
                market=stock['market'],
                name=self.indicator.get_stock_display_name(stock['symbol'], stock['market'])
            )
            
            result_item = LimitUpScanResultItem(
                stock_info=stock_info,
                current_price=stock['current_price'],
                prev_price=stock['prev_price'],
                gain_pct=stock['gain_pct'],
                gain_amount=stock['gain_amount'],
                signal_strength=stock['signal_strength'],
                is_limit_up=stock['is_limit_up'],
                trade_date=stock['trade_date'],
                prev_date=stock['prev_date'],
                recommendation=stock['recommendation'],
                target_gain_pct=stock['target_gain_pct'],
                min_gain_pct=stock['min_gain_pct'],
                max_gain_pct=stock['max_gain_pct']
            )
            result_items.append(result_item)
        
        # 使用工厂方法创建结果
        return ScanResult(
             result_items=result_items,
             total_scanned=total_scanned,
             scan_time=datetime.now(),
             scan_parameters=scan_parameters.to_dict() if hasattr(scan_parameters, 'to_dict') else scan_parameters,
             scan_type='limit_up'
         )
    
    def _print_results(self, scan_result: Any) -> None:
        """
        打印扫描结果
        """
        if not scan_result or not scan_result.result_items:
            print("\n未找到符合条件的涨停板股票")
            return
        
        results = scan_result.result_items
        print(f"\n找到 {len(results)} 只涨停板股票:")
        print("-" * 80)
        print(f"{'股票代码':<10} {'股票名称':<15} {'当前价格':<10} {'涨幅':<10} {'信号强度':<10}")
        print("-" * 80)
        
        for result in results:
            symbol = result.stock_info.symbol
            name = result.stock_info.name
            current_price = result.current_price
            gain_pct = result.gain_pct
            signal_strength = result.signal_strength
            
            print(f"{symbol:<10} {name:<15} {current_price:<10.2f} {gain_pct:<9.2f}% {signal_strength:<10.2f}")
        
        print("-" * 80)
    
    def _get_csv_headers(self) -> List[str]:
        """获取CSV文件的列标题"""
        return [
            '股票代码', '股票名称', '市场', '当前价格', '昨收价格', 
            '涨幅百分比', '涨幅金额', '信号强度', '是否涨停', 
            '交易日期', '前一交易日', '推荐等级', '目标涨幅', 
            '最小涨幅', '最大涨幅'
        ]
    
    def _format_csv_row(self, result_item: Any) -> List[str]:
        """将结果项格式化为CSV行数据"""
        return [
            result_item.stock_info.symbol,
            result_item.stock_info.name,
            result_item.stock_info.market,
            f"{result_item.current_price:.2f}",
            f"{result_item.prev_price:.2f}",
            f"{result_item.gain_pct:.2f}",
            f"{result_item.gain_amount:.2f}",
            f"{result_item.signal_strength:.2f}",
            "是" if result_item.is_limit_up else "否",
            result_item.trade_date.strftime('%Y-%m-%d') if result_item.trade_date else '',
            result_item.prev_date.strftime('%Y-%m-%d') if result_item.prev_date else '',
            result_item.recommendation,
            f"{result_item.target_gain_pct:.2f}",
            f"{result_item.min_gain_pct:.2f}",
            f"{result_item.max_gain_pct:.2f}"
        ]
    
    def _generate_auto_output_path(self) -> str:
        """生成自动输出文件路径"""
        timestamp = datetime.now().strftime(settings.export.filename_timestamp_format)
        filename = f"limit_up_scan_results_{timestamp}.json"
        exports_dir = settings.get_export_path()
        return str(exports_dir / filename)
    
    def _save_results(self, scan_result: Any, output_file: str) -> None:
        """保存扫描结果到文件"""
        try:
            # 确保输出目录存在
            output_dir = os.path.dirname(output_file)
            if output_dir:  # 只有当目录路径不为空时才创建
                os.makedirs(output_dir, exist_ok=True)
            
            # 转换为可序列化的格式
            result_dict = {
                'scan_type': scan_result.scan_type,
                'scan_time': scan_result.scan_time.isoformat(),
                'total_scanned': scan_result.total_scanned,
                'hit_count': scan_result.hit_count,
                'scan_parameters': scan_result.scan_parameters,
                'result_items': [item.to_dict() for item in scan_result.result_items]
            }
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(result_dict, f, ensure_ascii=False, indent=2)
            
            print(f"\n结果已保存到: {output_file}")
            
        except Exception as e:
             print(f"保存结果失败: {str(e)}")
    
    def execute(self, 
                source: Optional[str] = None,
                market: Optional[str] = None,
                refresh_data: bool = True,
                force_refresh_days: Optional[int] = None,
                output_file: Optional[str] = None,
                scan_scope: str = 'all',
                slow_refresh: bool = False,
                output_csv: bool = True,
                min_gain_pct: float = 9.5,
                max_gain_pct: float = 11.0,
                min_price: float = 0.5,
                max_price: float = 1000.0,
                exclude_st: bool = True,
                target_gain_pct: float = 10.0) -> ScanResult:
        """
        执行涨停板扫描
        
        Args:
            source: 自选股来源过滤
            market: 市场过滤
            refresh_data: 是否刷新数据
            force_refresh_days: 强制刷新指定天数范围内的数据
                              - None: 默认增量刷新
                              - 0: 强制刷新所有历史数据
                              - >0: 强制刷新最近N天的数据（用于解决盘中数据不准确问题）
            output_file: 输出文件路径
            scan_scope: 扫描范围 ('watchlist'=自选股票, 'all'=全局股票)
            slow_refresh: 是否启用慢刷新模式（默认False），启用后会在每次请求前延迟10秒
            output_csv: 是否同时输出CSV格式文件（默认True）
            min_gain_pct: 最小涨幅百分比，默认9.5
            max_gain_pct: 最大涨幅百分比，默认11.0
            min_price: 最小股价，默认0.5
            max_price: 最大股价，默认1000.0
            exclude_st: 是否排除ST股票，默认True
            target_gain_pct: 目标涨幅百分比，默认10.0
            
        Returns:
            ScanResult: 扫描结果
        """
        print(f"开始扫描涨停板股票...")
        print(f"扫描参数: 涨幅范围{min_gain_pct:.1f}%-{max_gain_pct:.1f}%, 价格范围{min_price:.1f}-{max_price:.1f}")
        
        # 调用基类的execute方法
        return super().execute(
            source=source,
            market=market,
            refresh_data=refresh_data,
            force_refresh_days=force_refresh_days,
            output_file=output_file,
            scan_scope=scan_scope,
            slow_refresh=slow_refresh,
            output_csv=output_csv,
            min_gain_pct=min_gain_pct,
            max_gain_pct=max_gain_pct,
            min_price=min_price,
            max_price=max_price,
            exclude_st=exclude_st,
            target_gain_pct=target_gain_pct
        )


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='涨停板股票扫描工具')
    parser.add_argument('--source', type=str, help='自选股来源过滤')
    parser.add_argument('--market', type=str, help='市场过滤')
    parser.add_argument('--refresh-data', action='store_true', default=True, help='刷新数据到最新')
    parser.add_argument('--no-refresh-data', action='store_false', dest='refresh_data', help='不刷新数据')
    parser.add_argument('--force-refresh-days', type=int, help='强制刷新指定天数范围内的数据。0=刷新所有历史数据，>0=刷新最近N天数据（用于解决盘中数据不准确问题）')
    parser.add_argument('--output-file', type=str, help='输出文件路径')
    parser.add_argument('--scan-scope', choices=['watchlist', 'all'], default='all', 
                       help='扫描范围: watchlist=自选股票, all=全局股票')
    parser.add_argument('--slow-refresh', action='store_true', default=False,
                       help='启用慢刷新模式，每次请求前延迟10秒以避免API封禁')
    parser.add_argument('--output-csv', action='store_true', default=True, help='同时输出CSV格式文件')
    parser.add_argument('--no-output-csv', action='store_false', dest='output_csv', help='不输出CSV格式文件')
    parser.add_argument('--min-gain', type=float, default=9.5, help='最小涨幅百分比 (默认: 9.5)')
    parser.add_argument('--max-gain', type=float, default=11.0, help='最大涨幅百分比 (默认: 11.0)')
    parser.add_argument('--min-price', type=float, default=0.5, help='最小股价 (默认: 0.5)')
    parser.add_argument('--max-price', type=float, default=1000.0, help='最大股价 (默认: 1000.0)')
    parser.add_argument('--target-gain', type=float, default=10.0, help='目标涨幅百分比 (默认: 10.0)')
    parser.add_argument('--include-st', action='store_false', dest='exclude_st', help='包含ST股票')
    
    args = parser.parse_args()
    
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # 执行扫描
    scanner = LimitUpScanCommand()
    try:
        result = scanner.execute(
            source=args.source,
            market=args.market,
            refresh_data=args.refresh_data,
            force_refresh_days=args.force_refresh_days,
            output_file=args.output_file,
            scan_scope=args.scan_scope,
            slow_refresh=args.slow_refresh,
            output_csv=args.output_csv,
            min_gain_pct=args.min_gain,
            max_gain_pct=args.max_gain,
            min_price=args.min_price,
            max_price=args.max_price,
            exclude_st=args.exclude_st,
            target_gain_pct=args.target_gain
        )
        
        print(f"\n扫描完成！找到 {result.hit_count} 只符合条件的股票")
        
    except KeyboardInterrupt:
        print("\n用户中断扫描")
    except Exception as e:
        print(f"扫描失败: {str(e)}")
        logging.error(f"扫描失败: {str(e)}", exc_info=True)


if __name__ == "__main__":
    exit(main())
