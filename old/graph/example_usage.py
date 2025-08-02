# 底部抬升区域图表绘制使用示例
import sys
import os

# 添加路径以便导入模块
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from graph.lifting_chart import plot_lifting_zones_interactive, save_chart_html, demo_chart

def example_basic_usage():
    """
    基础使用示例
    """
    print("=== 基础使用示例 ===")
    
    # 生成图表
    fig = plot_lifting_zones_interactive(
        symbol='600584',  # 股票代码
        market='cn',      # 市场
        min_points=3,     # 最少抬升点数
        window=20,        # 分析窗口
        start_date='2024-01-01',
        end_date='2025-07-31'
    )
    
    # 保存图表
    save_chart_html(fig, "basic_example.html")
    print("基础示例图表已生成")

def example_custom_parameters():
    """
    自定义参数示例
    """
    print("\n=== 自定义参数示例 ===")
    
    # 使用自定义参数
    fig = plot_lifting_zones_interactive(
        symbol='000001',
        market='cn',
        min_points=4,      # 更严格的抬升点数要求
        window=30,         # 更大的分析窗口
        min_gap=3,         # 更大的最小间隔
        max_range=0.2,     # 更小的最大振幅
        span=3,            # 更大的局部低点识别跨度
        start_date='2024-06-01',
        end_date='2024-12-31',
        show_volume=True,  # 显示成交量
        chart_height=1000  # 更高的图表
    )
    
    save_chart_html(fig, "custom_parameters.html")
    print("自定义参数示例图表已生成")

def example_multiple_stocks():
    """
    多股票对比示例
    """
    print("\n=== 多股票分析示例 ===")
    
    stocks = ['600584', '000001', '000002']
    
    for stock in stocks:
        print(f"正在分析股票: {stock}")
        try:
            fig = plot_lifting_zones_interactive(
                symbol=stock,
                market='cn',
                min_points=3,
                window=25,
                start_date='2024-01-01',
                end_date='2025-07-31'
            )
            
            save_chart_html(fig, f"{stock}_analysis.html", auto_open=False)
            print(f"  {stock} 分析完成")
            
        except Exception as e:
            print(f"  {stock} 分析失败: {e}")
    
    print("多股票分析完成")

def example_no_volume():
    """
    不显示成交量的示例
    """
    print("\n=== 不显示成交量示例 ===")
    
    fig = plot_lifting_zones_interactive(
        symbol='600584',
        market='cn',
        show_volume=False,  # 不显示成交量
        chart_height=600    # 较小的图表高度
    )
    
    save_chart_html(fig, "no_volume_example.html")
    print("无成交量示例图表已生成")

def run_all_examples():
    """
    运行所有示例
    """
    print("开始运行所有示例...\n")
    
    try:
        example_basic_usage()
        example_custom_parameters()
        example_no_volume()
        example_multiple_stocks()
        
        print("\n=== 所有示例运行完成 ===")
        print("生成的HTML文件可以在浏览器中打开查看交互式图表")
        
    except Exception as e:
        print(f"运行示例时出错: {e}")

if __name__ == '__main__':
    # 可以选择运行单个示例或所有示例
    
    # 运行演示
    print("运行快速演示...")
    demo_chart()
    
    # 或者运行所有示例
    # run_all_examples()
    
    # 或者运行单个示例
    # example_basic_usage()