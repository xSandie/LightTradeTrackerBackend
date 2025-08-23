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
        return {
            'symbol': self.stock_info.symbol,
            'market': self.stock_info.market,
            'name': self.stock_info.name,
            'display_name': self.stock_info.display_name,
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
            refresh_data=kwargs.get('refresh_data', True),
            scan_scope=kwargs.get('scan_scope', 'watchlist')
        )
    
    def _scan_stocks(self, stocks: List[Dict[str, Any]], **kwargs) -> List[Any]:
        """执行具体的股票扫描逻辑"""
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
                result = self.indicator.analyze_stock(
                    stock['symbol'], 
                    stock['market'],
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
                qualified_stock = {
                    'symbol': stock['symbol'],
                    'market': stock['market'],
                    'name': stock['name'],
                    'source': stock['source'],
                    'current_price': result['current_price'],
                    'ma_value': result['ma_value'],
                    'deviation_pct': result['deviation_pct'],
                    'abs_deviation_pct': result['abs_deviation_pct'],
                    'ma_period': result['ma_period'],
                    'ma_type': result['ma_type'],
                    'timeframe': result['timeframe'],
                    'timeframe_name': result['timeframe_name'],
                    'price_type': result['price_type'],
                    'tolerance_pct': result['tolerance_pct'],
                    'direction': result['direction'],
                    'target_date': result['target_date'],
                    'recommendation': self.indicator.get_recommendation(result),
                    'statistics': result.get('statistics', {})
                }
                qualified_stocks.append(qualified_stock)
                print(f"\n    ✓ 符合条件 (偏离: {result['deviation_pct']:.2f}%, 均线: {result['ma_value']:.2f})")
                
            except Exception as e:
                print(f"\n    - 分析失败: {str(e)}")
                continue
        
        # 按绝对偏离程度从小到大排序（偏离越小越排在前面）
        qualified_stocks.sort(key=lambda x: x['abs_deviation_pct'])
        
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
                name=stock['name']
            )
            
            result_item = NearMAScanResultItem(
                stock_info=stock_info,
                current_price=stock['current_price'],
                ma_value=stock['ma_value'],
                deviation_pct=stock['deviation_pct'],
                abs_deviation_pct=stock['abs_deviation_pct'],
                ma_period=stock['ma_period'],
                ma_type=stock['ma_type'],
                timeframe=stock['timeframe'],
                timeframe_name=stock['timeframe_name'],
                price_type=stock['price_type'],
                tolerance_pct=stock['tolerance_pct'],
                direction=stock['direction'],
                target_date=stock['target_date'],
                recommendation=stock['recommendation'],
                statistics=stock['statistics']
            )
            result_items.append(result_item)
        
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
        filename = f"near_ma_scan_results_{timestamp}.json"
        exports_dir = "/Users/xiangshuhan/Documents/code/python/projects/investing/data/exports"
        return os.path.join(exports_dir, filename)
       
    def execute(self, 
                source: Optional[str] = None,
                market: Optional[str] = None,
                refresh_data: bool = True,
                force_refresh_days: Optional[int] = None,
                output_file: Optional[str] = None,
                scan_scope: str = 'watchlist',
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
    parser.add_argument('--refresh-data', action='store_true', default=True, help='刷新数据到最新')
    parser.add_argument('--no-refresh-data', action='store_false', dest='refresh_data', help='不刷新数据')
    parser.add_argument('--force-refresh-days', type=int, help='强制刷新指定天数范围内的数据。0=刷新所有历史数据，>0=刷新最近N天数据（用于解决盘中数据不准确问题）')
    parser.add_argument('--output-file', type=str, help='输出文件路径')
    parser.add_argument('--scan-scope', choices=['watchlist', 'all'], default='watchlist', 
                       help='扫描范围: watchlist=自选股票, all=全局股票')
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
            refresh_data=args.refresh_data,
            force_refresh_days=args.force_refresh_days,
            output_file=args.output_file,
            scan_scope=args.scan_scope,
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