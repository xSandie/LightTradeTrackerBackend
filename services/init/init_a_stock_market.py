#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A股市场初始化服务

提供A股市场所有股票信息的初始化功能，包括：
1. 获取A股所有股票列表
2. 初始化股票基本信息到数据库
3. 批量下载10年日线数据
"""

import sys
import os
import time
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import pandas as pd
import akshare as ak

# 添加项目根目录到路径
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, project_root)

from config.database import db_manager
from core.models import AStockMarket, AStockMarketDTO, DailyStockData
from repositories.stock_repository import DailyStockRepository
from utils.data_fetcher import fetch_stock_data_with_date_range
from utils.stock_info import get_stock_info


class AStockMarketInitializer:
    """A股市场初始化器"""
    
    def __init__(self):
        self.logger = logging.getLogger(self.__class__.__name__)
        self.stock_repo = DailyStockRepository(db_manager)
        
    def get_all_a_stock_list(self) -> List[Dict[str, str]]:
        """
        获取A股所有股票列表
        
        Returns:
            List[Dict]: 包含股票代码和名称的列表
        """
        try:
            self.logger.info("正在获取A股所有股票列表...")
            
            # 使用akshare获取A股股票列表
            # 获取沪深A股实时行情数据，包含所有股票
            df = ak.stock_zh_a_spot_em()
            
            if df.empty:
                raise Exception("获取A股股票列表失败：返回数据为空")
            
            # 提取股票代码和名称
            stocks = []
            for _, row in df.iterrows():
                symbol = row['代码']
                name = row['名称']
                
                # 过滤掉ST、*ST等特殊股票（可选）
                if not name.startswith(('ST', '*ST', 'N')):
                    stocks.append({
                        'symbol': symbol,
                        'name': name,
                        'exchange': '上交所' if symbol.startswith('6') else '深交所'
                    })
            
            self.logger.info(f"成功获取A股股票列表，共 {len(stocks)} 只股票")
            return stocks
            
        except Exception as e:
            self.logger.error(f"获取A股股票列表失败: {str(e)}")
            raise
    
    def get_stock_detail_info(self, symbol: str) -> Dict[str, any]:
        """
        获取股票详细信息
        
        Args:
            symbol: 股票代码
            
        Returns:
            Dict: 股票详细信息
        """
        try:
            # 获取股票基本信息
            stock_info = ak.stock_individual_info_em(symbol=symbol)
            
            if stock_info.empty:
                return {}
            
            # 转换为字典格式
            info_dict = dict(zip(stock_info['item'], stock_info['value']))
            
            # 提取需要的字段
            detail_info = {
                'industry': info_dict.get('所处行业', ''),
                'listing_date': info_dict.get('上市时间', ''),
                'total_share': self._parse_number(info_dict.get('总股本', '')),
                'market_cap': self._parse_number(info_dict.get('总市值', ''))
            }
            
            return detail_info
            
        except Exception as e:
            self.logger.warning(f"获取股票 {symbol} 详细信息失败: {str(e)}")
            return {}
    
    def _parse_number(self, value) -> Optional[float]:
        """
        解析数字字符串或数字（处理万、亿等单位）
        
        Args:
            value: 数字字符串或数字
            
        Returns:
            float: 解析后的数字
        """
        if value is None or value == '' or value == '-':
            return None
            
        try:
            # 如果已经是数字类型，直接返回
            if isinstance(value, (int, float)):
                return float(value)
            
            # 如果是字符串，进行处理
            if isinstance(value, str):
                # 移除空格和特殊字符
                value_str = value.replace(' ', '').replace(',', '')
                
                # 处理单位
                if '万' in value_str:
                    number = float(value_str.replace('万', ''))
                    return number * 10000
                elif '亿' in value_str:
                    number = float(value_str.replace('亿', ''))
                    return number * 100000000
                else:
                    return float(value_str)
            
            # 其他类型尝试转换为float
            return float(value)
                
        except (ValueError, TypeError):
            return None
    
    def init_a_stock_market_table(self, batch_size: int = 100, force: bool = False) -> bool:
        """
        初始化A股市场表
        
        Args:
            batch_size: 批处理大小
            force: 是否强制刷新，如果为False且最近一周内已刷新过则跳过
            
        Returns:
            bool: 是否成功
        """
        try:
            self.logger.info("开始初始化A股市场表...")
            
            # 检查是否需要刷新
            if not force:
                with db_manager.get_session() as session:
                    # 检查是否有股票记录且最近一周内已刷新
                    recent_refresh = session.query(AStockMarket).filter(
                        AStockMarket.last_refreshed_at >= datetime.now() - timedelta(days=7)
                    ).first()
                    
                    if recent_refresh:
                        self.logger.info("最近一周内已刷新过股票列表，跳过刷新")
                        return True
            
            # 获取所有A股列表
            stocks = self.get_all_a_stock_list()
            
            if not stocks:
                raise Exception("未获取到A股股票列表")
            
            # 批量插入数据库
            success_count = 0
            total_count = len(stocks)
            
            with db_manager.get_session() as session:
                for i, stock in enumerate(stocks):
                    try:
                        # 检查是否已存在
                        existing = session.query(AStockMarket).filter_by(symbol=stock['symbol']).first()
                        if existing:
                            # 更新最后刷新时间
                            existing.last_refreshed_at = datetime.now()
                            self.logger.debug(f"股票 {stock['symbol']} 已存在，更新刷新时间")
                            continue
                        
                        # 获取详细信息
                        detail_info = self.get_stock_detail_info(stock['symbol'])
                        
                        # 创建股票记录
                        a_stock = AStockMarket(
                            symbol=stock['symbol'],
                            name=stock['name'],
                            industry=detail_info.get('industry'),
                            listing_date=self._parse_date(detail_info.get('listing_date')),
                            total_share=detail_info.get('total_share'),
                            market_cap=detail_info.get('market_cap'),
                            exchange=stock['exchange'],
                            is_active=True,
                            last_refreshed_at=datetime.now()
                        )
                        
                        session.add(a_stock)
                        success_count += 1
                        
                        # 批量提交
                        if (i + 1) % batch_size == 0:
                            session.commit()
                            self.logger.info(f"已处理 {i + 1}/{total_count} 只股票")
                            
                        # 避免请求过于频繁
                        time.sleep(0.1)
                        
                    except Exception as e:
                        self.logger.error(f"处理股票 {stock['symbol']} 失败: {str(e)}")
                        session.rollback()
                        continue
                
                # 提交剩余的记录
                session.commit()
            
            self.logger.info(f"A股市场表初始化完成，成功添加 {success_count}/{total_count} 只股票")
            return True
            
        except Exception as e:
            self.logger.error(f"初始化A股市场表失败: {str(e)}")
            return False
    
    def _parse_date(self, date_str: str) -> Optional[datetime.date]:
        """
        解析日期字符串
        
        Args:
            date_str: 日期字符串
            
        Returns:
            datetime.date: 解析后的日期
        """
        if not date_str or date_str == '-':
            return None
            
        try:
            # 尝试不同的日期格式
            for fmt in ['%Y-%m-%d', '%Y/%m/%d', '%Y年%m月%d日']:
                try:
                    return datetime.strptime(date_str, fmt).date()
                except ValueError:
                    continue
            return None
        except Exception:
            return None
    
    def download_historical_data(self, years: int = 10, batch_size: int = 10) -> bool:
        """
        批量下载A股历史数据
        
        Args:
            years: 下载年数
            batch_size: 批处理大小
            
        Returns:
            bool: 是否成功
        """
        try:
            self.logger.info(f"开始下载A股最近{years}年历史数据...")
            
            # 计算日期范围
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=years * 365)
            
            start_date_str = start_date.strftime('%Y-%m-%d')
            end_date_str = end_date.strftime('%Y-%m-%d')
            
            # 获取所有A股列表
            with db_manager.get_session() as session:
                stocks = session.query(AStockMarket).filter_by(is_active=True).all()
            
            if not stocks:
                raise Exception("未找到A股股票列表，请先初始化A股市场表")
            
            total_count = len(stocks)
            success_count = 0
            
            for i, stock in enumerate(stocks):
                try:
                    self.logger.info(f"正在下载 {stock.symbol} ({stock.name}) 的历史数据 [{i+1}/{total_count}]")
                    
                    # 检查是否已有数据
                    existing_count = self.stock_repo.count_records(
                        symbol=stock.symbol,
                        market='cn',
                        start_date=start_date_str,
                        end_date=end_date_str
                    )
                    
                    if existing_count > 0:
                        self.logger.debug(f"股票 {stock.symbol} 已有 {existing_count} 条历史数据，跳过")
                        continue
                    
                    # 下载历史数据
                    df = fetch_stock_data_with_date_range(
                        symbol=stock.symbol,
                        market='cn',
                        start_date=start_date_str,
                        end_date=end_date_str
                    )
                    
                    if not df.empty:
                        # 保存到数据库
                        self._save_stock_data_to_db(stock.symbol, 'cn', df)
                        success_count += 1
                        self.logger.info(f"成功下载 {stock.symbol} 的 {len(df)} 条历史数据")
                    else:
                        self.logger.warning(f"股票 {stock.symbol} 未获取到历史数据")
                    
                    # 避免请求过于频繁
                    time.sleep(1)
                    
                    # 每处理一定数量后暂停
                    if (i + 1) % batch_size == 0:
                        self.logger.info(f"已处理 {i + 1}/{total_count} 只股票，暂停5秒...")
                        time.sleep(5)
                        
                except Exception as e:
                    self.logger.error(f"下载股票 {stock.symbol} 历史数据失败: {str(e)}")
                    continue
            
            self.logger.info(f"历史数据下载完成，成功下载 {success_count}/{total_count} 只股票的数据")
            return True
            
        except Exception as e:
            self.logger.error(f"批量下载历史数据失败: {str(e)}")
            return False
    
    def _save_stock_data_to_db(self, symbol: str, market: str, df: pd.DataFrame):
        """
        保存股票数据到数据库
        
        Args:
            symbol: 股票代码
            market: 市场类型
            df: 股票数据DataFrame
        """
        try:
            with db_manager.get_session() as session:
                for _, row in df.iterrows():
                    # 检查是否已存在
                    existing = session.query(DailyStockData).filter_by(
                        symbol=symbol,
                        market=market,
                        date=row['date'].date()
                    ).first()
                    
                    if existing:
                        continue
                    
                    # 创建新记录
                    stock_data = DailyStockData(
                        symbol=symbol,
                        market=market,
                        date=row['date'].date(),
                        open=row.get('open'),
                        high=row.get('high'),
                        low=row.get('low'),
                        close=row['close'],
                        volume=row.get('volume'),
                        adj_close=row.get('adj_close'),
                        turnover=row.get('turnover')
                    )
                    
                    session.add(stock_data)
                
                session.commit()
                
        except Exception as e:
            self.logger.error(f"保存股票数据到数据库失败: {str(e)}")
            raise
    
    def run_full_initialization(self, years: int = 10) -> bool:
        """
        运行完整的初始化流程
        
        Args:
            years: 下载历史数据的年数
            
        Returns:
            bool: 是否成功
        """
        try:
            self.logger.info("开始A股市场完整初始化流程...")
            
            # 1. 创建表
            self.logger.info("1. 创建数据库表...")
            db_manager.create_tables()
            
            # 2. 初始化A股市场表
            self.logger.info("2. 初始化A股市场表...")
            if not self.init_a_stock_market_table():
                raise Exception("初始化A股市场表失败")
            
            # 3. 下载历史数据
            self.logger.info(f"3. 下载最近{years}年历史数据...")
            if not self.download_historical_data(years=years):
                raise Exception("下载历史数据失败")
            
            self.logger.info("A股市场完整初始化流程完成！")
            return True
            
        except Exception as e:
            self.logger.error(f"A股市场初始化流程失败: {str(e)}")
            return False


def main():
    """主函数"""
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # 创建初始化器
    initializer = AStockMarketInitializer()
    
    # 运行完整初始化
    success = initializer.run_full_initialization(years=10)
    
    if success:
        print("\n✅ A股市场初始化完成！")
        print("\n📊 统计信息:")
        try:
            with db_manager.get_session() as session:
                stock_count = session.query(AStockMarket).count()
                data_count = session.query(DailyStockData).filter_by(market='cn').count()
                print(f"- A股股票数量: {stock_count}")
                print(f"- 历史数据条数: {data_count}")
        except Exception as e:
            print(f"获取统计信息失败: {e}")
    else:
        print("\n❌ A股市场初始化失败！")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())