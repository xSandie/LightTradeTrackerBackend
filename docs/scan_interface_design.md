# 股票扫描类抽象接口设计文档

## 概述

本文档基于对现有扫描类的分析，提出了一个统一的抽象接口设计，用于规范化股票扫描功能的实现。通过抽象化共同模式，提高代码的可维护性、可扩展性和一致性。

## 现有扫描类分析

### 已分析的扫描类

1. **LiftingScanCommand** - 抬升序列扫描
2. **MACDDivergenceScanCommand** - MACD背离扫描
3. **PriceBelowMAScanCommand** - 价格低于均线扫描
4. **TD9ScanCommand** - TD9信号扫描
5. **VegasChannelScanCommand** - Vegas通道扫描

### 共同模式识别

#### 1. 核心依赖组件
所有扫描类都依赖以下核心组件：
- `DatabaseManager` - 数据库管理
- `WatchlistRepository` - 自选股仓储
- `AStockMarketRepository` - A股市场仓储
- `StockRefreshService` - 股票数据刷新服务
- 特定的技术指标类（如 `LiftingSequenceIndicator`、`MACDDivergenceIndicator` 等）

#### 2. 执行流程模式
所有扫描类都遵循相似的执行流程：
1. **参数验证和初始化**
2. **获取股票列表**（自选股或全市场）
3. **数据刷新**（可选，支持强制刷新）
4. **执行扫描逻辑**
5. **结果处理和输出**
6. **结果保存**

#### 3. 通用参数
大多数扫描类支持以下通用参数：
- `source` - 自选股来源过滤
- `market` - 市场过滤
- `refresh_data` - 是否刷新数据
- `force_refresh` - 是否强制刷新
- `output_file` - 输出文件路径
- `scan_scope` - 扫描范围（'watchlist' 或 'all'）

#### 4. 结果结构
所有扫描类都使用 `ScanResult` 统一结果结构，通过 `ScanResultFactory` 创建。

## 抽象接口设计

### 1. 基础抽象类

```python
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime
from models.scan_interface import ScanResult

class BaseScanCommand(ABC):
    """股票扫描命令基础抽象类"""
    
    def __init__(self):
        """初始化基础组件"""
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self.db_manager = DatabaseManager()
        self.watchlist_repo = WatchlistRepository(self.db_manager)
        self.a_stock_repo = AStockMarketRepository(self.db_manager)
        self.refresh_service = StockRefreshService(self.db_manager)
        self._setup_indicators()
    
    @abstractmethod
    def _setup_indicators(self) -> None:
        """设置特定的技术指标实例"""
        pass
    
    @abstractmethod
    def _get_scan_parameters(self, **kwargs) -> Dict[str, Any]:
        """获取扫描参数"""
        pass
    
    @abstractmethod
    def _scan_stocks(self, stocks: List[Dict[str, Any]], **kwargs) -> List[Any]:
        """执行具体的股票扫描逻辑"""
        pass
    
    @abstractmethod
    def _create_scan_result(self, scan_items: List[Any], 
                           total_scanned: int, 
                           scan_parameters: Dict[str, Any]) -> ScanResult:
        """创建扫描结果对象"""
        pass
    
    def execute(self, 
                source: Optional[str] = None,
                market: Optional[str] = None,
                refresh_data: bool = True,
                force_refresh: bool = False,
                output_file: Optional[str] = None,
                scan_scope: str = 'watchlist',
                **kwargs) -> ScanResult:
        """执行扫描命令的模板方法"""
        
        # 1. 获取扫描参数
        scan_parameters = self._get_scan_parameters(
            source=source, market=market, refresh_data=refresh_data,
            force_refresh=force_refresh, scan_scope=scan_scope, **kwargs
        )
        
        # 2. 获取股票列表
        stocks = self._get_stock_list(scan_scope, source, market)
        if not stocks:
            return self._create_empty_result(scan_parameters)
        
        # 3. 刷新数据
        if refresh_data:
            self._refresh_stock_data(stocks, force_refresh)
        
        # 4. 执行扫描
        scan_items = self._scan_stocks(stocks, **kwargs)
        
        # 5. 创建结果
        scan_result = self._create_scan_result(
            scan_items, len(stocks), scan_parameters
        )
        
        # 6. 输出和保存结果
        self._output_results(scan_result, output_file)
        
        return scan_result
    
    def _get_stock_list(self, scan_scope: str, 
                       source: Optional[str] = None, 
                       market: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取股票列表"""
        if scan_scope == 'all':
            return self._get_all_stocks(market)
        else:
            return self._get_watchlist(source, market)
    
    def _get_watchlist(self, source: Optional[str] = None, 
                      market: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取自选股票列表"""
        try:
            watchlist_items = self.watchlist_repo.get_watchlist(
                source=source, market=market, is_active=True
            )
            return [{
                'symbol': item.symbol,
                'market': item.market,
                'name': item.name or '',
                'source': item.source
            } for item in watchlist_items]
        except Exception as e:
            self.logger.error(f"获取自选股票列表失败: {str(e)}")
            return []
    
    def _get_all_stocks(self, market: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取全市场股票列表"""
        try:
            a_stocks = self.a_stock_repo.get_all_stocks(is_active=True)
            stocks = []
            for stock in a_stocks:
                if market and market != 'cn':
                    continue
                stocks.append({
                    'symbol': stock.symbol,
                    'market': 'cn',
                    'name': stock.name or '',
                    'source': 'a_stock_market'
                })
            return stocks
        except Exception as e:
            self.logger.error(f"获取全市场股票列表失败: {str(e)}")
            return []
    
    def _refresh_stock_data(self, stocks: List[Dict[str, Any]], 
                           force_refresh: bool = False) -> None:
        """刷新股票数据"""
        print(f"\n刷新 {len(stocks)} 只股票的数据...")
        
        # 批量刷新
        stock_tuples = [(stock['symbol'], stock['market']) for stock in stocks]
        try:
            self.refresh_service.batch_refresh_stocks(stock_tuples)
            print("数据刷新完成")
        except Exception as e:
            self.logger.error(f"批量刷新失败: {str(e)}")
    
    def _create_empty_result(self, scan_parameters: Dict[str, Any]) -> ScanResult:
        """创建空的扫描结果"""
        return self._create_scan_result([], 0, scan_parameters)
    
    def _output_results(self, scan_result: ScanResult, 
                       output_file: Optional[str] = None) -> None:
        """输出和保存结果"""
        # 打印结果
        self._print_results(scan_result)
        
        # 保存结果
        if output_file:
            self._save_results(scan_result, output_file)
        else:
            auto_output_path = self._generate_auto_output_path()
            self._save_results(scan_result, auto_output_path)
    
    @abstractmethod
    def _print_results(self, scan_result: ScanResult) -> None:
        """打印扫描结果"""
        pass
    
    @abstractmethod
    def _save_results(self, scan_result: ScanResult, output_file: str) -> None:
        """保存扫描结果"""
        pass
    
    @abstractmethod
    def _generate_auto_output_path(self) -> str:
        """生成自动输出文件路径"""
        pass
```

### 2. 扫描参数接口

```python
from abc import ABC, abstractmethod
from typing import Dict, Any

class ScanParameters(ABC):
    """扫描参数基础接口"""
    
    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        pass
    
    @abstractmethod
    def validate(self) -> bool:
        """验证参数有效性"""
        pass
```

### 3. 技术指标接口

```python
from abc import ABC, abstractmethod
from typing import Dict, Any

class TechnicalIndicator(ABC):
    """技术指标基础接口"""
    
    @abstractmethod
    def analyze_stock(self, symbol: str, market: str = 'cn', **kwargs) -> Dict[str, Any]:
        """分析单只股票"""
        pass
    
    @abstractmethod
    def get_recommendation(self, analysis_result: Dict[str, Any]) -> str:
        """获取投资建议"""
        pass
```

### 4. 扫描结果项接口

```python
from abc import ABC, abstractmethod
from typing import Dict, Any

class ScanResultItem(ABC):
    """扫描结果项基础接口"""
    
    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        pass
    
    @abstractmethod
    def get_display_summary(self) -> str:
        """获取显示摘要"""
        pass
```

## 具体实现示例

### 价格低于均线扫描实现

```python
class PriceBelowMAScanCommand(BaseScanCommand):
    """价格低于均线扫描命令"""
    
    def _setup_indicators(self) -> None:
        """设置技术指标"""
        self.indicator = PriceBelowMAIndicator()
    
    def _get_scan_parameters(self, **kwargs) -> Dict[str, Any]:
        """获取扫描参数"""
        return {
            'ma_period': kwargs.get('ma_period', 150),
            'price_type': kwargs.get('price_type', 'close'),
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
        deviation_threshold = kwargs.get('deviation_threshold')
        
        qualified_stocks = []
        
        for stock in stocks:
            try:
                result = self.indicator.analyze_stock(
                    stock['symbol'], stock['market'],
                    ma_period=ma_period, price_type=price_type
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
                        'deviation_pct': result['deviation_pct']
                    })
            except Exception as e:
                self.logger.error(f"分析股票 {stock['symbol']} 失败: {str(e)}")
        
        # 按偏离程度排序
        qualified_stocks.sort(key=lambda x: x['deviation_pct'])
        return qualified_stocks
    
    def _create_scan_result(self, scan_items: List[Any], 
                           total_scanned: int, 
                           scan_parameters: Dict[str, Any]) -> ScanResult:
        """创建扫描结果"""
        return ScanResultFactory.create_price_below_ma_result(
            result_items=scan_items,
            total_scanned=total_scanned,
            scan_time=datetime.now(),
            scan_parameters=scan_parameters
        )
    
    # 实现其他抽象方法...
```

## 设计优势

### 1. 统一性
- 所有扫描类遵循相同的接口和执行流程
- 统一的参数命名和结果结构
- 一致的错误处理和日志记录

### 2. 可扩展性
- 新的扫描类只需实现抽象方法
- 技术指标可独立开发和测试
- 支持插件化的扫描策略

### 3. 可维护性
- 公共逻辑集中在基类中
- 减少代码重复
- 便于统一修改和优化

### 4. 可测试性
- 每个组件职责单一
- 依赖注入便于单元测试
- 抽象接口便于模拟测试

## 迁移建议

### 阶段1：创建抽象基类
1. 实现 `BaseScanCommand` 抽象类
2. 定义相关接口和抽象方法
3. 创建单元测试

### 阶段2：重构现有扫描类
1. 逐个重构现有扫描类继承抽象基类
2. 提取公共逻辑到基类
3. 保持向后兼容性

### 阶段3：优化和扩展
1. 优化性能和错误处理
2. 添加新的扫描策略
3. 完善文档和示例

## 总结

通过引入抽象接口设计，可以显著提高股票扫描系统的代码质量和可维护性。该设计保持了现有功能的完整性，同时为未来的扩展和优化奠定了坚实的基础。建议采用渐进式迁移策略，确保系统的稳定性和连续性。