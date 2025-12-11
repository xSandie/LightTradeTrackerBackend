#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
价格接近均线股票扫描命令

扫描现价（或指定日期收盘价）在某条MA或EMA均线上或下指定范围内的股票。
支持日、周、月均线，支持MA和EMA两种均线类型。
例如：现价在20日MA上下3%范围内、现价在50日EMA上下5%范围内。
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
from indicators.ma.near_ma import NearMAIndicator
from models.scan_interface import ScanResult, StockInfo
from models.scan_result_factory import ScanResultFactory
from utils import format_utils


class NearMAScanResultItem:
    """价格接近均线扫描结果项"""
    
    def __init__(self, stock_info: StockInfo, current_price: float, 
                 ma_value: float, deviation_pct: float, abs_deviation_pct: float,
                 ma_period: int, ma_type: str, timeframe: str, timeframe_name: str,
                 price_type: str, tolerance_pct: float, direction: str,
                 target_date: str, recommendation: str, statistics: Dict[str, Any]):
        self.stock_info = stock_info
        self.current_price = current_price
        self.ma_value = ma_value
        self.deviation_pct = deviation_pct
        self.abs_deviation_pct = abs_deviation_pct
        self.ma_period = ma_period
        self.ma_type = ma_type
        self.timeframe = timeframe
        self.timeframe_name = timeframe_name
        self.price_type = price_type
        self.tolerance_pct = tolerance_pct
        self.direction = direction
        self.target_date = target_date
        self.recommendation = recommendation
        self.statistics = statistics
    
    def get_signal_count(self) -> int:
        """获取信号数量"""
        return 1  # 每个符合条件的股票算作1个信号
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        # 构造信号名称
        signal_name = f"接近 {self.ma_type}{self.ma_period}"
        
        # 构造基础字典 (包含原有字段以保持兼容)
        base_dict = {
            # --- 标准统一字段 ---
            'symbol': self.stock_info.symbol,
            'name': self.stock_info.name,
            'market': self.stock_info.market,
            'display_name': self.stock_info.display_name,
            'price': self.current_price,
            'signal_date': self.target_date,
            'signal_type': 'NEUTRAL',
            'signal_name': signal_name,
            
            # --- 原有特有字段 (保持兼容) ---
            'current_price': self.current_price,
            'ma_value': self.ma_value,
            'deviation_pct': self.deviation_pct,
            'abs_deviation_pct': self.abs_deviation_pct,
            'ma_period': self.ma_period,
            'ma_type': self.ma_type,
            'timeframe': self.timeframe,
            'timeframe_name': self.timeframe_name,
            'price_type': self.price_type,
            'tolerance_pct': self.tolerance_pct,
            'direction': self.direction,
            'target_date': self.target_date,
            'recommendation': self.recommendation,
            'statistics': self.statistics
        }
        
        # --- 详细数据字段 ---
        base_dict['details'] = {
            'ma_value': self.ma_value,
            'deviation_pct': self.deviation_pct,
            'abs_deviation_pct': self.abs_deviation_pct,
            'ma_period': self.ma_period,
            'ma_type': self.ma_type,
            'timeframe': self.timeframe,
            'timeframe_name': self.timeframe_name,
            'price_type': self.price_type,
            'tolerance_pct': self.tolerance_pct,
            'direction': self.direction,
            'recommendation': self.recommendation,
            'statistics': self.statistics
        }
        
        return base_dict


class NearMAScanParameters:
    """价格接近均线扫描参数"""
    
    def __init__(self, ma_period: int = 20, ma_type: str = 'SMA',
                 timeframe: str = 'D', price_type: str = 'close',
                 tolerance_pct: float = 3.0, target_date: Optional[str] = None,
                 direction: str = 'both', source: Optional[str] = None, 
                 market: Optional[str] = None, refresh_data: bool = True, 
                 scan_scope: str = 'watchlist'):
        self.ma_period = ma_period
        self.ma_type = ma_type
        self.timeframe = timeframe
        self.price_type = price_type
        self.tolerance_pct = tolerance_pct
        self.target_date = target_date
        self.direction = direction
        self.source = source
        self.market = market
        self.refresh_data = refresh_data
        self.scan_scope = scan_scope
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'ma_period': self.ma_period,
            'ma_type': self.ma_type,
            'timeframe': self.timeframe,
            'price_type': self.price_type,
            'tolerance_pct': self.tolerance_pct,
            'target_date': self.target_date,
            'direction': self.direction,
            'source': self.source,
            'market': self.market,
            'refresh_data': self.refresh_data,
            'scan_scope': self.scan_scope
        }


class NearMAScanCommand(BaseScanCommand):
    """价格接近均线扫描命令类"""
    
    def _setup_indicators(self) -> None:
        """设置价格接近均线技术指标实例"""
        self.indicator = NearMAIndicator()
    
    def _get_scan_parameters(self, **kwargs) -> Dict[str, Any]:
        """获取扫描参数"""
        return NearMAScanParameters(
            ma_period=kwargs.get('ma_period', 20),
            ma_type=kwargs.get('ma_type', 'SMA'),
            timeframe=kwargs.get('timeframe', 'D'),
            price_type=kwargs.get('price_type', 'close'),
            tolerance_pct=kwargs.get('tolerance_pct', 3.0),
            target_date=kwargs.get('target_date'),
            direction=kwargs.get('direction', 'both'),
            source=kwargs.get('source'),
            market=kwargs.get('market'),
            refresh_data=kwargs.get('refresh_data'),
            scan_scope=kwargs.get('scan_scope', 'watchlist')
        )
    
    def _scan_single_stock(self, stock: Dict[str, Any], data: pd.DataFrame, **kwargs) -> Any:
        """扫描单只股票的逻辑"""
        # 获取扫描参数对象
        scan_params = self._get_scan_parameters(**kwargs)
        
        try:
            result = self.indicator.analyze_stock(
                stock['symbol'], 
                stock['market'],
                data,  # 直接传递数据
                ma_period=scan_params.ma_period,
                ma_type=scan_params.ma_type,
                timeframe=scan_params.timeframe,
                price_type=scan_params.price_type,
                tolerance_pct=scan_params.tolerance_pct,
                target_date=scan_params.target_date,
                direction=scan_params.direction
            )
            
            # 检查是否满足条件
            if not result.get('data_sufficient', False):
                return None
            
            if not result.get('signal', False):
                return None
            
            # 符合条件，创建结果项
            timeframe_names = {'D': '日', 'W': '周', 'M': '月'}
            timeframe_name = timeframe_names.get(scan_params.timeframe.upper(), '日')
            
            return NearMAScanResultItem(
                stock_info=StockInfo(
                    symbol=stock['symbol'],
                    market=stock['market'],
                    name=stock.get('name', '')
                ),
                current_price=result['current_price'],
                ma_value=result['ma_value'],
                deviation_pct=result['deviation_pct'],
                abs_deviation_pct=result['abs_deviation_pct'],
                ma_period=scan_params.ma_period,
                ma_type=scan_params.ma_type,
                timeframe=scan_params.timeframe,
                timeframe_name=timeframe_name,
                price_type=scan_params.price_type,
                tolerance_pct=scan_params.tolerance_pct,
                direction=scan_params.direction,
                target_date=scan_params.target_date or datetime.now().strftime('%Y-%m-%d'),
                recommendation=result.get('recommendation', ''),
                statistics=result.get('statistics', {})
            )
            
        except Exception as e:
            self.logger.error(f"分析股票 {stock['symbol']} 失败: {str(e)}")
            return None
    
    def _scan_stocks(self, stocks: List[Dict[str, Any]], **kwargs) -> List[Any]:
        """执行具体的股票扫描逻辑（保留向后兼容）"""
        # 获取扫描参数对象
        scan_params = self._get_scan_parameters(**kwargs)
        ma_period = scan_params.ma_period
        ma_type = scan_params.ma_type
        timeframe = scan_params.timeframe
        price_type = scan_params.price_type
        tolerance_pct = scan_params.tolerance_pct
        target_date = scan_params.target_date
        direction = scan_params.direction
        
        qualified_stocks = []
        total_stocks = len(stocks)
        
        timeframe_names = {'D': '日', 'W': '周', 'M': '月'}
        timeframe_name = timeframe_names.get(timeframe.upper(), '日')
        
        print(f"\n3. 开始扫描价格接近{ma_type}{ma_period}{timeframe_name}均线的股票...")

        
        for i, stock in enumerate(stocks, 1):
            print(f"  [{i}/{total_stocks}] 分析 {stock['symbol']} ({stock['market']}) {stock['name']}...", end="")
            
            try:
                # 获取股票数据
                data = self._get_stock_data(
                    stock['symbol'], 
                    stock['market'],
                    force_update=scan_params.refresh_data
                )
                
                if data.empty:
                    print(f"\n    - 数据为空，跳过")
                    continue
                
                result = self.indicator.analyze_stock(
                    stock['symbol'], 
                    stock['market'],
                    data,  # 直接传递数据
                    ma_period=ma_period,
                    ma_type=ma_type,
                    timeframe=timeframe,
                    price_type=price_type,
                    tolerance_pct=tolerance_pct,
                    target_date=target_date,
                    direction=direction
                )
                
                # 检查是否满足条件
                if not result.get('data_sufficient', False):
                    reason = result.get('reason', '数据不足')
                    print(f"\n    - {reason}")
                    continue
                
                if not result.get('signal', False):
                    deviation_pct = result.get('deviation_pct', 0)
                    print(f"\n    - 不符合条件(偏离{deviation_pct:.2f}%)")
                    continue
                
                # 符合条件
                qualified_stock = NearMAScanResultItem(
                    stock_info=StockInfo(
                        symbol=stock['symbol'],
                        market=stock['market'],
                        name=stock['name']
                    ),
                    current_price=result['current_price'],
                    ma_value=result['ma_value'],
                    deviation_pct=result['deviation_pct'],
                    abs_deviation_pct=result['abs_deviation_pct'],
                    ma_period=result['ma_period'],
                    ma_type=result['ma_type'],
                    timeframe=result['timeframe'],
                    timeframe_name=result['timeframe_name'],
                    price_type=result['price_type'],
                    tolerance_pct=result['tolerance_pct'],
                    direction=result['direction'],
                    target_date=result['target_date'],
                    recommendation=self.indicator.get_recommendation(result),
                    statistics=result.get('statistics', {})
                )
                qualified_stocks.append(qualified_stock)
                print(f"\n    ✓ 符合条件 (偏离: {result['deviation_pct']:.2f}%, 均线: {result['ma_value']:.2f})")
                
            except Exception as e:
                print(f"\n    - 分析失败: {str(e)}")
                continue
        
        # 按绝对偏离程度从小到大排序（偏离越小越排在前面）
        qualified_stocks.sort(key=lambda x: x.abs_deviation_pct)
        
        return qualified_stocks
    
    def _create_scan_result(self, scan_items: List[Any], 
                           total_scanned: int, 
                           scan_parameters: Any) -> Any:
        """创建扫描结果对象"""
        # scan_items中已经是NearMAScanResultItem对象，直接使用
        result_items = scan_items
        
        # 使用工厂方法创建结果
        return ScanResult(
             result_items=result_items,
             total_scanned=total_scanned,
             scan_time=datetime.now(),
             scan_parameters=scan_parameters.to_dict() if hasattr(scan_parameters, 'to_dict') else scan_parameters,
             scan_type='near_ma'
         )
    
    def _print_results(self, scan_result: Any) -> None:
        """打印扫描结果"""
        print(f"\n" + "="*60)
        print(f"价格接近均线扫描结果")
        print(f"="*60)
        print(f"扫描完成时间: {scan_result.scan_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"扫描股票总数: {scan_result.total_scanned}")
        print(f"符合条件股票: {scan_result.hit_count}")
        
        if scan_result.hit_count == 0:
            print("\n未找到符合条件的股票")
            return
        
        print(f"\n符合条件的股票列表:")
        print(f"{'序号':<4}\t{'股票代码':<10}\t{'股票名称':<12}\t{'现价':<8}\t{'均线':<8}\t{'偏离%':<8}\t{'建议':<30}")
        print("-" * 100)
        
        for i, item in enumerate(scan_result.result_items, 1):
             print(f"{i:<4}\t{item.stock_info.symbol:<10}\t{item.stock_info.name:<12}\t"
                   f"{item.current_price:<8.2f}\t{item.ma_value:<8.2f}\t{item.deviation_pct:<8.2f}\t"
                   f"{item.recommendation:<30}")
    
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
            self.logger.error(f"保存结果失败: {str(e)}")
            print(f"保存结果失败: {str(e)}")
    
    def _generate_auto_output_path(self) -> str:
        """生成自动输出文件路径"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"near_ma_scan_results_{timestamp}.json"
        exports_dir = "/Users/xiangshuhan/Documents/code/python/projects/investing/data/exports"
        return os.path.join(exports_dir, filename)
    
    def _get_csv_headers(self) -> List[str]:
        """获取CSV文件的列标题
        
        Returns:
            List[str]: CSV列标题列表
        """
        return [
            '股票代码', '市场', '股票名称', '当前价格', '均线值', 
            '偏离百分比', '绝对偏离百分比', '均线周期', '均线类型',
            '时间框架', '时间框架名称', '价格类型', '容忍百分比',
            '方向', '目标日期', '建议', '统计信息'
        ]
    
    def _format_csv_row(self, result_item: Any) -> List[Any]:
        """将结果项格式化为CSV行数据
        
        Args:
            result_item: NearMAScanResultItem实例
            
        Returns:
            List[Any]: CSV行数据列表
        """
        # 处理统计信息，将字典转换为字符串
        statistics_str = ''
        if hasattr(result_item, 'statistics') and result_item.statistics:
            stats_parts = []
            for key, value in result_item.statistics.items():
                if isinstance(value, (int, float)):
                    stats_parts.append(f"{key}:{value:.2f}" if isinstance(value, float) else f"{key}:{value}")
                else:
                    stats_parts.append(f"{key}:{value}")
            statistics_str = '; '.join(stats_parts)
        
        return [
            result_item.stock_info.symbol,
            result_item.stock_info.market,
            result_item.stock_info.name,
            f"{result_item.current_price:.2f}",
            f"{result_item.ma_value:.2f}",
            f"{result_item.deviation_pct:.2f}%",
            f"{result_item.abs_deviation_pct:.2f}%",
            result_item.ma_period,
            result_item.ma_type,
            result_item.timeframe,
            result_item.timeframe_name,
            result_item.price_type,
            f"{result_item.tolerance_pct:.1f}%",
            result_item.direction,
            result_item.target_date,
            result_item.recommendation,
            statistics_str
        ]
       
    def execute(self, 
                source: Optional[str] = None,
                market: Optional[str] = None,
                refresh_data: bool = True,
                force_refresh_days: Optional[int] = None,
                output_file: Optional[str] = None,
                scan_scope: str = 'watchlist',
                slow_refresh: bool = False,
                output_csv: bool = True,
                ma_period: int = 20,
                ma_type: str = 'SMA',
                timeframe: str = 'D',
                price_type: str = 'close',
                tolerance_pct: float = 3.0,
                target_date: Optional[str] = None,
                direction: str = 'both') -> ScanResult:
        """
        执行价格接近均线扫描
        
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
            ma_period: 均线计算周期，默认20
            ma_type: 均线类型，'SMA'(简单移动平均) 或 'EMA'(指数移动平均)，默认'SMA'
            timeframe: 时间框架，'D'(日)/'W'(周)/'M'(月)，默认'D'
            price_type: 价格类型，默认'close'（收盘价）
            tolerance_pct: 容忍范围百分比，默认3.0（表示3%）
            target_date: 目标日期，默认None（使用最新日期）
            direction: 方向，'both'(上下都可以)/'above'(仅上方)/'below'(仅下方)，默认'both'
            
        Returns:
            ScanResult: 扫描结果
        """
        timeframe_names = {'D': '日', 'W': '周', 'M': '月'}
        timeframe_name = timeframe_names.get(timeframe.upper(), '日')
        direction_names = {'both': '上下', 'above': '上方', 'below': '下方'}
        direction_name = direction_names.get(direction.lower(), '上下')
        
        print(f"开始扫描价格接近均线的股票...")
        print(f"扫描参数: {ma_type}{ma_period}{timeframe_name}均线, 容忍范围{tolerance_pct}%, 方向{direction_name}")
        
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
            ma_period=ma_period,
            ma_type=ma_type,
            timeframe=timeframe,
            price_type=price_type,
            tolerance_pct=tolerance_pct,
            target_date=target_date,
            direction=direction
        )


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='价格接近均线股票扫描工具')
    parser.add_argument('--source', type=str, help='自选股来源过滤')
    parser.add_argument('--market', type=str, help='市场过滤')
    parser.add_argument('--no-refresh', action='store_true', help='不刷新数据，使用本地缓存数据进行扫描')
    parser.add_argument('--force-refresh', type=int, nargs='?', const=0, help='强制刷新数据。不带参数=刷新所有历史数据，带数字=刷新最近N天数据（用于解决盘中数据不准确问题）')
    parser.add_argument('--output-file', type=str, help='输出文件路径')
    parser.add_argument('--scan-scope', choices=['watchlist', 'all'], default='watchlist', 
                       help='扫描范围: watchlist=自选股票, all=全局股票')
    parser.add_argument('--slow-refresh', action='store_true', default=False,
                       help='启用慢刷新模式，每次请求前延迟10秒以避免API封禁')
    parser.add_argument('--output-csv', action='store_true', default=True, help='同时输出CSV格式文件')
    parser.add_argument('--no-output-csv', action='store_false', dest='output_csv', help='不输出CSV格式文件')
    parser.add_argument('--ma-period', type=int, default=20, help='均线计算周期，默认20')
    parser.add_argument('--ma-type', choices=['SMA', 'EMA'], default='SMA', 
                       help='均线类型，SMA=简单移动平均，EMA=指数移动平均，默认SMA')
    parser.add_argument('--timeframe', choices=['D', 'W', 'M'], default='D', 
                       help='时间框架，D=日线，W=周线，M=月线，默认D')
    parser.add_argument('--price-type', choices=['close', 'high', 'low', 'open'], default='close', 
                       help='价格类型，默认收盘价')
    parser.add_argument('--tolerance-pct', type=float, default=3.0, 
                       help='容忍范围百分比，默认3.0（表示3%%）')
    parser.add_argument('--target-date', type=str, help='目标日期（格式：YYYY-MM-DD），默认使用最新日期')
    parser.add_argument('--direction', choices=['both', 'above', 'below'], default='both', 
                       help='方向，both=上下都可以，above=仅上方，below=仅下方，默认both')
    
    args = parser.parse_args()
    

    
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # 执行扫描
    scanner = NearMAScanCommand()
    try:
        result = scanner.execute(
            source=args.source,
            market=args.market,
            refresh_data=not args.no_refresh,
            force_refresh_days=args.force_refresh,
            output_file=args.output_file,
            scan_scope=args.scan_scope,
            slow_refresh=args.slow_refresh,
            output_csv=args.output_csv,
            ma_period=args.ma_period,
            ma_type=args.ma_type,
            timeframe=args.timeframe,
            price_type=args.price_type,
            tolerance_pct=args.tolerance_pct,
            target_date=args.target_date,
            direction=args.direction
        )
        
        print(f"\n扫描完成！找到 {result.hit_count} 只符合条件的股票")
        
    except KeyboardInterrupt:
        print("\n用户中断扫描")
    except Exception as e:
        print(f"扫描失败: {str(e)}")
        logging.error(f"扫描失败: {str(e)}", exc_info=True)


if __name__ == "__main__":
    main()