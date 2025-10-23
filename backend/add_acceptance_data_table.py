import os
import sys
from sqlalchemy import create_engine, text
from database import SQLALCHEMY_DATABASE_URL

def add_acceptance_data_table():
    """添加验收数据表"""
    engine = create_engine(SQLALCHEMY_DATABASE_URL)
    
    # 创建验收数据表
    table_sql = """
    CREATE TABLE IF NOT EXISTS acceptance_data (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        settlement_period VARCHAR(255) NOT NULL,
        project VARCHAR(255) NOT NULL,
        task_id VARCHAR(255) NOT NULL,
        role VARCHAR(255) NOT NULL,
        employee_name VARCHAR(255) NOT NULL,
        settlement_quantity REAL NOT NULL,
        upload_file_id INTEGER NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (upload_file_id) REFERENCES uploaded_files (id)
    );
    """
    
    # 创建索引
    index_sqls = [
        "CREATE INDEX IF NOT EXISTS idx_acceptance_data_settlement_period ON acceptance_data (settlement_period);",
        "CREATE INDEX IF NOT EXISTS idx_acceptance_data_project ON acceptance_data (project);",
        "CREATE INDEX IF NOT EXISTS idx_acceptance_data_task_id ON acceptance_data (task_id);",
        "CREATE INDEX IF NOT EXISTS idx_acceptance_data_employee_name ON acceptance_data (employee_name);"
    ]
    
    try:
        with engine.connect() as conn:
            # 创建表
            conn.execute(text(table_sql))
            # 创建索引
            for index_sql in index_sqls:
                conn.execute(text(index_sql))
            conn.commit()
            print("验收数据表创建成功")
    except Exception as e:
        print(f"创建验收数据表失败: {e}")
        return False
    
    return True

if __name__ == "__main__":
    add_acceptance_data_table()