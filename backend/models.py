from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Enum, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import enum

# 从database模块导入Base，确保使用同一个实例
from database import Base

class SystemSettings(Base):
    __tablename__ = "system_settings"
    
    id = Column(Integer, primary_key=True, index=True)
    training_unit_price = Column(Float, default=100.0)  # 培训单价
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

class EmployeeLevelRate(Base):
    __tablename__ = "employee_level_rates"
    
    id = Column(Integer, primary_key=True, index=True)
    level = Column(String, unique=True, index=True)  # 人员等级: P1-P6
    rate = Column(Float)  # 积分单价
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

class Role(str, enum.Enum):
    ADMIN = "admin"
    LEADER = "leader"
    USER = "user"

class SettlementType(str, enum.Enum):
    POINT = "点"
    LINE = "线"
    BOX = "框"
    FRAME = "帧"
    BOX_3D = "3D框"
    BOX_2D = "2D框"

class Department(Base):
    __tablename__ = "departments"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    description = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    
    # 关联用户
    users = relationship("User", back_populates="department_obj")

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    role = Column(Enum(Role), default=Role.USER)
    is_leader = Column(Boolean, default=False)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    
    # 关联部门
    department_obj = relationship("Department", back_populates="users")

class Project(Base):
    __tablename__ = "projects"
    
    id = Column(Integer, primary_key=True, index=True)
    period = Column(String, index=True)  # 结算周期
    first_level_project = Column(String)  # 一级项目
    work_item_name = Column(String)  # 作业项名称（原二级项目）
    work_item_level = Column(String, nullable=True)  # 作业项等级（G列）
    efficiency_standard = Column(Float)  # 标效（单人单日产出量要求）
    client = Column(String)  # 甲方
    role = Column(String)  # 角色
    settlement_type = Column(Enum(SettlementType))  # 结算类型
    unit_price = Column(Float)  # 积分单价
    created_at = Column(DateTime, default=datetime.now)

class SalaryRecord(Base):
    __tablename__ = "salary_records"
    
    id = Column(Integer, primary_key=True, index=True)
    period = Column(String, index=True)  # 结算周期
    department = Column(String, index=True)  # 部门
    project = Column(String)  # 具体项目
    task_id = Column(String)  # 任务ID
    role = Column(String)  # 角色
    employee_name = Column(String, index=True)  # 实际人员姓名
    employee_level = Column(String, default='P1')  # 人员等级: P1-P6
    settlement_quantity = Column(Float)  # 结算量
    unit_price = Column(Float, nullable=True)  # 积分单价
    settlement_ratio = Column(Float)  # 积分结算比例
    final_points = Column(Float)  # 最终结算积分
    quality_deduction = Column(Float, default=0)  # 质量扣分
    training_days = Column(Float, default=0)  # 培训天数
    training_unit_price = Column(Float, default=0)  # 培训单价
    training_score = Column(Float, default=0)  # 培训评分
    training_settlement = Column(Float, default=0)  # 培训结算
    additional_amount = Column(Float, default=0)  # 附加结算金额
    final_salary = Column(Float)  # 最终薪资
    calculation_status = Column(String, default='completed')  # 计算状态: completed, pending
    created_at = Column(DateTime, default=datetime.now)