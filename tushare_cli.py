#!/usr/bin/env python3
"""Tushare Pro CLI 工具 - 优化版"""

import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta

# 添加包路径
sys.path.insert(0, os.path.expanduser("~/.local/lib/python3.12/site-packages"))

import tushare as ts
import pandas as pd

# Token 配置
TOKEN = "25c4045515721ea0d72efcd6911e2018d16dc1c1e58ac0932c6400ce"
ts.set_token(TOKEN)
pro = ts.pro_api()

# 缓存目录
CACHE_DIR = os.path.expanduser("~/.openclaw/workspace/cache/tushare")
os.makedirs(CACHE_DIR, exist_ok=True)

def get_cache_file(key):
    return os.path.join(CACHE_DIR, f"{key}.json")

def read_cache(key, max_age_minutes=5):
    cache_file = get_cache_file(key)
    if not os.path.exists(cache_file):
        return None
    mtime = os.path.getmtime(cache_file)
    if datetime.now().timestamp() - mtime > max_age_minutes * 60:
        return None
    try:
        with open(cache_file, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return None

def write_cache(key, data):
    cache_file = get_cache_file(key)
    try:
        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, default=str)
    except Exception as e:
        print(f"Cache error: {e}", file=sys.stderr)

def get_stock_data(code):
    """获取个股数据"""
    cache_key = f"stock_{code}"
    cached = read_cache(cache_key)
    if cached:
        return cached
    
    try:
        ts_code = f"{code}.SZ" if code.startswith(("0", "3")) else f"{code}.SH"
        
        # 基本信息
        basic = pro.stock_basic(ts_code=ts_code)
        name = basic["name"].values[0] if not basic.empty else code
        
        # 日线数据
        daily = pro.daily(ts_code=ts_code, limit=2)
        if daily.empty:
            return {"status": "error", "message": "No data"}
        
        latest = daily.iloc[0]
        prev = daily.iloc[1] if len(daily) > 1 else latest
        
        # 每日指标
        try:
            indicator = pro.daily_basic(ts_code=ts_code, trade_date=latest["trade_date"])
            pe = float(indicator["pe"].values[0]) if not indicator.empty else None
            pb = float(indicator["pb"].values[0]) if not indicator.empty else None
        except:
            pe = pb = None
        
        data = {
            "code": code,
            "name": name,
            "price": float(latest["close"]),
            "change": float(latest["close"] - prev["close"]),
            "change_pct": float(latest["pct_chg"]),
            "volume": float(latest["vol"]),
            "amount": float(latest["amount"]),
            "pe": pe,
            "pb": pb,
            "trade_date": latest["trade_date"],
            "update_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        result = {"status": "success", "data": data}
        write_cache(cache_key, result)
        return result
    except Exception as e:
        return {"status": "error", "message": str(e)}

def get_index_data():
    """获取指数数据"""
    cache_key = "index_data"
    cached = read_cache(cache_key)
    if cached:
        return cached
    
    try:
        indices = [
            ("000001.SH", "上证指数"),
            ("399001.SZ", "深证成指"),
            ("399006.SZ", "创业板指"),
            ("000300.SH", "沪深300")
        ]
        
        data = []
        for ts_code, name in indices:
            try:
                df = pro.index_daily(ts_code=ts_code, limit=1)
                if not df.empty:
                    row = df.iloc[0]
                    data.append({
                        "code": ts_code,
                        "name": name,
                        "price": float(row["close"]),
                        "change_pct": float(row["pct_chg"]),
                        "trade_date": row["trade_date"]
                    })
            except:
                continue
        
        result = {"status": "success", "data": data, "count": len(data)}
        write_cache(cache_key, result)
        return result
    except Exception as e:
        return {"status": "error", "message": str(e)}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--action", required=True, choices=["stock", "index", "sector", "moneyflow"])
    parser.add_argument("--code", default="000001")
    args = parser.parse_args()
    
    if args.action == "stock":
        result = get_stock_data(args.code)
    elif args.action == "index":
        result = get_index_data()
    elif args.action == "sector":
        result = get_sector_data()
    elif args.action == "moneyflow":
        result = get_money_flow(args.code)
    else:
        result = {"status": "error", "message": "Unknown action"}
    
    print(json.dumps(result, ensure_ascii=False, indent=2))

def get_sector_data():
    """获取板块数据"""
    cache_key = "sector_data"
    cached = read_cache(cache_key, max_age_minutes=10)
    if cached:
        return cached
    
    try:
        # 获取行业板块日线
        df = pro.ths_daily(trade_date=(datetime.now() - timedelta(days=1)).strftime("%Y%m%d"))
        if df.empty:
            return {"status": "error", "message": "No sector data"}
        
        # 按涨跌幅排序
        df_sorted = df.sort_values('pct_change', ascending=False)
        
        data = []
        for _, row in df_sorted.head(10).iterrows():
            data.append({
                "name": row['name'],
                "change_pct": float(row['pct_change']) if pd.notna(row['pct_change']) else 0,
                "trade_date": row['trade_date']
            })
        
        result = {"status": "success", "data": data, "count": len(data)}
        write_cache(cache_key, result)
        return result
    except Exception as e:
        return {"status": "error", "message": str(e)}

def get_money_flow(code):
    """获取个股资金流向"""
    cache_key = f"moneyflow_{code}"
    cached = read_cache(cache_key, max_age_minutes=5)
    if cached:
        return cached
    
    try:
        ts_code = f"{code}.SZ" if code.startswith(("0", "3")) else f"{code}.SH"
        
        # 获取资金流向
        df = pro.moneyflow(ts_code=ts_code, limit=1)
        if df.empty:
            return {"status": "error", "message": "No money flow data"}
        
        row = df.iloc[0]
        data = {
            "code": code,
            "trade_date": row['trade_date'],
            "buy_sm_vol": float(row['buy_sm_vol']) if pd.notna(row['buy_sm_vol']) else 0,
            "sell_sm_vol": float(row['sell_sm_vol']) if pd.notna(row['sell_sm_vol']) else 0,
            "buy_lg_vol": float(row['buy_lg_vol']) if pd.notna(row['buy_lg_vol']) else 0,
            "sell_lg_vol": float(row['sell_lg_vol']) if pd.notna(row['sell_lg_vol']) else 0,
        }
        
        result = {"status": "success", "data": data}
        write_cache(cache_key, result)
        return result
    except Exception as e:
        return {"status": "error", "message": str(e)}

if __name__ == "__main__":
    main()
