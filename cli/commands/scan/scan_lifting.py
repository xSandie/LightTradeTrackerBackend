#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
扫描自选股票底部抬升命令

扫描自选股票列表，检测最近1个月是否有底部抬升模式。
"""

import os
import sys
import json
import csv
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any
import pandas as pd

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))


from config.settings import settings
from indicators.lifting_sequence import LiftingSequenceIndicator
from utils.format_utils import format_stock_display_name
from models.scan_interface import ScanResult
from models.scan_result_factory import ScanResultFactory
from cli.commands.scan.base_scan_command import BaseScanCommand


class LiftingScanCommand(BaseScanCommand):
    """底部抬升扫描命令类"""
    
    def __init__(self):
        super().__init__()
        self.lifting_indicator = LiftingSequenceIndicator()
    
    def _setup_indicators(self) -> None:
        """设置技术指标实例"""
        # 在 __init__ 中已经初始化了 lifting_indicator
        pass
    
    def _get_scan_parameters(self, **kwargs) -> Dict[str, Any]:
        """获取扫描参数"""
        scan_period = '最近1个月'
        if kwargs.get('recent_signals_only', False):
            scan_period += '（仅1周内信号）'
            
        return {
            'source': kwargs.get('source'),
            'market': kwargs.get('market'),
            'refresh_data': kwargs.get('refresh_data', True),
            'scan_period': scan_period,
            'recent_signals_only': kwargs.get('recent_signals_only', False)
        }
    
    def _scan_single_stock(self, stock: Dict[str, Any], data: pd.DataFrame, **kwargs) -> Any:
        """扫描单只股票的底部抬升模式"""
        try:
            symbol = stock['symbol']
            market = stock['market']
            name = stock.get('name', '')
            recent_signals_only = kwargs.get('recent_signals_only', False)
            
            if data.empty or len(data) < 20:
                self.logger.debug(f"股票 {symbol} 数据不足，跳过")
                return None
            
            # 重置索引，将date从索引转为普通列
            if 'date' not in data.columns and data.index.name == 'date':
                data = data.reset_index()
            
            # 运行底部抬升算法
            result = self.lifting_indicator.calculate(
                data=data,
                min_points=3,
                window=20,
                min_gap=2,
                max_range=0.1,
                span=2
            )
            
            regions = result.get('regions', [])
            if regions:
                # 找到最后一个抬升区域
                last_region = regions[-1]
                
                # 检查是否在最近1个月内
                region_end_date = pd.to_datetime(last_region['end_date'])
                one_month_ago = datetime.now() - timedelta(days=30)
                
                # 如果启用了recent_signals_only，额外检查是否在最近1周内
                is_in_time_range = region_end_date >= one_month_ago
                if recent_signals_only:
                    one_week_ago = datetime.now() - timedelta(days=7)
                    is_in_time_range = is_in_time_range and region_end_date >= one_week_ago
                
                if is_in_time_range:
                    # 创建结果项
                    return {
                        'symbol': symbol,
                        'market': market,
                        'name': name,
                        'display_name': format_stock_display_name(symbol, market, name),
                        'last_lifting_region': {
                            'start_date': str(last_region['start_date']),
                            'end_date': str(last_region['end_date']),
                            'window_gain': round(last_region['window_gain'], 2),
                            'duration_days': (pd.to_datetime(last_region['end_date']) - pd.to_datetime(last_region['start_date'])).days,
                            'minima_count': len(last_region.get('minima_prices', []))
                        },
                        'total_regions': len(regions),
                        'statistics': result.get('statistics', {})
                    }
                else:
                    self.logger.debug(f"股票 {symbol} 有抬升区域但不在指定时间范围内")
            
            return None
            
        except Exception as e:
            self.logger.error(f"分析股票 {symbol} 失败: {str(e)}")
            return None
    
    def _scan_stocks(self, stocks: List[Dict[str, Any]], **kwargs) -> List[Any]:
        """执行具体的股票扫描逻辑（保留向后兼容）"""
        # 空实现，保持向后兼容性
        # 实际扫描逻辑已移至 _scan_single_stock 方法
        return []
    
    def _create_scan_result(self, scan_items: List[Any], total_scanned: int, scan_parameters: Any) -> Any:
        """创建扫描结果对象"""
        scan_time = datetime.now()
        return ScanResultFactory.create_lifting_result(
            result_items=scan_items,
            total_scanned=total_scanned,
            scan_time=scan_time,
            scan_parameters=scan_parameters
        )
    
    def _get_csv_headers(self) -> List[str]:
        """获取CSV文件的列标题"""
        return [
            '股票代码', '股票名称', '市场', '显示名称',
            '开始日期', '结束日期', '持续天数', '窗口涨幅(%)',
            '总抬升区域数', '平均涨幅(%)', '最大涨幅(%)', '平均持续天数'
        ]
    
    def _format_csv_row(self, result_item: Any) -> List[Any]:
        """将结果项格式化为CSV行数据"""
        region = result_item.last_lifting_region
        stats = result_item.statistics
        
        return [
            result_item.stock_info.symbol,
            result_item.stock_info.name,
            result_item.stock_info.market,
            result_item.stock_info.display_name,
            region['start_date'][:10],
            region['end_date'][:10],
            region['duration_days'],
            round(region['window_gain'], 2),
            result_item.total_regions,
            round(stats['avg_gain'], 2),
            round(stats['max_gain'], 2),
            round(stats['avg_duration'], 1)
        ]
    
    def _generate_auto_output_path(self) -> str:
        """生成自动输出文件路径
        
        Returns:
            str: 自动生成的输出文件路径
        """
        timestamp = datetime.now().strftime(settings.export.filename_timestamp_format)
        output_dir = settings.get_export_path()
        os.makedirs(output_dir, exist_ok=True)
        return str(output_dir / f"lifting_scan_results_{timestamp}.json")
    
    def _save_results(self, scan_result: Any, output_file: str) -> None:
        """保存扫描结果到文件
        
        Args:
            scan_result: 扫描结果对象
            output_file: 输出文件路径
        """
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
                'scan_parameters': scan_result.scan_parameters.to_dict() if scan_result.scan_parameters else {},
                'result_items': [item.to_dict() for item in scan_result.result_items]
            }
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(result_dict, f, ensure_ascii=False, indent=2)
            
            print(f"\n结果已保存到: {output_file}")
            
        except Exception as e:
            self.logger.error(f"保存结果失败: {str(e)}")
            print(f"保存结果失败: {str(e)}")
    

    

    

        
    def execute(self, 
                source: str = None,
                market: str = None,
                refresh_data: bool = True,
                force_refresh_days: int = None,
                output_file: str = None,
                scan_scope: str = 'watchlist',
                recent_signals_only: bool = False,
                output_csv: bool = True,
                slow_refresh: bool = False,
                **kwargs) -> ScanResult:
        """
        执行底部抬升扫描
        
        Args:
            source: 自选股来源过滤
            market: 市场过滤
            refresh_data: 是否刷新数据到最新
            force_refresh_days: 强制刷新指定天数范围内的数据
            output_file: 输出文件路径
            scan_scope: 扫描范围 ('watchlist'=自选股票, 'all'=全局股票)
            recent_signals_only: 是否仅显示最近1周内的信号
            output_csv: 是否同时输出CSV格式文件（默认True）
            slow_refresh: 是否启用慢刷新模式
            **kwargs: 其他参数
            
        Returns:
            ScanResult: 统一的扫描结果对象
        """
        # 调用基类的统一执行流程
        return super().execute(
            source=source,
            market=market,
            refresh_data=refresh_data,
            force_refresh_days=force_refresh_days,
            output_file=output_file,
            scan_scope=scan_scope,
            output_csv=output_csv,
            slow_refresh=slow_refresh,
            recent_signals_only=recent_signals_only,
            **kwargs
        )
    

    
    def _scan_lifting_patterns(self, watchlist: List[Dict[str, str]], recent_signals_only: bool = False) -> List[Dict[str, Any]]:
        """扫描底部抬升模式"""
        lifting_stocks = []
        total = len(watchlist)
        
        # 计算扫描日期范围（最近1个月）
        end_date = datetime.now().strftime('%Y-%m-%d')
        start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        
        for i, stock in enumerate(watchlist, 1):
            symbol = stock['symbol']
            market = stock['market']
            name = stock.get('name', '')
            
            try:
                print(f"  [{i}/{total}] 分析 {symbol} ({market}) {name}...")
                
                # 获取股票数据
                stock_data = self.stock_repo.get_ohlcv_dataframe(
                    symbol=symbol,
                    market=market,
                    start_date=start_date,
                    end_date=end_date
                )
                
                if stock_data.empty or len(stock_data) < 20:
                    print(f"    - 数据不足，跳过")
                    continue
                
                # 重置索引，将date从索引转为普通列
                stock_data = stock_data.reset_index()
                
                # 运行底部抬升算法
                result = self.lifting_indicator.calculate(
                    data=stock_data,
                    min_points=3,
                    window=20,
                    min_gap=2,
                    max_range=0.1,
                    span=2
                )
                
                regions = result.get('regions', [])
                if regions:
                    # 找到最后一个抬升区域
                    last_region = regions[-1]
                    
                    # 检查是否在最近1个月内
                    region_end_date = pd.to_datetime(last_region['end_date'])
                    one_month_ago = datetime.now() - timedelta(days=30)
                    
                    # 如果启用了recent_signals_only，额外检查是否在最近1周内
                    is_in_time_range = region_end_date >= one_month_ago
                    if recent_signals_only:
                        one_week_ago = datetime.now() - timedelta(days=7)
                        is_in_time_range = is_in_time_range and region_end_date >= one_week_ago
                    
                    if is_in_time_range:
                        lifting_info = {
                            'symbol': symbol,
                            'market': market,
                            'name': name,
                            'display_name': format_stock_display_name(symbol, market, name),
                            'last_lifting_region': {
                                'start_date': str(last_region['start_date']),
                                'end_date': str(last_region['end_date']),
                                'window_gain': round(last_region['window_gain'], 2),
                                'duration_days': (pd.to_datetime(last_region['end_date']) - pd.to_datetime(last_region['start_date'])).days,
                                'minima_count': len(last_region['minima_prices'])
                            },
                            'total_regions': len(regions),
                            'statistics': result.get('statistics', {})
                        }
                        lifting_stocks.append(lifting_info)
                        print(f"    ✓ 发现底部抬升 (涨幅: {last_region['window_gain']:.2f}%)")
                    else:
                        if recent_signals_only:
                            print(f"    - 有抬升区域但不在最近1周内")
                        else:
                            print(f"    - 有抬升区域但不在最近1个月内")
                else:
                    print(f"    - 未发现底部抬升")
                    
            except Exception as e:
                print(f"    ✗ 分析失败: {str(e)}")
                continue
        
        return lifting_stocks
    
    def _print_results(self, scan_result: Any) -> None:
        """打印扫描结果"""
        lifting_stocks = scan_result.result_items
        total_scanned = scan_result.total_scanned
        scan_time = scan_result.scan_time
        scan_parameters = scan_result.scan_parameters
        scan_period = scan_parameters.scan_period if scan_parameters else '最近1个月'
        
        print(f"\n" + "="*60)
        print(f"底部抬升扫描结果")
        print(f"="*60)
        # 处理scan_time可能是字符串或datetime对象的情况
        if isinstance(scan_time, str):
            print(f"扫描时间: {scan_time}")
        else:
            print(f"扫描时间: {scan_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"扫描范围: {scan_period}")
        print(f"总扫描股票: {total_scanned} 只")
        print(f"发现底部抬升: {len(lifting_stocks)} 只")
        print(f"命中率: {len(lifting_stocks)/total_scanned*100:.1f}%" if total_scanned > 0 else "命中率: 0%")
        
        if lifting_stocks:
            print(f"\n发现底部抬升的股票:")
            print(f"{'-'*80}")
            print(f"{'序号':<4} {'股票':<20} {'时间范围':<25} {'涨幅':<8} {'持续天数':<8}")
            print(f"{'-'*80}")
            
            for i, stock in enumerate(lifting_stocks, 1):
                region = stock.last_lifting_region
                start_date = region['start_date'][:10]  # 只取日期部分
                end_date = region['end_date'][:10]
                time_range = f"{start_date} ~ {end_date}"
                gain = f"{region['window_gain']:.2f}%"
                duration = f"{region['duration_days']}天"
                
                print(f"{i:<4} {stock.stock_info.display_name:<20} {time_range:<25} {gain:<8} {duration:<8}")
        else:
            print(f"\n未发现任何底部抬升股票")
    

    

    



def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='扫描自选股票底部抬升')
    
    # 添加基类通用参数
    LiftingScanCommand.add_common_arguments(parser)
    
    # 添加特定于底部抬升扫描的参数
    parser.add_argument('--recent-signals-only', action='store_true',
                       help='仅显示最近1周内的信号')
    
    args = parser.parse_args()
    
    # 设置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    try:
        scanner = LiftingScanCommand()
        
        # 解析通用参数
        common_params = LiftingScanCommand.parse_common_arguments(args)
        
        # 执行扫描
        result = scanner.execute(
            recent_signals_only=args.recent_signals_only,
            **common_params
        )
        
        print(f"\n扫描完成!")
        
    except Exception as e:
        print(f"扫描失败: {str(e)}")
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())