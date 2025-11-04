import sqlite3
import os

def migrate_database():
    db_path = "salary.db"
    
    if not os.path.exists(db_path):
        print(f"数据库文件 {db_path} 不存在")
        return
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 检查当前的表结构
        cursor.execute("PRAGMA table_info(projects)")
        columns = [column[1] for column in cursor.fetchall()]
        print(f"当前projects表字段: {columns}")
        
        # 如果存在second_level_project列，重命名为work_item_name
        if 'second_level_project' in columns and 'work_item_name' not in columns:
            print("正在将second_level_project重命名为work_item_name...")
            cursor.execute("ALTER TABLE projects RENAME COLUMN second_level_project TO work_item_name")
            print("重命名完成")
        
        # 如果存在work_item_name列但不包含数据，添加注释
        if 'work_item_name' in columns:
            print("work_item_name列已存在")
        
        # 添加work_item_level列（如果不存在）
        if 'work_item_level' not in columns:
            print("正在添加work_item_level列...")
            cursor.execute("ALTER TABLE projects ADD COLUMN work_item_level TEXT")
            print("work_item_level列添加完成")
        else:
            print("work_item_level列已存在")
        
        # 添加efficiency_standard列（如果不存在）
        if 'efficiency_standard' not in columns:
            print("正在添加efficiency_standard列...")
            cursor.execute("ALTER TABLE projects ADD COLUMN efficiency_standard REAL DEFAULT 0")
            print("efficiency_standard列添加完成")
        else:
            print("efficiency_standard列已存在")
        
        # 再次检查表结构
        cursor.execute("PRAGMA table_info(projects)")
        new_columns = [column[1] for column in cursor.fetchall()]
        print(f"更新后的projects表字段: {new_columns}")
        
        # 检查users表结构
        cursor.execute("PRAGMA table_info(users)")
        user_columns = [column[1] for column in cursor.fetchall()]
        print(f"当前users表字段: {user_columns}")
        
        # 添加department_id列（如果不存在）
        if 'department_id' not in user_columns:
            print("正在添加department_id列到users表...")
            cursor.execute("ALTER TABLE users ADD COLUMN department_id INTEGER")
            print("department_id列添加完成")
        else:
            print("department_id列已存在")
        
        # 再次检查users表结构
        cursor.execute("PRAGMA table_info(users)")
        new_user_columns = [column[1] for column in cursor.fetchall()]
        print(f"更新后的users表字段: {new_user_columns}")
        
        # 检查salary_records表结构
        cursor.execute("PRAGMA table_info(salary_records)")
        salary_columns = [column[1] for column in cursor.fetchall()]
        print(f"当前salary_records表字段: {salary_columns}")
        
        # 添加unit_price列（如果不存在）
        if 'unit_price' not in salary_columns:
            print("正在添加unit_price列到salary_records表...")
            cursor.execute("ALTER TABLE salary_records ADD COLUMN unit_price REAL")
            print("unit_price列添加完成")
        else:
            print("unit_price列已存在")
        
        # 添加calculation_status列（如果不存在）
        if 'calculation_status' not in salary_columns:
            print("正在添加calculation_status列到salary_records表...")
            cursor.execute("ALTER TABLE salary_records ADD COLUMN calculation_status VARCHAR(20) DEFAULT 'completed'")
            print("calculation_status列添加完成")
        else:
            print("calculation_status列已存在")
        
        # 再次检查salary_records表结构
        cursor.execute("PRAGMA table_info(salary_records)")
        new_salary_columns = [column[1] for column in cursor.fetchall()]
        print(f"更新后的salary_records表字段: {new_salary_columns}")
        
        # 检查company_settlement_data表是否存在
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='company_settlement_data'")
        table_exists = cursor.fetchone()
        
        if not table_exists:
            print("正在创建company_settlement_data表...")
            cursor.execute("""
                CREATE TABLE company_settlement_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    settlement_period VARCHAR(100) NOT NULL,
                    department VARCHAR(100) NOT NULL,
                    production_line VARCHAR(100),
                    project_id VARCHAR(100) NOT NULL,
                    role VARCHAR(50),
                    employee_name VARCHAR(100),
                    settlement_quantity REAL NOT NULL,
                    upload_file_id INTEGER,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (upload_file_id) REFERENCES uploaded_files (id)
                )
            """)
            
            # 创建索引
            cursor.execute("CREATE INDEX idx_company_settlement_period ON company_settlement_data(settlement_period)")
            cursor.execute("CREATE INDEX idx_company_department ON company_settlement_data(department)")
            cursor.execute("CREATE INDEX idx_company_project_id ON company_settlement_data(project_id)")
            cursor.execute("CREATE INDEX idx_company_employee_name ON company_settlement_data(employee_name)")
            
            print("company_settlement_data表创建完成")
        else:
            print("company_settlement_data表已存在")
            # 检查表结构
            cursor.execute("PRAGMA table_info(company_settlement_data)")
            company_columns = [column[1] for column in cursor.fetchall()]
            print(f"当前company_settlement_data表字段: {company_columns}")
        
        conn.commit()
        print("数据库迁移完成")
        
    except Exception as e:
        print(f"迁移过程中出现错误: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    migrate_database()