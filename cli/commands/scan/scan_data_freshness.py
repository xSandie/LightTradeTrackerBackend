#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据刷新状态扫描脚本

扫描股票数据的刷新状态，识别数据过期或缺失的股票。
支持按市场过滤，支持JSON和CSV两种输出格式。

使用示例:
    python scan_data_freshness.py --market cn --max-days-behind 5
    python scan_data_freshness.py --max-days-behind 10 --output /tmp/scan_result.json
    python scan_data_freshness.py --market us --max-days-behind 3 --output /tmp/scan_result.csv
"""

import os
import sys
import argparse
import logging
from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional
import json
from pathlib import Path

# 添加项目根目录到Python路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, project_root)

try:
    from base_scan_command import BaseScanCommand
    from config.settings import settings
except ImportError as e:
    print(f"导入错误: {e}")
    print("请确保项目依赖已正确安装")
    raise


# 数据结构定义
class DataFreshnessResult:
    """数据刷新状态扫描结果"""
    
    def __init__(self, scan_time: datetime, latest_trading_day: date, 
                 max_days_behind: int, markets_scanned: List[str],
                 outdated_stocks: List[Dict], no_data_stocks: List[Dict],
                 total_scanned: int):
        self.scan_time = scan_time
        self.latest_trading_day = latest_trading_day
        self.max_days_behind = max_days_behind
        self.markets_scanned = markets_scanned
        self.outdated_stocks = outdated_stocks
        self.no_data_stocks = no_data_stocks
        self.total_scanned = total_scanned
        
        # 计算统计信息
        self.outdated_count = len(outdated_stocks)
        self.no_data_count = len(no_data_stocks)
        
        # 为基类兼容性添加result_items属性
        self.result_items = outdated_stocks + no_data_stocks
        self.hit_count = len(self.result_items)


class DataFreshnessScanner(BaseScanCommand):
    """数据刷新状态扫描器
    
    继承BaseScanCommand，用于检查股票数据库中哪些股票的日线数据没有更新到最新的交易日。
    """
    
    def __init__(self):
        """初始化扫描器"""
        super().__init__()
        
    def _setup_indicators(self) -> None:
        """设置指标（数据刷新扫描不需要技术指标）"""
        pass
    
    def _get_scan_parameters(self, **kwargs) -> Dict[str, Any]:
        """获取扫描参数"""
        return {
            'market': kwargs.get('market'),
            'max_days_behind': kwargs.get('max_days_behind', 1),
            'scan_scope': kwargs.get('scan_scope', 'all'),
            'source': kwargs.get('source'),
            'refresh_data': kwargs.get('refresh_data', False)  # 数据刷新扫描不需要刷新数据
        }
    
    def get_latest_trading_day(self) -> date:
        """获取最新的交易日
        
        对于周末，返回周五的日期。
        对于工作日，返回当天日期。
        
        Returns:
            date: 最新交易日
        """
        today = date.today()
        weekday = today.weekday()  # 0=Monday, 6=Sunday
        
        if weekday == 5:  # 周六
            return today - timedelta(days=1)  # 返回周五
        elif weekday == 6:  # 周日
            return today - timedelta(days=2)  # 返回周五
        else:
            return today  # 工作日返回当天
    
    def _scan_stocks_with_data(self, stocks: List[Dict[str, Any]], **kwargs) -> List[Any]:
        """重写基类方法，确保即使无数据的股票也会被扫描
        
        Args:
            stocks: 待扫描的股票列表
            **kwargs: 扫描参数
            
        Returns:
            List[Any]: 扫描结果项列表
        """
        scan_results = []
        
        for stock in stocks:
            try:
                # 获取股票数据（但不跳过无数据的股票）
                data = self._get_stock_data(
                    stock['symbol'], 
                    stock['market'],
                    force_update=kwargs.get('force_update', False)
                )
                
                # 对于数据刷新扫描，即使数据为空也要调用扫描逻辑
                result = self._scan_single_stock(stock, data, **kwargs)
                if result is not None:
                    # 处理返回单个对象或列表的情况
                    if isinstance(result, list):
                        scan_results.extend(result)
                    else:
                        scan_results.append(result)
                        
            except Exception as e:
                self.logger.error(f"扫描股票 {stock['symbol']} 失败: {str(e)}")
                continue
        
        return scan_results
    
    def _scan_single_stock(self, stock: Dict[str, Any], data: Any, **kwargs) -> Optional[Dict[str, Any]]:
        """扫描单只股票的数据刷新状态
        
        Args:
            stock: 股票信息字典，包含symbol和market
            data: 股票数据（对于数据刷新扫描，这个参数不使用，直接查询数据库）
            **kwargs: 其他参数
            
        Returns:
            如果股票数据过期或缺失，返回问题信息字典；否则返回None
        """
        symbol = stock['symbol']
        market = stock['market']
        max_days_behind = kwargs.get('max_days_behind', 1)
        latest_trading_day = self.get_latest_trading_day()
        
        try:
            # 获取股票的最新数据日期
            latest_date = self.stock_repo.get_latest_date(symbol, market)
            
            if latest_date is None:
                # 没有数据的股票，判定为落后
                self.logger.debug(f"股票 {symbol} ({market}) 暂无数据，判定为落后")
                return {
                    'symbol': symbol,
                    'market': market,
                    'status': 'outdated',
                    'latest_date': None,
                    'days_behind': float('inf'),  # 无数据视为无限落后
                    'message': '暂无数据（判定为落后）'
                }
            else:
                # 计算落后天数
                days_behind = (latest_trading_day - latest_date).days
                
                if days_behind > max_days_behind:
                    self.logger.debug(f"股票 {symbol} ({market}) 数据落后 {days_behind} 天")
                    return {
                        'symbol': symbol,
                        'market': market,
                        'status': 'outdated',
                        'latest_date': latest_date.isoformat(),
                        'days_behind': days_behind,
                        'message': f'数据落后 {days_behind} 天'
                    }
                else:
                    # 数据是最新的，不返回结果
                    return None
        
        except Exception as e:
            self.logger.warning(f"检查股票 {symbol} ({market}) 失败: {str(e)}")
            return {
                'symbol': symbol,
                'market': market,
                'status': 'error',
                'latest_date': None,
                'days_behind': None,
                'message': f'检查失败: {str(e)}'
            }
    
    def _scan_stocks(self, stocks: List[Dict[str, Any]], **kwargs) -> List[Dict[str, Any]]:
        """保留向后兼容的方法（不使用，新架构使用_scan_single_stock）"""
        # 这个方法不会被调用，因为新架构使用 _scan_stocks_with_data -> _scan_single_stock
        return []
    
    def _create_scan_result(self, scan_items: List[Any], 
                           total_scanned: int, 
                           scan_parameters: Any) -> DataFreshnessResult:
        """创建扫描结果对象"""
        # 分离过期股票和无数据股票
        outdated_stocks = [item for item in scan_items if item['status'] == 'outdated']
        no_data_stocks = [item for item in scan_items if item['status'] == 'error']  # 只有错误状态的股票归为no_data_stocks
        
        # 进一步分离有数据但过期的股票和无数据的股票（用于统计显示）
        outdated_with_data = [item for item in outdated_stocks if item['latest_date'] is not None]
        outdated_no_data = [item for item in outdated_stocks if item['latest_date'] is None]
        
        # 获取扫描的市场列表
        markets_scanned = list(set(item['market'] for item in scan_items)) if scan_items else []
        if not markets_scanned and scan_parameters.get('market'):
            markets_scanned = [scan_parameters['market']] if isinstance(scan_parameters['market'], str) else scan_parameters['market']
        
        return DataFreshnessResult(
            scan_time=datetime.now(),
            latest_trading_day=self.get_latest_trading_day(),
            max_days_behind=scan_parameters.get('max_days_behind', 1),
            markets_scanned=markets_scanned,
            outdated_stocks=outdated_stocks,
            no_data_stocks=no_data_stocks,
            total_scanned=total_scanned
        )
    
    def _get_csv_headers(self) -> List[str]:
        """获取CSV文件的列标题"""
        return ['股票代码', '市场', '状态', '最新数据日期', '落后天数', '说明']
    
    def _format_csv_row(self, result_item: Any) -> List[Any]:
        """将结果项格式化为CSV行数据"""
        days_behind = result_item['days_behind']
        if days_behind == float('inf'):
            days_behind_str = '无数据'
        elif days_behind is None:
            days_behind_str = ''
        else:
            days_behind_str = str(days_behind)
            
        return [
            result_item['symbol'],
            result_item['market'],
            result_item['status'],
            result_item['latest_date'] or '',
            days_behind_str,
            result_item['message']
        ]
    
    def _print_results(self, scan_result: DataFreshnessResult) -> None:
        """打印扫描结果"""
        # 分离有数据但过期的股票和无数据的股票
        outdated_with_data = [item for item in scan_result.outdated_stocks if item['latest_date'] is not None]
        outdated_no_data = [item for item in scan_result.outdated_stocks if item['latest_date'] is None]
        
        print(f"\n=== 扫描结果摘要 ===")
        print(f"扫描时间: {scan_result.scan_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"最新交易日: {scan_result.latest_trading_day}")
        print(f"扫描市场: {', '.join(scan_result.markets_scanned) if scan_result.markets_scanned else '所有市场'}")
        print(f"总检查股票数: {scan_result.total_scanned}")
        print(f"数据落后股票数: {scan_result.outdated_count} (其中无数据: {len(outdated_no_data)}, 有数据但过期: {len(outdated_with_data)})")
        print(f"检查失败股票数: {scan_result.no_data_count}")
        
        # 如果有落后股票，显示前10个
        if scan_result.outdated_stocks:
            print(f"\n=== 数据落后股票示例（前10个）===")
            for stock in scan_result.outdated_stocks[:10]:
                print(f"{stock['symbol']} ({stock['market']}): {stock['message']}")
            
            if len(scan_result.outdated_stocks) > 10:
                print(f"... 还有 {len(scan_result.outdated_stocks) - 10} 只股票，详见结果文件")
    
    def _save_results(self, scan_result: DataFreshnessResult, output_file: str) -> None:
        """保存扫描结果到文件"""
        # 构建结果字典
        result_dict = {
            'scan_time': scan_result.scan_time.isoformat(),
            'latest_trading_day': scan_result.latest_trading_day.isoformat(),
            'max_days_behind': scan_result.max_days_behind,
            'markets_scanned': scan_result.markets_scanned,
            'outdated_stocks': scan_result.outdated_stocks + scan_result.no_data_stocks,
            'summary': {
                'total_stocks_checked': scan_result.total_scanned,
                'outdated_stocks_count': scan_result.outdated_count,
                'stocks_without_data': scan_result.no_data_count
            }
        }
        
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 根据文件扩展名选择保存格式
        if output_path.suffix.lower() == '.csv':
            self._save_as_csv_format(result_dict, output_path)
        else:
            self._save_as_json_format(result_dict, output_path)
        
        self.logger.info(f"扫描结果已保存到: {output_file}")
    
    def _generate_auto_output_path(self) -> str:
        """生成自动输出文件路径"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return str(settings.get_export_path() / f"data_freshness_scan_{timestamp}.json")
    
    def _save_as_json_format(self, results: Dict[str, Any], output_path: Path):
        """保存为JSON格式"""
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
    
    def _save_as_csv_format(self, results: Dict[str, Any], output_path: Path):
        """保存为CSV格式"""
        import csv
        
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # 写入标题行
            writer.writerow(['股票代码', '市场', '状态', '最新数据日期', '落后天数', '说明'])
            
            # 写入所有问题股票数据
            for stock in results.get('outdated_stocks', []):
                writer.writerow([
                    stock['symbol'],
                    stock['market'],
                    stock['status'],
                    stock['latest_date'] or '',
                    stock['days_behind'] or '',
                    stock['message']
                ])


def setup_logging(level: str = 'INFO'):
    """设置日志配置"""
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='扫描数据库中日线数据未刷新到最新开盘日期的股票',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  %(prog)s                                    # 扫描所有市场
  %(prog)s --market cn                        # 扫描指定市场
  %(prog)s --max-days-behind 2                # 允许最大落后2天
  %(prog)s --output results.json              # 指定输出文件
  %(prog)s --log-level DEBUG                  # 启用调试日志
        """
    )
    
    parser.add_argument(
        '--market', 
        help='要扫描的市场代码，如 cn, us，不指定则扫描所有市场'
    )
    
    parser.add_argument(
        '--max-days-behind',
        type=int,
        default=1,
        help='允许的最大落后天数，默认为1天'
    )
    
    parser.add_argument(
        '--output',
        help='输出文件路径，不指定则自动生成'
    )
    
    parser.add_argument(
        '--log-level',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        default='INFO',
        help='日志级别，默认为INFO'
    )
    
    args = parser.parse_args()
    
    # 设置日志
    setup_logging(args.log_level)
    
    try:
        # 创建扫描器
        scanner = DataFreshnessScanner()
        
        # 执行扫描（使用基类的execute方法）
        scan_result = scanner.execute(
            market=args.market,
            max_days_behind=args.max_days_behind,
            output_file=args.output,
            scan_scope='all',  # 数据刷新扫描总是扫描所有股票
            refresh_data=False  # 数据刷新扫描不需要刷新数据
        )
        
        print(f"结果文件: {args.output or scanner._generate_auto_output_path()}")
        
    except Exception as e:
        logging.error(f"扫描失败: {str(e)}")
        sys.exit(1)


if __name__ == '__main__':
    main()