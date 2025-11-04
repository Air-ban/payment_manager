#!/usr/bin/env python3
"""
添加客户结算周期表的迁移脚本
"""

from sqlalchemy import create_engine, text
from database import DATABASE_URL
from models import Base

def add_customer_settlement_cycle_table():
    """添加客户结算周期表"""
    engine = create_engine(DATABASE_URL)
    
    # 创建新表
    Base.metadata.create_all(bind=engine)
    
    print("客户结算周期表创建成功")

if __name__ == "__main__":
    add_customer_settlement_cycle_table()