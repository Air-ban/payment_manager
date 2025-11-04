from database import engine, Base
from models import User, Project, SalaryRecord, Department, SystemSettings, EmployeeLevelRate, UploadedFile, CustomerTaskRecord, AcceptanceData, CompanySettlementData, CustomerSettlementCycle
from auth import get_password_hash
from models import Role

def init_database():
    # 创建所有表
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully!")
    
    # 创建默认管理员用户
    from database import SessionLocal
    db = SessionLocal()
    
    try:
        # 检查是否已存在管理员用户
        admin_user = db.query(User).filter(User.username == "admin").first()
        if not admin_user:
            admin_user = User(
                username="admin",
                hashed_password=get_password_hash("admin123"),
                role=Role.ADMIN,
                is_leader=False,
                department="管理部"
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
                department="技术部"
            )
            db.add(leader_user)
            print("测试组长用户创建成功：用户名：leader，密码：leader123")
        
        db.commit()
    except Exception as e:
        print(f"Error creating users: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    init_database()
    print("数据库初始化完成")