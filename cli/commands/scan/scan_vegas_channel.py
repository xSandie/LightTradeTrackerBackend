#!/usr/bin/env python3
# Vegas通道股票扫描工具

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))


import argparse
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
import logging
from dataclasses import dataclass

from indicators.ma.vegas_channel import VegasChannelIndicator
from repositories.watchlist_repository import WatchlistRepository
from repositories.a_stock_market_repository import AStockMarketRepository
from config.database import DatabaseManager
from utils.format_utils import format_number, format_percentage
from core.exceptions import StockAnalysisException
from cli.commands.scan.base_scan_command import BaseScanCommand
from utils.data_fetcher import get_stock_data_smart
import pandas as pd

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


@dataclass
class VegasChannelScanResultItem:
    """Vegas通道扫描结果项"""
    symbol: str
    name: str
    current_price: float
    latest_date: str
    signal_description: str
    recommendation: str
    fast_channel: Dict[str, Any]
    slow_channel: Dict[str, Any]
    parameters: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'symbol': self.symbol,
            'name': self.name,
            'current_price': self.current_price,
            'latest_date': self.latest_date,
            'signal_description': self.signal_description,
            'recommendation': self.recommendation,
            'fast_channel': self.fast_channel,
            'slow_channel': self.slow_channel,
            'parameters': self.parameters
        }


@dataclass
class VegasChannelScanParameters:
    """Vegas通道扫描参数"""
    scope: str = 'watchlist'
    fast_ma1: int = 144
    fast_ma2: int = 169
    slow_ma1: int = 576
    slow_ma2: int = 676
    min_signal_strength: float = 0.6
    min_volume_ratio: float = 1.0
    output_file: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'scope': self.scope,
            'fast_ma1': self.fast_ma1,
            'fast_ma2': self.fast_ma2,
            'slow_ma1': self.slow_ma1,
            'slow_ma2': self.slow_ma2,
            'min_signal_strength': self.min_signal_strength,
            'min_volume_ratio': self.min_volume_ratio,
            'output_file': self.output_file
        }


class VegasChannelScanCommand(BaseScanCommand):
    """Vegas通道扫描命令"""
    
    def __init__(self):
        super().__init__()
        self.indicator = None
    
    def _setup_indicators(self) -> None:
        """初始化指标"""
        self.indicator = VegasChannelIndicator()
    
    def _get_scan_parameters(self, source=None, market=None, refresh_data=True, 
                           force_refresh_days=None, scan_scope='watchlist', **kwargs) -> Dict[str, Any]:
        """获取扫描参数"""
        params = VegasChannelScanParameters(
            scope=scan_scope,
            fast_ma1=kwargs.get('fast_ma1', 144),
            fast_ma2=kwargs.get('fast_ma2', 169),
            slow_ma1=kwargs.get('slow_ma1', 576),
            slow_ma2=kwargs.get('slow_ma2', 676),
            min_signal_strength=kwargs.get('min_signal_strength', 0.6),
            min_volume_ratio=kwargs.get('min_volume_ratio', 1.0),
            output_file=kwargs.get('output_file')
        )
        return params.to_dict()
    
    def _scan_stocks(self, stocks: List[Dict[str, Any]], **kwargs) -> List[VegasChannelScanResultItem]:
        """扫描股票"""
        matched_stocks = []
        
        # 从kwargs中获取参数
        min_signal_strength = kwargs.get('min_signal_strength', 0.6)
        min_volume_ratio = kwargs.get('min_volume_ratio', 1.0)
        slow_ma1 = kwargs.get('slow_ma1', 576)
        slow_ma2 = kwargs.get('slow_ma2', 676)
        
        print(f"\n开始扫描...")
        
        for i, stock in enumerate(stocks, 1):
            try:
                # 显示进度
                if i % 50 == 0 or i == len(stocks):
                    print(f"进度: {i}/{len(stocks)} ({i/len(stocks)*100:.1f}%)")
                
                symbol = stock['symbol']
                name = stock['name']
                market = stock['market']
                
                # 获取股票数据
                stock_data = get_stock_data_smart(symbol, market, force_update=False)
                if stock_data.empty or len(stock_data) < max(slow_ma1, slow_ma2):
                    continue
                
                # 分析Vegas通道信号
                analysis_result = self.indicator.analyze_stock(symbol, market, stock_data)
                
                if analysis_result and analysis_result.get('signal_strength', 0) >= min_signal_strength:
                    result_item = VegasChannelScanResultItem(
                        symbol=symbol,
                        name=name,
                        market=market,
                        current_price=analysis_result['current_price'],
                        signal_status=analysis_result['signal_status'],
                        signal_strength=analysis_result['signal_strength'],
                        investment_advice=analysis_result['investment_advice'],
                        channel_upper=analysis_result['channel_upper'],
                        channel_lower=analysis_result['channel_lower'],
                        channel_width=analysis_result['channel_width'],
                        price_position=analysis_result['price_position'],
                        volume_ratio=analysis_result.get('volume_ratio', 1.0),
                        trend_direction=analysis_result['trend_direction'],
                        risk_level=analysis_result['risk_level']
                    )
                    matched_stocks.append(result_item)
                    
            except Exception as e:
                self.logger.warning(f"分析股票 {stock} 时出错: {e}")
                continue
        
        return matched_stocks
    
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
            symbol = stock['symbol']
            market = stock['market']
            name = stock['name']
            
            # 获取参数
            min_signal_strength = kwargs.get('min_signal_strength', 0.6)
            slow_ma1 = kwargs.get('slow_ma1', 576)
            slow_ma2 = kwargs.get('slow_ma2', 676)
            
            # 检查数据长度
            if data.empty or len(data) < max(slow_ma1, slow_ma2):
                return None
            
            # 分析Vegas通道信号
            analysis_result = self.indicator.analyze_stock(symbol, market, data)
            
            if analysis_result and analysis_result.get('signal_strength', 0) >= min_signal_strength:
                return VegasChannelScanResultItem(
                    symbol=symbol,
                    name=name,
                    current_price=analysis_result['current_price'],
                    latest_date=analysis_result.get('latest_date', ''),
                    signal_description=analysis_result.get('signal_status', ''),
                    recommendation=analysis_result.get('investment_advice', ''),
                    fast_channel=analysis_result.get('fast_channel', {}),
                    slow_channel=analysis_result.get('slow_channel', {}),
                    parameters=kwargs
                )
            return None
            
        except Exception as e:
            self.logger.warning(f"分析股票 {stock} 时出错: {e}")
            return None
    
    def _get_csv_headers(self) -> List[str]:
        """获取CSV文件的列标题
        
        Returns:
            List[str]: CSV列标题列表
        """
        return [
            '股票代码', '股票名称', '市场', '当前价格', '最新日期',
            '信号描述', '投资建议', '快速通道上轨', '快速通道下轨',
            '慢速通道上轨', '慢速通道下轨'
        ]
    
    def _format_csv_row(self, result_item: Any) -> List[Any]:
        """将结果项格式化为CSV行数据
        
        Args:
            result_item: 扫描结果项
            
        Returns:
            List[Any]: CSV行数据列表
        """
        fast_channel = result_item.fast_channel
        slow_channel = result_item.slow_channel
        
        return [
            result_item.symbol,
            result_item.name,
            getattr(result_item, 'market', 'cn'),
            result_item.current_price,
            result_item.latest_date,
            result_item.signal_description,
            result_item.recommendation,
            fast_channel.get('upper', ''),
            fast_channel.get('lower', ''),
            slow_channel.get('upper', ''),
            slow_channel.get('lower', '')
        ]
    
    def _create_scan_result(self, scan_items: List[Any], total_scanned: int, scan_parameters: Dict[str, Any]) -> Dict[str, Any]:
        """创建扫描结果"""
        return {
            'scan_time': datetime.now().isoformat(),
            'scan_parameters': scan_parameters,
            'total_scanned': total_scanned,
            'total_matched': len(scan_items),
            'matched_stocks': [stock.to_dict() for stock in scan_items]
        }
    
    def _print_results(self, scan_result: Dict[str, Any]) -> None:
        """打印扫描结果"""
        total_scanned = scan_result.get('total_scanned', 0)
        total_matched = scan_result.get('total_matched', 0)
        matched_stocks = scan_result.get('matched_stocks', [])
        
        print(f"\n扫描完成!")
        print(f"总计扫描: {total_scanned} 只股票")
        print(f"符合条件: {total_matched} 只股票")
        print("=" * 60)
        
        if matched_stocks:
            # 按信号强度排序（同时踩入双通道的排在前面）
            def sort_key(stock_dict):
                fast_in = stock_dict.get('fast_channel', {}).get('in_channel', False)
                slow_in = stock_dict.get('slow_channel', {}).get('in_channel', False)
                if fast_in and slow_in:
                    return 0  # 双通道
                elif fast_in:
                    return 1  # 快速通道
                elif slow_in:
                    return 2  # 慢速通道
                else:
                    return 3  # 其他
            
            matched_stocks.sort(key=sort_key)
            
            # 显示结果
            for i, stock in enumerate(matched_stocks, 1):
                print(f"{i}. {stock.get('symbol', '')} {stock.get('name', '')}")
                print(f"   当前价格: {format_number(stock.get('current_price', 0))} ({stock.get('latest_date', '')})")
                print(f"   信号状态: {stock.get('signal_description', '')}")
                print(f"   投资建议: {stock.get('recommendation', '')}")
                
                # 显示通道详情
                fast_channel = stock.get('fast_channel', {})
                if fast_channel.get('in_channel', False):
                    print(f"   快速通道: {format_number(fast_channel.get('lower', 0))} - {format_number(fast_channel.get('upper', 0))} (位置: {format_percentage(fast_channel.get('position_pct', 0)/100)})")
                
                slow_channel = stock.get('slow_channel', {})
                if slow_channel.get('in_channel', False):
                    print(f"   慢速通道: {format_number(slow_channel.get('lower', 0))} - {format_number(slow_channel.get('upper', 0))} (位置: {format_percentage(slow_channel.get('position_pct', 0)/100)})")
                
                print()
        else:
            print("没有找到符合条件的股票")
    
    def _save_results(self, scan_result: Dict[str, Any], output_file: str) -> None:
        """保存扫描结果到文件"""
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(scan_result, f, ensure_ascii=False, indent=2)
            print(f"\n结果已保存到: {output_file}")
        except Exception as e:
            print(f"保存结果失败: {e}")
    
    def _generate_auto_output_path(self) -> str:
        """生成自动输出文件路径"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        return f"vegas_channel_scan_{timestamp}.json"


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='Vegas通道股票扫描工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 使用默认参数扫描自选股
  python scan_vegas_channel.py
  
  # 扫描全市场，使用自定义快速通道参数
  python scan_vegas_channel.py --scope all --fast-ma1 89 --fast-ma2 144
  
  # 只扫描快速通道，保存结果到文件
  python scan_vegas_channel.py --channel-type fast --output vegas_results.json
  
  # 只扫描慢速通道
  python scan_vegas_channel.py --channel-type slow --slow-ma1 377 --slow-ma2 576
        """
    )
    
    # 基本参数
    parser.add_argument('--scope', choices=['watchlist', 'all'], default='watchlist',
                       help='扫描范围: watchlist(自选股) 或 all(全市场), 默认: watchlist')
    
    parser.add_argument('--output', '-o', type=str,
                       help='输出文件路径 (JSON格式)')
    
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='显示详细日志')
    
    # Vegas通道参数
    parser.add_argument('--fast-ma1', type=int, default=144,
                       help='快速通道第一条均线周期, 默认: 144')
    
    parser.add_argument('--fast-ma2', type=int, default=169,
                       help='快速通道第二条均线周期, 默认: 169')
    
    parser.add_argument('--slow-ma1', type=int, default=576,
                       help='慢速通道第一条均线周期, 默认: 576')
    
    parser.add_argument('--slow-ma2', type=int, default=676,
                       help='慢速通道第二条均线周期, 默认: 676')
    
    parser.add_argument('--channel-type', choices=['fast', 'slow', 'both'], default='both',
                       help='通道类型: fast(快速), slow(慢速), both(双通道), 默认: both')
    
    parser.add_argument('--price-type', choices=['open', 'high', 'low', 'close'], default='close',
                       help='价格类型, 默认: close')
    
    args = parser.parse_args()
    
    # 参数验证
    if args.fast_ma1 <= 0 or args.fast_ma2 <= 0 or args.slow_ma1 <= 0 or args.slow_ma2 <= 0:
        print("错误: 所有均线周期必须大于0")
        return
    
    if args.fast_ma1 >= args.fast_ma2:
        print("错误: 快速通道第二条均线周期必须大于第一条")
        return
    
    if args.slow_ma1 >= args.slow_ma2:
        print("错误: 慢速通道第二条均线周期必须大于第一条")
        return
    
    # 设置日志级别
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        # 创建扫描命令并执行
        scan_command = VegasChannelScanCommand()
        scan_command.verbose = args.verbose
        scan_command.execute(
            scan_scope=args.scope,
            output_file=args.output,
            fast_ma1=args.fast_ma1,
            fast_ma2=args.fast_ma2,
            slow_ma1=args.slow_ma1,
            slow_ma2=args.slow_ma2,
            channel_type=args.channel_type,
            price_type=args.price_type
        )
    except KeyboardInterrupt:
        print("\n扫描被用户中断")
    except Exception as e:
        print(f"扫描过程中发生错误: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()


if __name__ == '__main__':
    main()