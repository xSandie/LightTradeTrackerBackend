#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
清理无效股票脚本

检测并清理数据库中不存在或已退市的股票，通过验证股票数据的可用性来标记无效股票。
"""

import logging
import sys
import time
from datetime import datetime, timedelta
from typing import List, Dict, Any

# 添加项目根目录到Python路径
sys.path.append('/Users/xiangshuhan/Documents/code/python/projects/investing')

from config.database import db_manager
from repositories.a_stock_market_repository import AStockMarketRepository
from repositories.stock_repository import DailyStockRepository
from core.models import AStockMarketDTO


class InvalidStockCleaner:
    """无效股票清理器"""
    
    def __init__(self):
        self.logger = logging.getLogger(self.__class__.__name__)
        self.a_stock_repo = AStockMarketRepository(db_manager)
        self.stock_repo = DailyStockRepository(db_manager)
        
    def check_stock_validity(self, symbol: str) -> bool:
        """
        检查股票是否有效
        
        Args:
            symbol: 股票代码
            
        Returns:
            bool: 股票是否有效
        """
        try:
            # 方法1: 尝试获取最近的股票数据
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=30)  # 检查最近30天
            
            # 检查数据库中是否有最近的数据
            recent_data = self.stock_repo.get_stock_data(
                symbol=symbol,
                market='cn',
                start_date=start_date.strftime('%Y-%m-%d'),
                end_date=end_date.strftime('%Y-%m-%d')
            )
            
            if recent_data and len(recent_data) > 0:
                self.logger.debug(f"股票 {symbol} 有最近数据，认为有效")
                return True
            
            # 方法2: 尝试从数据源获取实时数据
            try:
                import akshare as ak
                # 尝试获取实时行情
                df = ak.stock_zh_a_spot_em()
                if df is not None and not df.empty:
                    # 检查股票是否在实时行情中
                    stock_exists = symbol in df['代码'].values
                    if stock_exists:
                        self.logger.debug(f"股票 {symbol} 在实时行情中找到，认为有效")
                        return True
                
                # 尝试获取个股信息
                stock_info = ak.stock_individual_info_em(symbol=symbol)
                if stock_info is not None and not stock_info.empty:
                    self.logger.debug(f"股票 {symbol} 可以获取个股信息，认为有效")
                    return True
                    
            except Exception as e:
                self.logger.warning(f"从数据源验证股票 {symbol} 时出错: {e}")
            
            # 方法3: 检查是否有历史数据
            historical_data = self.stock_repo.get_stock_data(
                symbol=symbol,
                market='cn',
                start_date='2020-01-01',
                end_date=end_date.strftime('%Y-%m-%d')
            )
            
            if historical_data and len(historical_data) > 100:  # 至少有100条历史数据
                self.logger.debug(f"股票 {symbol} 有充足历史数据，认为有效")
                return True
            
            self.logger.info(f"股票 {symbol} 验证失败，认为无效")
            return False
            
        except Exception as e:
            self.logger.error(f"检查股票 {symbol} 有效性时出错: {e}")
            return False
    
    def scan_invalid_stocks(self, batch_size: int = 50) -> List[str]:
        """
        扫描无效股票
        
        Args:
            batch_size: 批处理大小
            
        Returns:
            List[str]: 无效股票代码列表
        """
        try:
            # 获取所有活跃股票
            all_stocks = self.a_stock_repo.get_all_stocks(is_active=True)
            total_count = len(all_stocks)
            
            self.logger.info(f"开始扫描 {total_count} 只股票的有效性...")
            
            invalid_stocks = []
            processed_count = 0
            
            for i in range(0, total_count, batch_size):
                batch_stocks = all_stocks[i:i + batch_size]
                
                for stock in batch_stocks:
                    processed_count += 1
                    
                    self.logger.info(f"检查股票 {stock.symbol} ({stock.name}) [{processed_count}/{total_count}]")
                    
                    if not self.check_stock_validity(stock.symbol):
                        invalid_stocks.append(stock.symbol)
                        self.logger.warning(f"发现无效股票: {stock.symbol} ({stock.name})")
                    
                    # 避免请求过于频繁
                    time.sleep(0.1)
                
                # 批次间休息
                if i + batch_size < total_count:
                    self.logger.info(f"已处理 {min(i + batch_size, total_count)}/{total_count}，休息2秒...")
                    time.sleep(2)
            
            self.logger.info(f"扫描完成，发现 {len(invalid_stocks)} 只无效股票")
            return invalid_stocks
            
        except Exception as e:
            self.logger.error(f"扫描无效股票时出错: {e}")
            raise
    
    def deactivate_invalid_stocks(self, invalid_stocks: List[str]) -> int:
        """
        停用无效股票
        
        Args:
            invalid_stocks: 无效股票代码列表
            
        Returns:
            int: 成功停用的股票数量
        """
        success_count = 0
        
        for symbol in invalid_stocks:
            try:
                if self.a_stock_repo.deactivate_stock(symbol):
                    success_count += 1
                    self.logger.info(f"成功停用股票: {symbol}")
                else:
                    self.logger.warning(f"停用股票失败: {symbol}")
            except Exception as e:
                self.logger.error(f"停用股票 {symbol} 时出错: {e}")
        
        self.logger.info(f"成功停用 {success_count}/{len(invalid_stocks)} 只股票")
        return success_count
    
    def clean_invalid_stocks(self, batch_size: int = 50, dry_run: bool = False) -> Dict[str, Any]:
        """
        清理无效股票
        
        Args:
            batch_size: 批处理大小
            dry_run: 是否为试运行（不实际修改数据）
            
        Returns:
            Dict[str, Any]: 清理结果
        """
        start_time = datetime.now()
        
        try:
            # 扫描无效股票
            invalid_stocks = self.scan_invalid_stocks(batch_size)
            
            result = {
                'start_time': start_time.isoformat(),
                'end_time': None,
                'total_scanned': len(self.a_stock_repo.get_all_stocks(is_active=True)),
                'invalid_count': len(invalid_stocks),
                'invalid_stocks': invalid_stocks,
                'deactivated_count': 0,
                'dry_run': dry_run
            }
            
            if invalid_stocks:
                self.logger.info(f"发现 {len(invalid_stocks)} 只无效股票:")
                for symbol in invalid_stocks:
                    stock_info = self.a_stock_repo.get_stock_by_symbol(symbol)
                    if stock_info:
                        self.logger.info(f"  - {symbol}: {stock_info.name}")
                
                if not dry_run:
                    # 实际停用股票
                    deactivated_count = self.deactivate_invalid_stocks(invalid_stocks)
                    result['deactivated_count'] = deactivated_count
                else:
                    self.logger.info("试运行模式，不会实际修改数据")
            else:
                self.logger.info("未发现无效股票")
            
            end_time = datetime.now()
            result['end_time'] = end_time.isoformat()
            result['duration_seconds'] = (end_time - start_time).total_seconds()
            
            return result
            
        except Exception as e:
            self.logger.error(f"清理无效股票时出错: {e}")
            raise


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='清理无效股票')
    parser.add_argument('--batch-size', type=int, default=50, help='批处理大小')
    parser.add_argument('--dry-run', action='store_true', help='试运行模式（不实际修改数据）')
    parser.add_argument('--log-level', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'], 
                       default='INFO', help='日志级别')
    
    args = parser.parse_args()
    
    # 配置日志
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(f'clean_invalid_stocks_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
        ]
    )
    
    cleaner = InvalidStockCleaner()
    
    try:
        result = cleaner.clean_invalid_stocks(
            batch_size=args.batch_size,
            dry_run=args.dry_run
        )
        
        print("\n=== 清理结果 ===")
        print(f"扫描股票数量: {result['total_scanned']}")
        print(f"发现无效股票: {result['invalid_count']}")
        print(f"停用股票数量: {result['deactivated_count']}")
        print(f"处理时间: {result['duration_seconds']:.2f} 秒")
        print(f"试运行模式: {result['dry_run']}")
        
        if result['invalid_stocks']:
            print("\n无效股票列表:")
            for symbol in result['invalid_stocks']:
                print(f"  - {symbol}")
        
    except Exception as e:
        print(f"清理过程出错: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()