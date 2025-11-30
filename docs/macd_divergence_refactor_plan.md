# MACD背离扫描重构思路文档

## 概述

本文档详细描述了将 `scan_macd_divergence.py` 和 `macd_divergence.py` 重构为基于 `BaseScanCommand` 和 `BaseIndicator` 架构的具体方案。重构将参考 `scan_near_ma.py` 的实现模式，实现职责分离、接口统一和架构优化。

## 当前架构分析

### 现有问题

1. **职责混乱**：
   - `MACDDivergenceScanCommand` 直接包含了数据获取、刷新、扫描逻辑
   - `MACDDivergenceIndicator` 缺少统一的 `analyze_stock` 接口
   - 数据管理逻辑分散在扫描命令中，未使用基类提供的统一数据管理

2. **接口不统一**：
   - `MACDDivergenceIndicator` 没有实现 `BaseIndicator` 的标准接口
   - 扫描命令没有继承 `BaseScanCommand`，缺少统一的扫描流程

3. **代码重复**：
   - 数据刷新逻辑与其他扫描命令重复
   - 股票列表获取逻辑重复实现
   - 结果处理和输出逻辑重复

## 重构目标

### 1. 职责分离
- **MACDDivergenceIndicator**：专注于MACD背离信号的计算和检测
- **MACDDivergenceScanCommand**：负责数据管理、扫描流程控制和结果处理

### 2. 接口统一
- 实现 `BaseIndicator` 的标准 `analyze_stock` 接口
- 继承 `BaseScanCommand` 的统一扫描流程

### 3. 架构优化
- 利用基类提供的数据管理功能
- 统一的参数处理和结果格式化
- 提高代码复用性和可维护性

## 详细重构方案

### 1. MACDDivergenceIndicator 重构

#### 1.1 接口标准化
```python
class MACDDivergenceIndicator(BaseIndicator):
    def __init__(self):
        super().__init__(
            name="MACD顶底背离",
            description="检测MACD快慢线与价格的顶底背离信号"
        )
    
    def analyze_stock(self, symbol: str, market: str, data: pd.DataFrame, **kwargs) -> Dict[str, Any]:
        """统一的股票分析接口"""
        # 处理数据格式
        processed_data = self.process_data(data)
        
        # 计算指标
        results = self.calculate(processed_data, **kwargs)
        
        # 返回标准化结果
        return self._format_results(symbol, market, results)
```

#### 1.2 职责重新定义
- **保留**：MACD计算、峰谷检测、背离信号检测逻辑
- **移除**：数据获取相关的所有逻辑
- **新增**：统一的 `calculate` 方法和结果格式化

#### 1.3 参数标准化
```python
def calculate(self, data: pd.DataFrame, **kwargs) -> Dict[str, Any]:
    """
    计算MACD背离信号
    
    Args:
        data: 股票数据DataFrame
        timeframes: 时间周期列表 ['daily', 'weekly', 'monthly']
        lookback_days: 背离检测回看天数
        divergence_type: 背离类型 ('bullish', 'bearish', 'both')
        recent_signals_only: 是否只返回最近1周的信号
        
    Returns:
        Dict[str, Any]: 包含背离信号的分析结果
    """
```

### 2. MACDDivergenceScanCommand 重构

#### 2.1 继承基类架构
```python
class MACDDivergenceScanCommand(BaseScanCommand):
    """MACD顶底背离信号扫描命令类"""
    
    def _setup_indicators(self) -> None:
        """设置MACD背离技术指标实例"""
        self.indicator = MACDDivergenceIndicator()
```

#### 2.2 参数管理标准化
```python
class MACDDivergenceScanParameters:
    """MACD背离扫描参数"""
    
    def __init__(self, timeframes: List[str] = ['daily', 'weekly', 'monthly'],
                 lookback_days: int = 60, divergence_type: str = 'both',
                 recent_signals_only: bool = False, **kwargs):
        self.timeframes = timeframes
        self.lookback_days = lookback_days
        self.divergence_type = divergence_type
        self.recent_signals_only = recent_signals_only
        # 继承基类通用参数
        self.source = kwargs.get('source')
        self.market = kwargs.get('market')
        self.refresh_data = kwargs.get('refresh_data', True)
        self.scan_scope = kwargs.get('scan_scope', 'watchlist')

def _get_scan_parameters(self, **kwargs) -> MACDDivergenceScanParameters:
    """获取扫描参数"""
    return MACDDivergenceScanParameters(**kwargs)
```

#### 2.3 扫描逻辑重构
```python
def _scan_single_stock(self, stock: Dict[str, Any], data: pd.DataFrame, **kwargs) -> Any:
    """扫描单只股票的逻辑"""
    scan_params = self._get_scan_parameters(**kwargs)
    
    try:
        # 调用指标分析，数据由基类提供
        result = self.indicator.analyze_stock(
            stock['symbol'], 
            stock['market'],
            data,  # 数据由scan命令管理
            timeframes=scan_params.timeframes,
            lookback_days=scan_params.lookback_days,
            divergence_type=scan_params.divergence_type,
            recent_signals_only=scan_params.recent_signals_only
        )
        
        # 检查是否有背离信号
        if not self._has_divergence_signals(result):
            return None
        
        # 创建结果项
        return MACDDivergenceScanResultItem(
            stock_info=StockInfo(
                symbol=stock['symbol'],
                market=stock['market'],
                name=stock.get('name', '')
            ),
            divergence_results=result['divergences'],
            scan_parameters=scan_params,
            analysis_time=result['analysis_time']
        )
        
    except Exception as e:
        self.logger.error(f"分析股票 {stock['symbol']} 失败: {str(e)}")
        return None
```

#### 2.4 结果处理标准化
```python
class MACDDivergenceScanResultItem:
    """MACD背离扫描结果项"""
    
    def __init__(self, stock_info: StockInfo, divergence_results: Dict[str, Any],
                 scan_parameters: MACDDivergenceScanParameters, analysis_time: str):
        self.stock_info = stock_info
        self.divergence_results = divergence_results
        self.scan_parameters = scan_parameters
        self.analysis_time = analysis_time
    
    def get_signal_count(self) -> int:
        """获取信号数量"""
        total_signals = 0
        for timeframe_data in self.divergence_results.values():
            if isinstance(timeframe_data, dict):
                total_signals += len(timeframe_data.get('bearish_divergences', []))
                total_signals += len(timeframe_data.get('bullish_divergences', []))
        return total_signals
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'symbol': self.stock_info.symbol,
            'market': self.stock_info.market,
            'name': self.stock_info.name,
            'display_name': self.stock_info.display_name,
            'divergence_results': self.divergence_results,
            'total_signals': self.get_signal_count(),
            'analysis_time': self.analysis_time,
            'scan_parameters': self.scan_parameters.to_dict()
        }
```

#### 2.5 CSV输出支持
```python
def _get_csv_headers(self) -> List[str]:
    """获取CSV文件的列标题"""
    return [
        '股票代码', '市场', '股票名称', '总信号数',
        '日线顶背离', '日线底背离', '周线顶背离', '周线底背离', 
        '月线顶背离', '月线底背离', '最新信号日期', '最新信号类型',
        '扫描参数', '分析时间'
    ]

def _format_csv_row(self, result_item: MACDDivergenceScanResultItem) -> List[Any]:
    """将结果项格式化为CSV行数据"""
    # 统计各时间周期的背离信号数量
    daily_bearish = len(result_item.divergence_results.get('daily', {}).get('bearish_divergences', []))
    daily_bullish = len(result_item.divergence_results.get('daily', {}).get('bullish_divergences', []))
    weekly_bearish = len(result_item.divergence_results.get('weekly', {}).get('bearish_divergences', []))
    weekly_bullish = len(result_item.divergence_results.get('weekly', {}).get('bullish_divergences', []))
    monthly_bearish = len(result_item.divergence_results.get('monthly', {}).get('bearish_divergences', []))
    monthly_bullish = len(result_item.divergence_results.get('monthly', {}).get('bullish_divergences', []))
    
    # 获取最新信号信息
    latest_signal_date = ''
    latest_signal_type = ''
    latest_date = None
    
    for timeframe, data in result_item.divergence_results.items():
        if isinstance(data, dict):
            for signal_type in ['bearish_divergences', 'bullish_divergences']:
                for signal in data.get(signal_type, []):
                    signal_date = signal.get('date')
                    if signal_date and (latest_date is None or signal_date > latest_date):
                        latest_date = signal_date
                        latest_signal_date = signal_date.strftime('%Y-%m-%d') if hasattr(signal_date, 'strftime') else str(signal_date)
                        latest_signal_type = f"{timeframe}{'顶背离' if signal_type == 'bearish_divergences' else '底背离'}"
    
    # 格式化扫描参数
    scan_params_str = f"周期:{','.join(result_item.scan_parameters.timeframes)}, 回看:{result_item.scan_parameters.lookback_days}天, 类型:{result_item.scan_parameters.divergence_type}"
    
    return [
        result_item.stock_info.symbol,
        result_item.stock_info.market,
        result_item.stock_info.name,
        result_item.get_signal_count(),
        daily_bearish,
        daily_bullish,
        weekly_bearish,
        weekly_bullish,
        monthly_bearish,
        monthly_bullish,
        latest_signal_date,
        latest_signal_type,
        scan_params_str,
        result_item.analysis_time
    ]
```

### 3. 数据流重构

#### 3.1 重构前数据流
```
MACDDivergenceScanCommand.execute()
  ├── _get_watchlist() / _get_all_stocks()
  ├── _refresh_watchlist_data()
  ├── _scan_macd_divergences()
  │   ├── get_stock_data_smart() (每只股票单独获取)
  │   └── MACDDivergenceIndicator.detect_divergences()
  └── 结果处理
```

#### 3.2 重构后数据流
```
MACDDivergenceScanCommand.execute()
  ├── BaseScanCommand._get_stock_list() (统一获取)
  ├── BaseScanCommand._refresh_stock_data() (统一刷新)
  ├── BaseScanCommand._scan_stocks_with_data()
  │   ├── BaseScanCommand._get_stock_data() (统一数据获取)
  │   └── _scan_single_stock()
  │       └── MACDDivergenceIndicator.analyze_stock(data)
  └── BaseScanCommand结果处理流程
```

#### 3.3 优势
1. **数据复用**：同一只股票数据可被多个指标复用
2. **缓存优化**：基类提供统一的数据缓存机制
3. **错误处理**：统一的错误处理和重试逻辑
4. **性能提升**：批量数据获取和处理

### 4. 时间周期处理重构

#### 4.1 当前实现问题
- 在扫描命令中进行数据重采样
- 逻辑分散，难以复用

#### 4.2 重构方案
```python
# 在MACDDivergenceIndicator中统一处理
def _resample_data_for_timeframes(self, data: pd.DataFrame, 
                                 timeframes: List[str]) -> Dict[str, pd.DataFrame]:
    """为不同时间周期重采样数据"""
    resampled_data = {}
    
    for timeframe in timeframes:
        if timeframe == 'daily':
            resampled_data['daily'] = data
        elif timeframe == 'weekly':
            resampled_data['weekly'] = self._resample_to_weekly(data)
        elif timeframe == 'monthly':
            resampled_data['monthly'] = self._resample_to_monthly(data)
    
    return resampled_data

def calculate(self, data: pd.DataFrame, **kwargs) -> Dict[str, Any]:
    """计算MACD背离信号"""
    timeframes = kwargs.get('timeframes', ['daily'])
    
    # 重采样数据
    resampled_data = self._resample_data_for_timeframes(data, timeframes)
    
    # 为每个时间周期计算背离
    results = {}
    for timeframe, tf_data in resampled_data.items():
        results[timeframe] = self._detect_divergences_for_timeframe(
            tf_data, **kwargs
        )
    
    return {
        'divergences': results,
        'data_sufficient': len(data) >= 60,
        'signal': self._has_any_signals(results)
    }
```

### 5. 输出文件管理

#### 5.1 自动输出路径生成
```python
def _generate_auto_output_path(self) -> str:
    """生成自动输出文件路径"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"macd_divergence_scan_results_{timestamp}.json"
    exports_dir = "/Users/xiangshuhan/Documents/code/python/projects/investing/data/exports"
    return os.path.join(exports_dir, filename)
```

#### 5.2 结果保存标准化
```python
def _save_results(self, scan_result: Any, output_file: str) -> None:
    """保存扫描结果到文件"""
    try:
        # 确保输出目录存在
        output_dir = os.path.dirname(output_file)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
        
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
```

### 6. 命令行接口重构

#### 6.1 参数标准化
```python
@classmethod
def add_arguments(cls, parser):
    """添加MACD背离扫描特定参数"""
    # 继承基类通用参数
    super().add_common_arguments(parser)
    
    # MACD背离特定参数
    parser.add_argument('--timeframes', nargs='+', 
                       choices=['daily', 'weekly', 'monthly'],
                       default=['daily', 'weekly', 'monthly'],
                       help='扫描的时间周期')
    parser.add_argument('--lookback-days', type=int, default=60,
                       help='背离检测回看天数')
    parser.add_argument('--divergence-type', 
                       choices=['bullish', 'bearish', 'both'],
                       default='both',
                       help='背离类型')
    parser.add_argument('--recent-signals-only', action='store_true',
                       help='只显示最近1周的信号')
```

#### 6.2 结果打印标准化
```python
def _print_results(self, scan_result: Any) -> None:
    """打印扫描结果"""
    print(f"\n" + "="*60)
    print(f"MACD顶底背离扫描结果")
    print(f"="*60)
    print(f"扫描完成时间: {scan_result.scan_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"扫描股票总数: {scan_result.total_scanned}")
    print(f"符合条件股票: {scan_result.hit_count}")
    
    if scan_result.hit_count == 0:
        print("\n未找到符合条件的股票")
        return
    
    print(f"\n符合条件的股票列表:")
    print(f"{'序号':<4}\t{'股票代码':<10}\t{'股票名称':<12}\t{'总信号':<6}\t{'日线':<8}\t{'周线':<8}\t{'月线':<8}\t{'最新信号':<20}")
    print("-" * 100)
    
    for i, item in enumerate(scan_result.result_items, 1):
        # 统计各时间周期信号数量
        daily_signals = len(item.divergence_results.get('daily', {}).get('bearish_divergences', [])) + \
                       len(item.divergence_results.get('daily', {}).get('bullish_divergences', []))
        weekly_signals = len(item.divergence_results.get('weekly', {}).get('bearish_divergences', [])) + \
                        len(item.divergence_results.get('weekly', {}).get('bullish_divergences', []))
        monthly_signals = len(item.divergence_results.get('monthly', {}).get('bearish_divergences', [])) + \
                         len(item.divergence_results.get('monthly', {}).get('bullish_divergences', []))
        
        # 获取最新信号类型
        latest_signal = self._get_latest_signal_summary(item.divergence_results)
        
        print(f"{i:<4}\t{item.stock_info.symbol:<10}\t{item.stock_info.name:<12}\t"
              f"{item.get_signal_count():<6}\t{daily_signals:<8}\t{weekly_signals:<8}\t{monthly_signals:<8}\t{latest_signal:<20}")

def _get_latest_signal_summary(self, divergence_results: Dict[str, Any]) -> str:
    """获取最新信号摘要"""
    latest_date = None
    latest_signal_type = ''
    
    for timeframe, data in divergence_results.items():
        if isinstance(data, dict):
            for signal_type in ['bearish_divergences', 'bullish_divergences']:
                for signal in data.get(signal_type, []):
                    signal_date = signal.get('date')
                    if signal_date and (latest_date is None or signal_date > latest_date):
                        latest_date = signal_date
                        signal_name = '顶背离' if signal_type == 'bearish_divergences' else '底背离'
                        latest_signal_type = f"{timeframe}{signal_name}"
    
    if latest_date:
        date_str = latest_date.strftime('%m-%d') if hasattr(latest_date, 'strftime') else str(latest_date)
        return f"{date_str} {latest_signal_type}"
    return '无'
```

#### 6.3 执行入口标准化
```python
def execute(self, **kwargs) -> ScanResult:
    """执行MACD背离扫描"""
    print(f"开始扫描MACD顶底背离信号...")
    
    # 获取扫描参数
    scan_params = self._get_scan_parameters(**kwargs)
    timeframes_str = ','.join([{'daily': '日线', 'weekly': '周线', 'monthly': '月线'}.get(tf, tf) for tf in scan_params.timeframes])
    divergence_type_str = {'bullish': '底背离', 'bearish': '顶背离', 'both': '顶底背离'}.get(scan_params.divergence_type, scan_params.divergence_type)
    
    print(f"扫描参数: {timeframes_str}, 回看{scan_params.lookback_days}天, 类型{divergence_type_str}")
    
    # 使用基类的标准执行流程
    return super().execute(**kwargs)
```

## 重构步骤

### 第一步：重构 MACDDivergenceIndicator
1. 实现 `BaseIndicator` 的标准接口
2. 重构 `calculate` 方法，移除数据获取逻辑
3. 标准化参数处理和结果格式
4. 添加数据验证逻辑

### 第二步：重构 MACDDivergenceScanCommand
1. 继承 `BaseScanCommand`
2. 实现必需的抽象方法
3. 创建参数类和结果项类
4. 重构扫描逻辑使用基类数据管理

### 第三步：测试和验证
1. 单元测试指标计算逻辑
2. 集成测试扫描流程
3. 性能测试和优化
4. 向后兼容性验证

### 第四步：文档和清理
1. 更新文档和注释
2. 清理废弃代码
3. 优化导入和依赖

## 预期效果

### 1. 代码质量提升
- **职责清晰**：指标专注计算，扫描专注数据管理
- **接口统一**：所有指标使用相同的分析接口
- **代码复用**：利用基类提供的通用功能

### 2. 性能优化
- **数据复用**：减少重复的数据获取
- **批量处理**：更高效的数据刷新机制
- **缓存优化**：基类提供的数据缓存功能

### 3. 可维护性提升
- **模块化设计**：清晰的模块边界
- **易于测试**：职责分离便于单元测试
- **易于扩展**：新增指标只需实现计算逻辑

### 4. 用户体验改善
- **统一接口**：所有扫描命令使用相同的参数模式
- **更好的错误处理**：统一的错误处理和提示
- **性能提升**：更快的扫描速度

## 总结

本重构方案将 MACD 背离扫描功能完全对齐到统一的架构体系中，实现了职责分离、接口统一和性能优化。通过参考 `scan_near_ma.py` 的成功实现模式，确保重构后的代码具有更好的可维护性、可测试性和扩展性。

重构完成后，MACD 背离扫描将成为架构统一的标准实现，为后续其他指标的重构提供参考模板。