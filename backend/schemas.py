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

class UploadedFileResponse(BaseModel):
    id: int
    filename: str
    original_filename: str
    file_size: int
    upload_time: datetime
    uploader_id: int
    processed: bool
    processed_time: Optional[datetime] = None
    record_count: int

    class Config:
        from_attributes = True

class CustomerTaskRecordResponse(BaseModel):
    id: int
    task_code: str
    project_id: str
    production_line: str
    sample_count: int
    role_name: str
    invalid_sample_count: int = 0
    no_object_sample_count: int = 0
    point_elements: int = 0
    line_elements: int = 0
    line_length: float = 0
    box_elements: int = 0
    face_elements: int = 0
    relation_elements: int = 0
    global_attribute_elements: int = 0
    classification_attribute_elements: int = 0
    rotation_rectangle_count: int = 0
    box_3d_count: int = 0
    line_3d_shape_points: int = 0
    line_3d_elements: int = 0
    line_3d_length: float = 0
    polygon_3d_shape_points: int = 0
    polygon_3d_elements: int = 0
    polygon_3d_perimeter: float = 0
    work_hours: float = 0
    qc_hours: float = 0
    worker: str
    acceptance_pass_count: int = 0
    upload_file_id: int
    created_at: datetime

    class Config:
        from_attributes = True

class FileUploadResponse(BaseModel):
    success: bool
    message: str
    file_id: Optional[int] = None
    records_count: Optional[int] = None
    original_filename: Optional[str] = None

class AcceptanceDataResponse(BaseModel):
    id: int
    settlement_period: str  # 结算周期 (A列)
    project: str  # 项目 (C列)
    task_id: str  # 任务ID (D列)
    role: str  # 角色 (E列)
    employee_name: str  # 人员姓名 (F列)
    settlement_quantity: float  # 结算量 (G列)
    upload_file_id: int
    created_at: datetime

    class Config:
        from_attributes = True

# 数据匹配相关Schema
class DataMatchingRequest(BaseModel):
    role: Optional[str] = None
    project: Optional[str] = None
    production_line: Optional[str] = None
    settlement_period: Optional[str] = None
    comparison_result: Optional[str] = None  # equal, worker_higher, acceptance_higher
    page: int = 1
    size: int = 20

class AcceptanceDataMatch(BaseModel):
    id: int
    settlementPeriod: str
    project: str
    taskId: str
    role: str
    employeeName: str
    settlementQuantity: float
    createdAt: datetime

class WorkerDataMatch(BaseModel):
    taskCode: str
    projectId: str
    productionLine: str
    boxElements: Optional[int] = 0
    worker: Optional[str] = ""

class ComparisonResult(BaseModel):
    difference: float
    result: str
    acceptanceHigher: Optional[bool] = None

class DataMatchingItem(BaseModel):
    acceptanceData: AcceptanceDataMatch
    workerData: WorkerDataMatch
    comparison: ComparisonResult

class DataMatchingResponse(BaseModel):
    items: list[DataMatchingItem]
    total: int
    page: int
    size: int

class DataMatchingStatistics(BaseModel):
    totalMatches: int
    acceptanceHigherCount: int
    workerHigherCount: int
    equalCount: int
    averageDifference: float

class DataMatchingFilters(BaseModel):
    roles: list[str]
    projects: list[str]
    settlementPeriods: list[str]
    productionLines: list[str]

class CompanySettlementDataResponse(BaseModel):
    id: int
    settlement_period: str  # 结算周期 (A列)
    department: str  # 部门 (B列)
    production_line: str  # 产线 (C列)
    project_id: str  # 项目ID (D列)
    role: str  # 角色 (E列)
    employee_name: str  # 姓名 (F列)
    settlement_quantity: float  # 结算量 (G列)
    upload_file_id: int
    created_at: datetime

    class Config:
        from_attributes = True

class CustomerSettlementCycleResponse(BaseModel):
    id: int
    project_id: str  # 项目ID (A列)
    production_line: str  # 产线 (B列)
    month: str  # 月份 (C列)
    data_type: str  # 数据类型: "生产" 或 "验收"
    upload_file_id: int
    created_at: datetime

    class Config:
        from_attributes = True