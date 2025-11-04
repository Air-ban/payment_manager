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

class CustomerTaskRecord(Base):
    __tablename__ = "customer_task_records"

    id = Column(Integer, primary_key=True, index=True)
    task_code = Column(String, index=True)  # 任务编码
    project_id = Column(String, index=True)  # 项目ID
    production_line = Column(String)  # 产线名称
    sample_count = Column(Integer)  # 样本数
    role_name = Column(String)  # 角色名称
    invalid_sample_count = Column(Integer, default=0)  # 无效样本数
    no_object_sample_count = Column(Integer, default=0)  # 无对象样本数
    point_elements = Column(Integer, default=0)  # 点要素数
    line_elements = Column(Integer, default=0)  # 线要素数
    line_length = Column(Float, default=0)  # 线长度
    box_elements = Column(Integer, default=0)  # 框要素数
    face_elements = Column(Integer, default=0)  # 面要素数
    relation_elements = Column(Integer, default=0)  # 关系要素数
    global_attribute_elements = Column(Integer, default=0)  # 全图属性要素数
    classification_attribute_elements = Column(Integer, default=0)  # 分类属性要素数
    rotation_rectangle_count = Column(Integer, default=0)  # 旋转矩形要素数
    box_3d_count = Column(Integer, default=0)  # 3D框要素数
    line_3d_shape_points = Column(Integer, default=0)  # 3D线形状点个数
    line_3d_elements = Column(Integer, default=0)  # 3D线要素
    line_3d_length = Column(Float, default=0)  # 3D线长度
    polygon_3d_shape_points = Column(Integer, default=0)  # 3D多边形形状点个数
    polygon_3d_elements = Column(Integer, default=0)  # 3D多边形要素
    polygon_3d_perimeter = Column(Float, default=0)  # 3D多变形周长
    work_hours = Column(Float, default=0)  # 作业工时
    qc_hours = Column(Float, default=0)  # 质检工时
    worker = Column(String)  # 作业员
    acceptance_pass_count = Column(Integer, default=0)  # 验收通过次数
    upload_file_id = Column(Integer, ForeignKey("uploaded_files.id"))  # 关联上传的文件
    created_at = Column(DateTime, default=datetime.now)

    # 关联上传文件
    uploaded_file = relationship("UploadedFile", back_populates="task_records")

class UploadedFile(Base):
    __tablename__ = "uploaded_files"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String)  # 文件名
    original_filename = Column(String)  # 原始文件名
    file_path = Column(String)  # 文件路径
    file_size = Column(Integer)  # 文件大小
    upload_time = Column(DateTime, default=datetime.now)  # 上传时间
    uploader_id = Column(Integer, ForeignKey("users.id"))  # 上传者
    processed = Column(Boolean, default=False)  # 是否已处理
    processed_time = Column(DateTime, nullable=True)  # 处理时间
    record_count = Column(Integer, default=0)  # 记录数量

    # 关联上传者
    uploader = relationship("User")
    # 关联任务记录
    task_records = relationship("CustomerTaskRecord", back_populates="uploaded_file")

class AcceptanceData(Base):
    __tablename__ = "acceptance_data"

    id = Column(Integer, primary_key=True, index=True)
    settlement_period = Column(String, index=True)  # 结算周期 (A列)
    project = Column(String, index=True)  # 项目 (C列)
    task_id = Column(String, index=True)  # 任务ID (D列)
    role = Column(String)  # 角色 (E列)
    employee_name = Column(String, index=True)  # 人员姓名 (F列)
    settlement_quantity = Column(Float)  # 结算量 (G列)
    upload_file_id = Column(Integer, ForeignKey("uploaded_files.id"))  # 关联上传的文件
    created_at = Column(DateTime, default=datetime.now)

    # 关联上传文件
    uploaded_file = relationship("UploadedFile")

class CustomerSettlementCycle(Base):
    __tablename__ = "customer_settlement_cycle"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(String, index=True)  # 项目ID (A列)
    production_line = Column(String, index=True)  # 产线 (B列)
    month = Column(String, index=True)  # 月份 (C列)
    data_type = Column(String, index=True)  # 数据类型: "生产" 或 "验收"
    upload_file_id = Column(Integer, ForeignKey("uploaded_files.id"))  # 关联上传的文件
    created_at = Column(DateTime, default=datetime.now)

    # 关联上传文件
    uploaded_file = relationship("UploadedFile")

class CompanySettlementData(Base):
    __tablename__ = "company_settlement_data"

    id = Column(Integer, primary_key=True, index=True)
    settlement_period = Column(String, index=True)  # 结算周期 (A列)
    department = Column(String, index=True)  # 部门 (B列)
    production_line = Column(String)  # 产线 (C列)
    project_id = Column(String, index=True)  # 项目ID (D列)
    role = Column(String)  # 角色 (E列)
    employee_name = Column(String, index=True)  # 姓名 (F列)
    settlement_quantity = Column(Float)  # 结算量 (G列)
    upload_file_id = Column(Integer, ForeignKey("uploaded_files.id"))  # 关联上传的文件
    created_at = Column(DateTime, default=datetime.now)

    # 关联上传文件
    uploaded_file = relationship("UploadedFile")