#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
窄幅整理股票扫描命令

扫描指定时间周期内价格振幅较小的股票，这类股票通常处于整理阶段，
可能蕴含着突破机会。
"""

import os
import sys
import json
import logging
import pandas as pd
from datetime import datetime
from typing import List, Dict, Any, Optional

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from cli.commands.scan.base_scan_command import BaseScanCommand
from indicators.narrow_range import NarrowRangeIndicator
from models.scan_interface import ScanResult, StockInfo
from models.scan_result_factory import ScanResultFactory
from utils import format_utils


class NarrowRangeScanResultItem:
    """窄幅整理扫描结果项"""
    
    def __init__(self, stock_info: StockInfo, current_price: float, 
                 highest_price: float, lowest_price: float, range_pct: float,
                 price_position: float, volatility: float, 
                 highest_date: str, lowest_date: str, latest_date: str,
                 recommendation: str):
        self.stock_info = stock_info
        self.current_price = current_price
        self.highest_price = highest_price
        self.lowest_price = lowest_price
        self.range_pct = range_pct
        self.price_position = price_position
        self.volatility = volatility
        self.highest_date = highest_date
        self.lowest_date = lowest_date
        self.latest_date = latest_date
        self.recommendation = recommendation
    
    def get_signal_count(self) -> int:
        """获取信号数量"""
        return 1  # 每个符合条件的股票算作1个信号
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        signal_name = "窄幅整理"
        
        base_dict = {
            # --- 标准统一字段 ---
            'symbol': self.stock_info.symbol,
            'name': self.stock_info.name,
            'market': self.stock_info.market,
            'stock_name': self.stock_info.name,
            'price': self.current_price,
            'signal_date': self.latest_date,
            'signal_type': 'NEUTRAL',
            'signal_name': signal_name,
            
            # --- 原有特有字段 (保持兼容) ---
            'current_price': self.current_price,
            'highest_price': self.highest_price,
            'lowest_price': self.lowest_price,
            'range_pct': self.range_pct,
            'price_position': self.price_position,
            'volatility': self.volatility,
            'highest_date': self.highest_date,
            'lowest_date': self.lowest_date,
            'latest_date': self.latest_date,
            'recommendation': self.recommendation
        }
        
        base_dict['details'] = {
            'current_price': self.current_price,
            'highest_price': self.highest_price,
            'lowest_price': self.lowest_price,
            'range_pct': self.range_pct,
            'price_position': self.price_position,
            'volatility': self.volatility,
            'highest_date': self.highest_date,
            'lowest_date': self.lowest_date,
            'latest_date': self.latest_date,
            'recommendation': self.recommendation
        }
        
        return base_dict


class NarrowRangeScanParameters:
    """窄幅整理扫描参数"""
    
    def __init__(self, lookback_days: int = 90, max_range_pct: float = 10.0,
                 min_trading_days: int = 60, price_type: str = 'close',
                 source: Optional[str] = None, market: Optional[str] = None,
                 refresh_data: bool = True, scan_scope: str = 'watchlist'):
        self.lookback_days = lookback_days
        self.max_range_pct = max_range_pct
        self.min_trading_days = min_trading_days
        self.price_type = price_type
        self.source = source
        self.market = market
        self.refresh_data = refresh_data
        self.scan_scope = scan_scope
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'lookback_days': self.lookback_days,
            'max_range_pct': self.max_range_pct,
            'min_trading_days': self.min_trading_days,
            'price_type': self.price_type,
            'source': self.source,
            'market': self.market,
            'refresh_data': self.refresh_data,
            'scan_scope': self.scan_scope
        }


class NarrowRangeScanCommand(BaseScanCommand):
    """窄幅整理扫描命令类"""
    
    def _setup_indicators(self) -> None:
        """设置窄幅整理技术指标实例"""
        self.indicator = NarrowRangeIndicator()
        
    def _get_csv_headers(self) -> List[str]:
        """获取CSV表头"""
        return [
            '代码', '名称', '市场', '来源',
            '当前价格', '最高价', '最低价', '振幅(%)',
            '价格位置(%)', '波动率', '最高日期', '最低日期',
            '最新日期', '建议'
        ]

    def _format_csv_row(self, item: Any) -> List[str]:
        """格式化CSV行数据"""
        return [
            item.stock_info.symbol,
            item.stock_info.name,
            item.stock_info.market,
            '',  # 来源字段，NarrowRangeScanResultItem中没有直接对应的source字段
            str(item.current_price),
            str(item.highest_price),
            str(item.lowest_price),
            f"{item.range_pct:.2f}",
            f"{item.price_position:.1f}",
            f"{item.volatility:.4f}",
            item.highest_date,
            item.lowest_date,
            item.latest_date,
            item.recommendation
        ]
    
    def _get_scan_parameters(self, **kwargs) -> Dict[str, Any]:
        """获取扫描参数"""
        return NarrowRangeScanParameters(
            lookback_days=kwargs.get('lookback_days', 90),
            max_range_pct=kwargs.get('max_range_pct', 10.0),
            min_trading_days=kwargs.get('min_trading_days', 60),
            price_type=kwargs.get('price_type', 'close'),
            source=kwargs.get('source'),
            market=kwargs.get('market'),
            refresh_data=kwargs.get('refresh_data', True),
            scan_scope=kwargs.get('scan_scope', 'watchlist')
        )
    
    def _scan_stocks(self, stocks: List[Dict[str, Any]], **kwargs) -> List[Any]:
        """执行具体的股票扫描逻辑
        
        注意：此方法保留是为了向后兼容，新的实现应该使用 _scan_stocks_with_data 方法
        """
        # 调用基类的 _scan_stocks_with_data 方法
        return self._scan_stocks_with_data(stocks, **kwargs)
        
    def _scan_single_stock(self, stock: Dict[str, Any], data: pd.DataFrame, **kwargs) -> Any:
        """扫描单只股票的逻辑
        
        Args:
            stock: 股票信息字典
            data: 股票数据DataFrame
            **kwargs: 扫描参数
            
        Returns:
            Any: 扫描结果项，如果不符合条件返回None
        """
        try:
            # 获取扫描参数
            scan_params = self._get_scan_parameters(**kwargs)
            
            # 调用指标分析
            result = self.indicator.analyze_stock(
                symbol=stock['symbol'], 
                market=stock['market'],
                data=data,  # 传入数据
                lookback_days=scan_params.lookback_days,
                max_range_pct=scan_params.max_range_pct,
                min_trading_days=scan_params.min_trading_days,
                price_type=scan_params.price_type
            )
            
            # 检查是否满足条件
            if not result.get('data_sufficient', False):
                reason = result.get('reason', '数据不足')
                print(f"\n    - {reason}")
                return None
            
            if not result.get('signal', False):
                range_pct = result.get('range_pct', 0)
                print(f"\n    - 振幅过大({range_pct:.2f}% > {scan_params.max_range_pct}%)")
                return None
            
            # 符合条件，创建结果项
            qualified_stock = {
                'symbol': stock['symbol'],
                'market': stock['market'],
                'name': stock['name'],
                'source': stock.get('source', ''),
                'current_price': result['current_price'],
                'highest_price': result['highest_price'],
                'lowest_price': result['lowest_price'],
                'range_pct': result['range_pct'],
                'price_position': result['price_position'],
                'volatility': result['volatility'],
                'highest_date': result['highest_date'],
                'lowest_date': result['lowest_date'],
                'latest_date': result['latest_date'],
                'recommendation': self.indicator.get_recommendation(result)
            }
            
            print(f"\n    ✓ 符合条件 (振幅: {result['range_pct']:.2f}%, 位置: {result['price_position']:.1f}%)")
            return qualified_stock
            
        except Exception as e:
            print(f"\n    - 分析失败: {str(e)}")
            return None
    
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
            
            result_item = NarrowRangeScanResultItem(
                stock_info=stock_info,
                current_price=stock['current_price'],
                highest_price=stock['highest_price'],
                lowest_price=stock['lowest_price'],
                range_pct=stock['range_pct'],
                price_position=stock['price_position'],
                volatility=stock['volatility'],
                highest_date=stock['highest_date'],
                lowest_date=stock['lowest_date'],
                latest_date=stock['latest_date'],
                recommendation=stock['recommendation']
            )
            result_items.append(result_item)
        
        # 使用工厂方法创建结果
        return ScanResult(
             result_items=result_items,
             total_scanned=total_scanned,
             scan_time=datetime.now(),
             scan_parameters=scan_parameters.to_dict() if hasattr(scan_parameters, 'to_dict') else scan_parameters,
             scan_type='narrow_range'
         )
    
    def _print_results(self, scan_result: Any) -> None:
        """打印扫描结果"""
        print(f"\n" + "="*60)
        print(f"窄幅整理扫描结果")
        print(f"="*60)
        print(f"扫描完成时间: {scan_result.scan_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"扫描股票总数: {scan_result.total_scanned}")
        print(f"符合条件股票: {scan_result.hit_count}")
        
        if scan_result.hit_count == 0:
            print("\n未找到符合条件的股票")
            return
        
        print(f"\n符合条件的股票列表:")
        print(f"{'序号':<4}\t{'股票代码':<10}\t{'股票名称':<12}\t{'现价':<8}\t{'振幅%':<8}\t{'位置%':<8}\t{'建议':<20}")
        print("-" * 80)
        
        for i, item in enumerate(scan_result.result_items, 1):
             print(f"{i:<4}\t{item.stock_info.symbol:<10}\t{item.stock_info.name:<12}\t"
                   f"{item.current_price:<8.2f}\t{item.range_pct:<8.2f}\t{item.price_position:<8.1f}\t"
                   f"{item.recommendation:<20}")
    
    def _save_results(self, scan_result: Any, output_file: str) -> None:
        """保存扫描结果到文件"""
        try:
            # 确保输出目录存在
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            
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
            self.logger.error(f"保存结果失败: {str(e)}")
            print(f"保存结果失败: {str(e)}")
    
    def _generate_auto_output_path(self) -> str:
        """生成自动输出文件路径"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"narrow_range_scan_results_{timestamp}.json"
        # todo 修改使用绝对路径确保导出到正确的目录
        exports_dir = "/Users/xiangshuhan/Documents/code/python/projects/investing/data/exports"
        return os.path.join(exports_dir, filename)
       
    def execute(self, 
                source: Optional[str] = None,
                market: Optional[str] = None,
                refresh_data: bool = True,
                force_refresh_days: Optional[int] = None,
                output_file: Optional[str] = None,
                scan_scope: str = 'watchlist',
                lookback_days: int = 90,
                max_range_pct: float = 10.0,
                min_trading_days: int = 60,
                price_type: str = 'close') -> ScanResult:
        """
        执行窄幅整理扫描
        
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
            lookback_days: 回看天数，默认90天（约3个月）
            max_range_pct: 最大振幅百分比，默认10%
            min_trading_days: 最少交易天数要求，默认60天
            price_type: 价格类型，默认收盘价
            
        Returns:
            ScanResult: 扫描结果
        """
        print(f"开始扫描窄幅整理股票...")
        print(f"扫描参数: 回看{lookback_days}天, 最大振幅{max_range_pct}%, 最少{min_trading_days}个交易日")
        
        # 调用基类的execute方法
        return super().execute(
            source=source,
            market=market,
            refresh_data=refresh_data,
            force_refresh_days=force_refresh_days,
            output_file=output_file,
            scan_scope=scan_scope,
            lookback_days=lookback_days,
            max_range_pct=max_range_pct,
            min_trading_days=min_trading_days,
            price_type=price_type
        )
    




def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='窄幅整理股票扫描工具')
    parser.add_argument('--source', type=str, help='自选股来源过滤')
    parser.add_argument('--market', type=str, help='市场过滤')
    parser.add_argument('--refresh-data', action='store_true', default=True, help='刷新数据到最新')
    parser.add_argument('--no-refresh-data', action='store_false', dest='refresh_data', help='不刷新数据')
    parser.add_argument('--force-refresh-days', type=int, help='强制刷新指定天数范围内的数据。0=刷新所有历史数据，>0=刷新最近N天数据（用于解决盘中数据不准确问题）')
    parser.add_argument('--output-file', type=str, help='输出文件路径')
    parser.add_argument('--scan-scope', choices=['watchlist', 'all'], default='watchlist', 
                       help='扫描范围: watchlist=自选股票, all=全局股票')
    parser.add_argument('--lookback-days', type=int, default=90, help='回看天数，默认90天（约3个月）')
    parser.add_argument('--max-range-pct', type=float, default=10.0, help='最大振幅百分比，默认10%%')
    parser.add_argument('--min-trading-days', type=int, default=60, help='最少交易天数要求，默认60天')
    parser.add_argument('--price-type', choices=['close', 'high', 'low', 'open'], default='close', 
                       help='价格类型，默认收盘价')
    
    args = parser.parse_args()
    
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # 执行扫描
    scanner = NarrowRangeScanCommand()
    try:
        result = scanner.execute(
            source=args.source,
            market=args.market,
            refresh_data=args.refresh_data,
            force_refresh_days=args.force_refresh_days,
            output_file=args.output_file,
            scan_scope=args.scan_scope,
            lookback_days=args.lookback_days,
            max_range_pct=args.max_range_pct,
            min_trading_days=args.min_trading_days,
            price_type=args.price_type
        )
        
        print(f"\n扫描完成！找到 {result.hit_count} 只符合条件的股票")
        
    except KeyboardInterrupt:
        print("\n用户中断扫描")
    except Exception as e:
        print(f"扫描失败: {str(e)}")
        logging.error(f"扫描失败: {str(e)}", exc_info=True)


if __name__ == "__main__":
    main()
