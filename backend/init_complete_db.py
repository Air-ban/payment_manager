#!/usr/bin/env python3
"""
完整的数据库初始化脚本，包含所有模型
"""

from database import engine, Base
from models import (
    User, Project, SalaryRecord, Department, SystemSettings, 
    EmployeeLevelRate, UploadedFile, CustomerTaskRecord, 
    AcceptanceData, CompanySettlementData, CustomerSettlementCycle
)
from auth import get_password_hash
from models import Role

def init_database():
    """初始化数据库，创建所有表并添加默认数据"""
    # 创建所有表
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully!")
    
    # 创建默认管理员用户
    from database import SessionLocal
    db = SessionLocal()
    
    try:
        # 首先创建默认部门
        admin_dept = db.query(Department).filter(Department.name == "管理部").first()
        if not admin_dept:
            admin_dept = Department(name="管理部", description="系统管理部门")
            db.add(admin_dept)
            print("默认管理部创建成功")
        
        tech_dept = db.query(Department).filter(Department.name == "技术部").first()
        if not tech_dept:
            tech_dept = Department(name="技术部", description="技术开发部门")
            db.add(tech_dept)
            print("默认技术部创建成功")
        
        db.commit()  # 提交部门创建，以便获取ID
        
        # 检查是否已存在管理员用户
        admin_user = db.query(User).filter(User.username == "admin").first()
        if not admin_user:
            admin_user = User(
                username="admin",
                hashed_password=get_password_hash("admin123"),
                role=Role.ADMIN,
                is_leader=False,
                department_id=admin_dept.id
            )
            db.add(admin_user)
            print("默认管理员用户创建成功：用户名：admin，密码：admin123")
        
        # 创建测试组长用户
        leader_user = db.query(User).filter(User.username == "leader").first()
        if not leader_user:
            leader_user = User(
                username="leader",
                hashed_password=get_password_hash("leader123"),
                role=Role.LEADER,
                is_leader=True,
                department_id=tech_dept.id
            )
            db.add(leader_user)
            print("测试组长用户创建成功：用户名：leader，密码：leader123")
        
        # 创建默认系统设置
        from models import SystemSettings
        settings = db.query(SystemSettings).first()
        if not settings:
            settings = SystemSettings(training_unit_price=100.0)
            db.add(settings)
            print("默认系统设置创建成功")
        
        # 创建默认人员等级单价
        default_rates = {
            'P1': 1.0,   # P1等级：1积分 = 1元人民币
            'P2': 1.3,   # P2等级：1积分 = 1.3元人民币
            'P3': 1.6,   # P3等级：1积分 = 1.6元人民币
            'P4': 1.9,   # P4等级：1积分 = 1.9元人民币
            'P5': 2.2,   # P5等级：1积分 = 2.2元人民币
            'P6': 2.6    # P6等级：1积分 = 2.6元人民币
        }
        
        for level, rate in default_rates.items():
            existing_rate = db.query(EmployeeLevelRate).filter(EmployeeLevelRate.level == level).first()
            if not existing_rate:
                new_rate = EmployeeLevelRate(level=level, rate=rate)
                db.add(new_rate)
        
        print("默认人员等级单价创建成功")
        
        db.commit()
    except Exception as e:
        print(f"Error creating default data: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    init_database()
    print("数据库初始化完成")