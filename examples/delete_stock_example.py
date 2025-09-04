#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
删除股票命令使用示例

演示如何使用删除股票命令来删除指定的股票记录。
"""

import os
import sys

# 添加项目根目录到路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from cli.commands.delete_stock import DeleteStockCommand


def example_delete_single_stock():
    """
    示例：删除单个股票
    """
    print("=== 删除单个股票示例 ===")
    
    # 创建删除命令实例
    delete_cmd = DeleteStockCommand()
    
    # 删除指定股票（这里使用一个测试股票代码）
    # 注意：这只是示例，请确保股票代码存在
    test_symbol = "000001"  # 平安银行
    
    print(f"准备删除股票: {test_symbol}")
    
    # 执行删除（不删除历史数据，需要确认）
    success = delete_cmd.delete_stock(
        symbol=test_symbol,
        delete_history=False,
        confirm=False  # 需要用户确认
    )
    
    if success:
        print(f"成功删除股票 {test_symbol}")
    else:
        print(f"删除股票 {test_symbol} 失败")


def example_delete_multiple_stocks():
    """
    示例：批量删除多个股票
    """
    print("\n=== 批量删除股票示例 ===")
    
    # 创建删除命令实例
    delete_cmd = DeleteStockCommand()
    
    # 要删除的股票列表（这里使用测试股票代码）
    test_symbols = ["000002", "000003", "000004"]
    
    print(f"准备批量删除股票: {', '.join(test_symbols)}")
    
    # 执行批量删除
    results = delete_cmd.delete_multiple_stocks(
        symbols=test_symbols,
        delete_history=False,
        confirm=False  # 需要用户确认
    )
    
    # 显示结果
    print("\n删除结果:")
    for symbol, success in results.items():
        status = "成功" if success else "失败"
        print(f"  {symbol}: {status}")


def example_delete_with_history():
    """
    示例：删除股票并同时删除历史数据
    """
    print("\n=== 删除股票及历史数据示例 ===")
    
    # 创建删除命令实例
    delete_cmd = DeleteStockCommand()
    
    test_symbol = "000005"
    
    print(f"准备删除股票及其历史数据: {test_symbol}")
    
    # 执行删除（包括历史数据）
    success = delete_cmd.delete_stock(
        symbol=test_symbol,
        delete_history=True,  # 同时删除历史数据
        confirm=False  # 需要用户确认
    )
    
    if success:
        print(f"成功删除股票 {test_symbol} 及其历史数据")
    else:
        print(f"删除股票 {test_symbol} 失败")


def example_auto_confirm_delete():
    """
    示例：自动确认删除（跳过用户确认）
    """
    print("\n=== 自动确认删除示例 ===")
    
    # 创建删除命令实例
    delete_cmd = DeleteStockCommand()
    
    test_symbol = "000006"
    
    print(f"自动删除股票: {test_symbol}")
    
    # 执行删除（自动确认，跳过用户输入）
    success = delete_cmd.delete_stock(
        symbol=test_symbol,
        delete_history=False,
        confirm=True  # 自动确认，不需要用户输入
    )
    
    if success:
        print(f"成功删除股票 {test_symbol}")
    else:
        print(f"删除股票 {test_symbol} 失败")


def main():
    """
    主函数：运行所有示例
    """
    print("删除股票命令使用示例")
    print("注意：这些示例使用测试股票代码，请确保这些股票存在于数据库中")
    print("建议在测试环境中运行这些示例")
    
    try:
        # 运行各种示例
        example_delete_single_stock()
        example_delete_multiple_stocks()
        example_delete_with_history()
        example_auto_confirm_delete()
        
        print("\n所有示例执行完成")
        
    except Exception as e:
        print(f"运行示例时发生错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()