from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class DepartmentBase(BaseModel):
    name: str
    description: Optional[str] = None

class DepartmentCreate(DepartmentBase):
    pass

class DepartmentResponse(DepartmentBase):
    id: int
    created_at: datetime

class SystemSettingsResponse(BaseModel):
    id: int
    training_unit_price: float
    updated_at: datetime

    class Config:
        from_attributes = True

class EmployeeLevelRateResponse(BaseModel):
    id: int
    level: str
    rate: float
    updated_at: datetime

    class Config:
        from_attributes = True

class EmployeeLevelRateUpdate(BaseModel):
    rate: float

class UserBase(BaseModel):
    username: str
    role: str
    is_leader: bool = False
    department_id: Optional[int] = None

class UserCreate(UserBase):
    password: str

class UserResponse(UserBase):
    id: int
    department_name: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class ProjectBase(BaseModel):
    period: str
    first_level_project: str
    work_item_name: str  # 作业项名称（原二级项目）
    work_item_level: Optional[str] = None  # 作业项等级（G列）
    efficiency_standard: float  # 标效（单人单日产出量要求）
    client: str
    role: str
    settlement_type: str
    unit_price: float

class ProjectCreate(ProjectBase):
    pass

class ProjectResponse(ProjectBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

class SalaryRecordResponse(BaseModel):
    id: int
    period: str
    department: str
    project: str
    task_id: str
    role: str
    employee_name: str
    employee_level: Optional[str] = None  # 人员等级，可选字段
    settlement_quantity: float
    unit_price: Optional[float]  # 积分单价
    settlement_ratio: float
    final_points: float
    quality_deduction: float
    training_days: float
    training_unit_price: float
    training_score: float
    training_settlement: float
    additional_amount: float
    final_salary: float
    calculation_status: str  # 计算状态
    created_at: datetime

    class Config:
        from_attributes = True