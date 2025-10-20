# 先导入所有模型，确保它们被注册到Base.metadata
from models import User, Project, SalaryRecord, Role, SettlementType
from database import engine, Base
import sqlite3
import os

def test_database():
    print("Testing database connection...")
    
    # 删除现有的数据库文件重新开始
    db_path = "salary.db"
    if os.path.exists(db_path):
        print(f"Removing existing database file: {db_path}")
        os.remove(db_path)
    
    # 检查导入的模型
    print(f"Imported models: User={User}, Project={Project}, SalaryRecord={SalaryRecord}")
    print(f"Base metadata tables: {list(Base.metadata.tables.keys())}")
    
    # 如果表还是空的，手动确保模型被加载
    if not Base.metadata.tables:
        print("No tables found in metadata, forcing model registration...")
        # 通过引用模型属性来确保它们被加载
        _ = User.__tablename__
        _ = Project.__tablename__
        _ = SalaryRecord.__tablename__
        print(f"Base metadata tables after forced registration: {list(Base.metadata.tables.keys())}")
    
    # 尝试创建表
    print("Creating tables...")
    try:
        Base.metadata.create_all(bind=engine)
        print("Tables created successfully!")
    except Exception as e:
        print(f"Error creating tables: {e}")
        import traceback
        traceback.print_exc()
    
    # 检查数据库文件
    if os.path.exists(db_path):
        print(f"Database file created: {db_path}")
        print(f"File size: {os.path.getsize(db_path)} bytes")
        
        # 直接连接SQLite查看表
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = cursor.fetchall()
            print(f"Created tables: {tables}")
            
            # 查看表结构
            for table in tables:
                table_name = table[0]
                print(f"\nTable structure for {table_name}:")
                cursor.execute(f"PRAGMA table_info({table_name});")
                columns = cursor.fetchall()
                for col in columns:
                    print(f"  {col[1]}: {col[2]}")
            
            conn.close()
        except Exception as e:
            print(f"Error checking tables: {e}")
    else:
        print("Database file was not created")

if __name__ == "__main__":
    test_database()