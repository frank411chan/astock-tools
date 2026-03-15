#!/usr/bin/env python3
"""
股票数据获取类 - Tushare Pro 封装
用于演示 Coding Agent 代码生成能力
"""

import logging
from typing import Optional, Dict, List, Union
from datetime import datetime, timedelta
import pandas as pd
import tushare as ts

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class StockDataFetcher:
    """
    股票数据获取类
    
    封装 Tushare Pro API，提供股票数据获取功能
    
    Attributes:
        token: Tushare Pro API Token
        pro: Tushare Pro API 实例
    
    Example:
        >>> fetcher = StockDataFetcher("your_token_here")
        >>> data = fetcher.get_daily_data("000001.SZ", "20240101", "20240315")
        >>> print(data.head())
    """
    
    def __init__(self, token: str):
        """
        初始化数据获取器
        
        Args:
            token: Tushare Pro API Token
        """
        self.token = token
        try:
            ts.set_token(token)
            self.pro = ts.pro_api()
            logger.info("StockDataFetcher initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Tushare Pro: {e}")
            raise
    
    def get_daily_data(
        self, 
        code: str, 
        start_date: Optional[str] = None, 
        end_date: Optional[str] = None,
        fields: Optional[str] = None
    ) -> pd.DataFrame:
        """
        获取股票日线数据
        
        Args:
            code: 股票代码，如 "000001.SZ"
            start_date: 开始日期，格式 "YYYYMMDD"，默认30天前
            end_date: 结束日期，格式 "YYYYMMDD"，默认今天
            fields: 指定字段，默认全部
        
        Returns:
            DataFrame 包含日线数据
        
        Raises:
            ValueError: 参数错误
            Exception: API调用失败
        """
        try:
            # 设置默认日期
            if not end_date:
                end_date = datetime.now().strftime("%Y%m%d")
            if not start_date:
                start_date = (datetime.now() - timedelta(days=30)).strftime("%Y%m%d")
            
            # 参数验证
            if len(code) < 6:
                raise ValueError(f"Invalid stock code: {code}")
            
            logger.info(f"Fetching daily data for {code} from {start_date} to {end_date}")
            
            # 调用API
            df = self.pro.daily(
                ts_code=code,
                start_date=start_date,
                end_date=end_date,
                fields=fields
            )
            
            if df.empty:
                logger.warning(f"No data found for {code}")
                return pd.DataFrame()
            
            logger.info(f"Successfully fetched {len(df)} records for {code}")
            return df
            
        except ValueError as e:
            logger.error(f"Parameter error: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to fetch daily data: {e}")
            raise
    
    def get_realtime_quote(self, code: str) -> Dict[str, Union[str, float]]:
        """
        获取股票实时行情
        
        Args:
            code: 股票代码，如 "000001.SZ"
        
        Returns:
            字典包含实时行情数据
            {
                'code': '000001.SZ',
                'name': '平安银行',
                'price': 10.5,
                'change_pct': 2.5,
                'volume': 1000000,
                'amount': 10500000.0
            }
        """
        try:
            logger.info(f"Fetching realtime quote for {code}")
            
            # 获取最新日线数据作为实时行情
            df = self.pro.daily(ts_code=code, limit=1)
            
            if df.empty:
                raise ValueError(f"No data found for {code}")
            
            latest = df.iloc[0]
            
            # 获取股票基本信息
            basic_df = self.pro.stock_basic(ts_code=code)
            name = basic_df['name'].values[0] if not basic_df.empty else code
            
            result = {
                'code': code,
                'name': name,
                'trade_date': latest['trade_date'],
                'open': float(latest['open']),
                'high': float(latest['high']),
                'low': float(latest['low']),
                'close': float(latest['close']),
                'pre_close': float(latest['pre_close']),
                'change': float(latest['change']),
                'pct_chg': float(latest['pct_chg']),
                'vol': float(latest['vol']),
                'amount': float(latest['amount'])
            }
            
            logger.info(f"Successfully fetched realtime quote for {code}")
            return result
            
        except Exception as e:
            logger.error(f"Failed to fetch realtime quote: {e}")
            raise
    
    def get_fundamental_data(self, code: str) -> Dict[str, Union[str, float]]:
        """
        获取股票基本面数据
        
        Args:
            code: 股票代码，如 "000001.SZ"
        
        Returns:
            字典包含基本面数据
            {
                'code': '000001.SZ',
                'name': '平安银行',
                'industry': '银行',
                'pe': 5.2,
                'pb': 0.8,
                'total_mv': 2000000000.0
            }
        """
        try:
            logger.info(f"Fetching fundamental data for {code}")
            
            # 获取最新交易日期
            trade_date = (datetime.now() - timedelta(days=1)).strftime("%Y%m%d")
            
            # 获取每日指标
            daily_basic = self.pro.daily_basic(ts_code=code, trade_date=trade_date)
            
            # 获取股票基本信息
            basic_info = self.pro.stock_basic(ts_code=code)
            
            if daily_basic.empty or basic_info.empty:
                raise ValueError(f"No fundamental data found for {code}")
            
            daily = daily_basic.iloc[0]
            basic = basic_info.iloc[0]
            
            result = {
                'code': code,
                'name': basic['name'],
                'industry': basic['industry'],
                'area': basic['area'],
                'list_date': basic['list_date'],
                'trade_date': daily['trade_date'],
                'pe': float(daily['pe']) if pd.notna(daily['pe']) else None,
                'pb': float(daily['pb']) if pd.notna(daily['pb']) else None,
                'ps': float(daily['ps']) if pd.notna(daily['ps']) else None,
                'total_mv': float(daily['total_mv']) if pd.notna(daily['total_mv']) else None,
                'circ_mv': float(daily['circ_mv']) if pd.notna(daily['circ_mv']) else None,
                'total_share': float(daily['total_share']) if pd.notna(daily['total_share']) else None,
                'float_share': float(daily['float_share']) if pd.notna(daily['float_share']) else None,
                'free_share': float(daily['free_share']) if pd.notna(daily['free_share']) else None,
                'turnover_rate': float(daily['turnover_rate']) if pd.notna(daily['turnover_rate']) else None,
                'turnover_rate_f': float(daily['turnover_rate_f']) if pd.notna(daily['turnover_rate_f']) else None
            }
            
            logger.info(f"Successfully fetched fundamental data for {code}")
            return result
            
        except Exception as e:
            logger.error(f"Failed to fetch fundamental data: {e}")
            raise


# 使用示例
if __name__ == "__main__":
    # 初始化（使用你的Token）
    TOKEN = "your_tushare_token_here"
    fetcher = StockDataFetcher(TOKEN)
    
    # 示例1：获取日线数据
    print("=" * 50)
    print("示例1：获取日线数据")
    print("=" * 50)
    daily_data = fetcher.get_daily_data("000001.SZ", "20240301", "20240315")
    print(daily_data.head())
    
    # 示例2：获取实时行情
    print("\n" + "=" * 50)
    print("示例2：获取实时行情")
    print("=" * 50)
    realtime = fetcher.get_realtime_quote("000001.SZ")
    print(f"股票：{realtime['name']} ({realtime['code']})")
    print(f"收盘价：{realtime['close']}")
    print(f"涨跌幅：{realtime['pct_chg']}%")
    
    # 示例3：获取基本面数据
    print("\n" + "=" * 50)
    print("示例3：获取基本面数据")
    print("=" * 50)
    fundamental = fetcher.get_fundamental_data("000001.SZ")
    print(f"股票：{fundamental['name']}")
    print(f"行业：{fundamental['industry']}")
    print(f"市盈率：{fundamental['pe']}")
    print(f"市净率：{fundamental['pb']}")
    print(f"总市值：{fundamental['total_mv'] / 10000:.2f}亿元")
