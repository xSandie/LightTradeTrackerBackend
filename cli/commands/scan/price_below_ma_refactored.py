#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
重构后的现价低于均价扫描命令

基于BaseScanCommand抽象基类的重构实现，展示了如何使用新的抽象接口。

使用示例:
    python price_below_ma_refactored.py --ma-period 150
    python price_below_ma_refactored.py --scan-scope all --ma-period 150 --market cn
    python price_below_ma_refactored.py --ma-period 150 --deviation-threshold -5.0
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))


import argparse
import json
from datetime import datetime
from typing import List, Dict, Any, Optional

from base_scan_command import BaseScanCommand
from indicators.ma.price_below_ma import PriceBelowMAIndicator
from models.scan_interface import ScanResult, PriceBelowMAScanParameters, StockInfo, PriceBelowMAScanResultItem
from models.scan_result_factory import ScanResultFactory
from utils import format_utils


class PriceBelowMAScanCommandRefactored(BaseScanCommand):
    """重构后的现价低于均价扫描命令
    
    继承BaseScanCommand，实现具体的价格低于均线扫描逻辑。
    """
    
    def _setup_indicators(self) -> None:
        """设置技术指标"""
        self.indicator = PriceBelowMAIndicator()
    
    def _get_scan_parameters(self, **kwargs) -> Dict[str, Any]:
        """获取扫描参数"""
        return {
            'ma_period': kwargs.get('ma_period', 150),
            'price_type': kwargs.get('price_type', 'close'),
            'timeframe': kwargs.get('timeframe', 'D'),
            'deviation_threshold': kwargs.get('deviation_threshold'),
            'source': kwargs.get('source'),
            'market': kwargs.get('market'),
            'refresh_data': kwargs.get('refresh_data', True),
            'force_refresh': kwargs.get('force_refresh', False),
            'scan_scope': kwargs.get('scan_scope', 'watchlist')
        }
    
    def _scan_stocks(self, stocks: List[Dict[str, Any]], **kwargs) -> List[Dict[str, Any]]:
        """执行价格低于均线扫描"""
        ma_period = kwargs.get('ma_period', 150)
        price_type = kwargs.get('price_type', 'close')
        timeframe = kwargs.get('timeframe', 'D')
        deviation_threshold = kwargs.get('deviation_threshold')
        
        qualified_stocks = []
        
        print(f"\n开始扫描 {len(stocks)} 只股票...")
        print(f"扫描条件: {ma_period}{'日' if timeframe == 'D' else '周' if timeframe == 'W' else '月'}均线, 价格类型: {price_type}")
        if deviation_threshold is not None:
            print(f"偏离度阈值: {deviation_threshold}%")
        
        for i, stock in enumerate(stocks, 1):
            try:
                print(f"\r扫描进度: {i}/{len(stocks)} - {stock['symbol']}", end='', flush=True)
                
                result = self.indicator.analyze_stock(
                    stock['symbol'], stock['market'],
                    ma_period=ma_period, 
                    price_type=price_type,
                    timeframe=timeframe
                )
                
                if (result.get('data_sufficient') and 
                    result.get('signal') and 
                    (deviation_threshold is None or 
                     result.get('deviation_pct', 0) <= deviation_threshold)):
                    
                    qualified_stocks.append({
                        'symbol': stock['symbol'],
                        'market': stock['market'],
                        'name': stock['name'],
                        'current_price': result['current_price'],
                        'ma_value': result['ma_value'],
                        'deviation_pct': result['deviation_pct'],
                        'timeframe': timeframe,
                        'timeframe_name': result.get('timeframe_name', '日'),
                        'recommendation': self.indicator.get_recommendation(result)
                    })
                    
            except Exception as e:
                self.logger.error(f"分析股票 {stock['symbol']} 失败: {str(e)}")
        
        print()  # 换行
        
        # 按偏离程度排序（从最低到最高）
        qualified_stocks.sort(key=lambda x: x['deviation_pct'])
        
        print(f"扫描完成，找到 {len(qualified_stocks)} 只符合条件的股票")
        return qualified_stocks
    
    def _create_scan_result(self, scan_items: List[Any], 
                           total_scanned: int, 
                           scan_parameters: Dict[str, Any]) -> ScanResult:
        """创建扫描结果"""
        # 转换为ScanResultItem对象
        result_items = []
        for item in scan_items:
            stock_info = StockInfo(
                symbol=item['symbol'],
                market=item['market'],
                name=item['name']
            )
            
            result_item = PriceBelowMAScanResultItem(
                stock_info=stock_info,
                current_price=item['current_price'],
                ma_value=item['ma_value'],
                deviation_pct=item['deviation_pct'],
                recommendation=item['recommendation']
            )
            result_items.append(result_item)
        
        # 创建扫描参数对象
        scan_params = PriceBelowMAScanParameters(
            ma_period=scan_parameters['ma_period'],
            price_type=scan_parameters['price_type'],
            deviation_threshold=scan_parameters.get('deviation_threshold'),
            source=scan_parameters.get('source'),
            market=scan_parameters.get('market'),
            refresh_data=scan_parameters['refresh_data'],
            scan_scope=scan_parameters['scan_scope']
        )
        
        return ScanResultFactory.create_price_below_ma_result(
            result_items=result_items,
            total_scanned=total_scanned,
            scan_time=datetime.now(),
            scan_parameters=scan_params
        )
    
    def _print_results(self, scan_result: ScanResult) -> None:
        """打印扫描结果"""
        print(f"\n{'='*80}")
        print(f"现价低于均价扫描结果")
        print(f"{'='*80}")
        
        # 打印扫描参数
        params = scan_result.scan_parameters
        if hasattr(params, 'ma_period'):
            timeframe_name = '日' if not hasattr(params, 'timeframe') else {
                'D': '日', 'W': '周', 'M': '月'
            }.get(getattr(params, 'timeframe', 'D'), '日')
            
            print(f"扫描参数: {params.ma_period}{timeframe_name}均线, 价格类型: {params.price_type}")
            if params.deviation_threshold is not None:
                print(f"偏离度阈值: {params.deviation_threshold}%")
            print(f"扫描范围: {'自选股' if params.scan_scope == 'watchlist' else '全市场'}")
            if params.source:
                print(f"数据源: {params.source}")
            if params.market:
                print(f"市场: {params.market}")
        
        print(f"扫描时间: {scan_result.scan_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"总扫描股票: {scan_result.total_scanned}")
        print(f"符合条件股票: {scan_result.hit_count}")
        print(f"命中率: {scan_result.hit_rate:.2%}")
        
        if scan_result.hit_count == 0:
            print("\n未找到符合条件的股票")
            return
        
        print(f"\n{'序号':<4} {'股票代码':<10} {'股票名称':<12} {'当前价格':<10} {'均线价格':<10} {'偏离度':<10} {'建议':<20}")
        print("-" * 80)
        
        for i, item in enumerate(scan_result.result_items, 1):
            if hasattr(item, 'stock_info'):
                symbol = item.stock_info.symbol
                name = format_utils.truncate_string(item.stock_info.name, 10)
                current_price = f"{item.current_price:.2f}"
                ma_value = f"{item.ma_value:.2f}"
                deviation = f"{item.deviation_pct:.2f}%"
                recommendation = format_utils.truncate_string(item.recommendation, 18)
                
                print(f"{i:<4} {symbol:<10} {name:<12} {current_price:<10} {ma_value:<10} {deviation:<10} {recommendation:<20}")
    
    def _save_results(self, scan_result: ScanResult, output_file: str) -> None:
        """保存扫描结果到文件"""
        try:
            # 准备保存的数据
            save_data = {
                'scan_type': 'price_below_ma',
                'scan_time': scan_result.scan_time.isoformat(),
                'total_scanned': scan_result.total_scanned,
                'hit_count': scan_result.hit_count,
                'hit_rate': scan_result.hit_rate,
                'scan_parameters': scan_result.scan_parameters.to_dict() if hasattr(scan_result.scan_parameters, 'to_dict') else {},
                'results': []
            }
            
            # 添加结果项
            for item in scan_result.result_items:
                if hasattr(item, 'to_dict'):
                    save_data['results'].append(item.to_dict())
                else:
                    # 兼容性处理
                    save_data['results'].append({
                        'symbol': getattr(item, 'symbol', ''),
                        'market': getattr(item, 'market', ''),
                        'name': getattr(item, 'name', ''),
                        'current_price': getattr(item, 'current_price', 0),
                        'ma_value': getattr(item, 'ma_value', 0),
                        'deviation_pct': getattr(item, 'deviation_pct', 0)
                    })
            
            # 保存到文件
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(save_data, f, ensure_ascii=False, indent=2)
            
            print(f"\n扫描结果已保存到: {output_file}")
            
        except Exception as e:
            self.logger.error(f"保存结果失败: {str(e)}")
            print(f"保存结果失败: {str(e)}")
    
    def _generate_auto_output_path(self) -> str:
        """生成自动输出文件路径"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        return f"price_below_ma_scan_{timestamp}.json"


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='现价低于均价扫描命令（重构版）')
    
    # 基础参数
    parser.add_argument('--source', type=str, help='自选股来源过滤')
    parser.add_argument('--market', type=str, help='市场过滤')
    parser.add_argument('--no-refresh', action='store_true', help='不刷新数据')
    parser.add_argument('--force-refresh', action='store_true', help='强制刷新数据')
    parser.add_argument('--output-file', type=str, help='输出文件路径')
    parser.add_argument('--scan-scope', choices=['watchlist', 'all'], default='watchlist', help='扫描范围')
    
    # 指标特定参数
    parser.add_argument('--ma-period', type=int, default=150, help='均线周期，默认150')
    parser.add_argument('--price-type', choices=['close', 'open', 'high', 'low'], default='close', help='价格类型，默认收盘价')
    parser.add_argument('--timeframe', choices=['D', 'W', 'M'], default='D', help='时间框架：D(日)/W(周)/M(月)，默认日线')
    parser.add_argument('--deviation-threshold', type=float, help='偏离度阈值（%），只显示偏离度小于等于此值的股票')
    
    args = parser.parse_args()
    
    # 创建扫描命令实例
    scan_command = PriceBelowMAScanCommandRefactored()
    
    try:
        # 执行扫描
        result = scan_command.execute(
            source=args.source,
            market=args.market,
            refresh_data=not args.no_refresh,
            force_refresh=args.force_refresh,
            output_file=args.output_file,
            scan_scope=args.scan_scope,
            ma_period=args.ma_period,
            price_type=args.price_type,
            timeframe=args.timeframe,
            deviation_threshold=args.deviation_threshold
        )
        
        return 0
        
    except KeyboardInterrupt:
        print("\n扫描被用户中断")
        return 1
    except Exception as e:
        print(f"扫描执行失败: {str(e)}")
        return 1


if __name__ == "__main__":
    exit(main())