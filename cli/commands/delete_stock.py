#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
删除股票命令

提供删除指定股票代码的功能，支持从A股市场表中删除股票记录。
"""

import os
import sys
import logging
from typing import Optional, List, Dict

# 添加项目根目录到路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, project_root)

try:
    from config.database import DatabaseManager
    from repositories.a_stock_market_repository import AStockMarketRepository
    from repositories.stock_repository import DailyStockRepository
except ImportError as e:
    print(f"导入错误: {e}")
    print("请确保项目依赖已正确安装")
    raise


class DeleteStockCommand:
    """删除股票命令类
    
    提供删除指定股票代码的功能。
    """
    
    def __init__(self):
        """初始化删除股票命令"""
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self.db_manager = DatabaseManager()
        self.a_stock_repo = AStockMarketRepository(self.db_manager)
        self.stock_repo = DailyStockRepository(self.db_manager)
    
    def delete_stock(self, symbol: str, delete_history: bool = False, confirm: bool = False) -> bool:
        """
        删除指定股票代码的股票
        
        Args:
            symbol: 股票代码
            delete_history: 是否同时删除历史数据
            confirm: 是否已确认删除操作
            
        Returns:
            bool: 是否成功删除
        """
        try:
            # 检查股票是否存在
            stock_info = self.a_stock_repo.get_stock_by_symbol(symbol)
            if not stock_info:
                print(f"错误: 股票代码 {symbol} 不存在")
                return False
            
            print(f"找到股票: {stock_info.symbol} - {stock_info.name}")
            
            # 如果未确认，要求用户确认
            if not confirm:
                response = input(f"确定要删除股票 {symbol} ({stock_info.name}) 吗？(y/N): ")
                if response.lower() not in ['y', 'yes']:
                    print("取消删除操作")
                    return False
            
            # 删除历史数据（如果指定）
            if delete_history:
                print(f"正在删除股票 {symbol} 的历史数据...")
                try:
                    # 这里需要根据实际的历史数据删除方法来实现
                    # 假设stock_repo有删除历史数据的方法
                    if hasattr(self.stock_repo, 'delete_stock_history'):
                        self.stock_repo.delete_stock_history(symbol)
                        print(f"已删除股票 {symbol} 的历史数据")
                    else:
                        print(f"警告: 无法删除股票 {symbol} 的历史数据，请手动清理")
                except Exception as e:
                    print(f"删除历史数据时出错: {e}")
                    print("继续删除股票基本信息...")
            
            # 删除股票基本信息
            print(f"正在删除股票 {symbol} 的基本信息...")
            success = self.a_stock_repo.delete_stock(symbol)
            
            if success:
                print(f"成功删除股票 {symbol} ({stock_info.name})")
                return True
            else:
                print(f"删除股票 {symbol} 失败")
                return False
                
        except Exception as e:
            self.logger.error(f"删除股票 {symbol} 时发生错误: {e}")
            print(f"删除股票时发生错误: {e}")
            return False
    
    def delete_multiple_stocks(self, symbols: List[str], delete_history: bool = False, confirm: bool = False) -> Dict[str, bool]:
        """
        批量删除多个股票
        
        Args:
            symbols: 股票代码列表
            delete_history: 是否同时删除历史数据
            confirm: 是否已确认删除操作
            
        Returns:
            Dict[str, bool]: 每个股票的删除结果
        """
        results = {}
        
        print(f"准备删除 {len(symbols)} 只股票")
        
        # 如果未确认，要求用户确认
        if not confirm:
            print("将要删除的股票:")
            for symbol in symbols:
                stock_info = self.a_stock_repo.get_stock_by_symbol(symbol)
                if stock_info:
                    print(f"  - {symbol} ({stock_info.name})")
                else:
                    print(f"  - {symbol} (未找到)")
            
            response = input(f"确定要删除这 {len(symbols)} 只股票吗？(y/N): ")
            if response.lower() not in ['y', 'yes']:
                print("取消批量删除操作")
                return {symbol: False for symbol in symbols}
        
        # 逐个删除
        for symbol in symbols:
            print(f"\n正在删除股票 {symbol}...")
            results[symbol] = self.delete_stock(symbol, delete_history=delete_history, confirm=True)
        
        # 统计结果
        success_count = sum(1 for success in results.values() if success)
        print(f"\n批量删除完成: 成功 {success_count}/{len(symbols)}")
        
        return results
    
    def execute(self, symbol: Optional[str] = None, symbols: Optional[List[str]] = None,
                delete_history: bool = False, confirm: bool = False) -> bool:
        """
        执行删除命令
        
        Args:
            symbol: 单个股票代码
            symbols: 多个股票代码列表
            delete_history: 是否同时删除历史数据
            confirm: 是否已确认删除操作
            
        Returns:
            bool: 是否成功
        """
        if symbol:
            return self.delete_stock(symbol, delete_history=delete_history, confirm=confirm)
        elif symbols:
            results = self.delete_multiple_stocks(symbols, delete_history=delete_history, confirm=confirm)
            return all(results.values())
        else:
            print("错误: 请指定要删除的股票代码")
            return False


def main():
    """
    命令行入口函数
    """
    import argparse
    
    parser = argparse.ArgumentParser(description='删除股票命令')
    parser.add_argument('--symbol', '-s', type=str, help='要删除的股票代码')
    parser.add_argument('--symbols', '-S', type=str, nargs='+', help='要删除的多个股票代码')
    parser.add_argument('--delete-history', '-d', action='store_true', help='同时删除历史数据')
    parser.add_argument('--confirm', '-y', action='store_true', help='跳过确认提示')
    parser.add_argument('--verbose', '-v', action='store_true', help='显示详细日志')
    
    args = parser.parse_args()
    
    # 设置日志级别
    if args.verbose:
        logging.basicConfig(level=logging.DEBUG)
    else:
        logging.basicConfig(level=logging.INFO)
    
    # 创建删除命令实例
    delete_cmd = DeleteStockCommand()
    
    try:
        # 执行删除操作
        success = delete_cmd.execute(
            symbol=args.symbol,
            symbols=args.symbols,
            delete_history=args.delete_history,
            confirm=args.confirm
        )
        
        if success:
            print("\n删除操作完成")
            sys.exit(0)
        else:
            print("\n删除操作失败")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n操作被用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n执行删除操作时发生错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()