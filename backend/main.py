from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List, Optional
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from io import BytesIO
from sqlalchemy import func
import os
import uuid
from pydantic import BaseModel

from database import get_db
from models import User, SalaryRecord, Project, Department, SystemSettings, Role, EmployeeLevelRate, UploadedFile, CustomerTaskRecord, AcceptanceData, CompanySettlementData, CustomerSettlementCycle
from schemas import UserCreate, UserResponse, ProjectCreate, ProjectResponse, SalaryRecordResponse, DepartmentCreate, DepartmentResponse, SystemSettingsResponse, EmployeeLevelRateResponse, EmployeeLevelRateUpdate, UploadedFileResponse, CustomerTaskRecordResponse, FileUploadResponse, AcceptanceDataResponse, DataMatchingRequest, DataMatchingResponse, DataMatchingStatistics, DataMatchingFilters, CompanySettlementDataResponse, CustomerSettlementCycleResponse
from auth import authenticate_user, create_access_token, get_current_user, get_password_hash
from utils import parse_excel_data

app = FastAPI(title="工资量级结算平台", version="1.0.0")

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Vue前端地址
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

@app.post("/token")
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(status_code=400, detail="用户名或密码错误")
    access_token_expires = timedelta(minutes=30)
    access_token = create_access_token(data={"sub": user.username}, expires_delta=access_token_expires)
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/users", response_model=UserResponse)
async def create_user(user: UserCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="权限不足")
    
    db_user = User(
        username=user.username,
        hashed_password=get_password_hash(user.password),
        role=user.role,
        is_leader=user.is_leader
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@app.post("/upload-salary-data")
async def upload_salary_data(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 管理员和组长都可以上传数据
    if not (current_user.is_leader or current_user.role == Role.ADMIN):
        raise HTTPException(status_code=403, detail="只有管理员或组长可以上传数据")
    
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="请上传Excel文件")
    
    contents = await file.read()
    df_dict = pd.read_excel(BytesIO(contents), sheet_name=None)
    
    # 解析数据，传入数据库会话
    parsed_data, missing_projects_warnings = parse_excel_data(df_dict, db)
    
    # 保存到数据库
    for record in parsed_data:
        salary_record = SalaryRecord(**record)
        db.add(salary_record)
    
    db.commit()
    
    # 构建返回消息
    message = "数据上传成功"
    if missing_projects_warnings:
        message += f"，但发现 {len(missing_projects_warnings)} 个项目未配置积分单价，请联系管理员补充项目设置"
    
    return {
        "message": message,
        "records_count": len(parsed_data),
        "warnings": missing_projects_warnings,
        "pending_records": sum(1 for record in parsed_data if record.get('calculation_status') == 'pending')
    }

@app.get("/users/me")
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    return current_user

@app.get("/pending-records-status")
async def get_pending_records_status(
    period: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取待处理记录的状态"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以查看待处理记录")
    
    # 获取待处理记录
    pending_records = db.query(SalaryRecord).filter(
        SalaryRecord.period == period,
        SalaryRecord.calculation_status == 'pending'
    ).all()
    
    # 获取已完成记录
    completed_records = db.query(SalaryRecord).filter(
        SalaryRecord.period == period,
        SalaryRecord.calculation_status == 'completed'
    ).all()
    
    # 获取缺失的项目信息
    missing_projects = {}
    for record in pending_records:
        key = f"{record.period} - {record.project} - {record.role}"
        if key not in missing_projects:
            missing_projects[key] = {
                "period": record.period,
                "project": record.project,
                "role": record.role,
                "count": 0
            }
        missing_projects[key]["count"] += 1
    
    # 将SQLAlchemy对象转换为字典格式
    items = []
    for record in pending_records:
        items.append({
            "id": record.id,
            "period": record.period,
            "department": record.department,
            "project": record.project,
            "task_id": record.task_id,
            "role": record.role,
            "employee_name": record.employee_name,
            "employee_level": record.employee_level,
            "settlement_quantity": record.settlement_quantity,
            "unit_price": record.unit_price,
            "settlement_ratio": record.settlement_ratio,
            "final_points": record.final_points,
            "quality_deduction": record.quality_deduction,
            "training_days": record.training_days,
            "training_unit_price": record.training_unit_price,
            "training_score": record.training_score,
            "training_settlement": record.training_settlement,
            "additional_amount": record.additional_amount,
            "final_salary": record.final_salary,
            "calculation_status": record.calculation_status,
            "created_at": record.created_at.isoformat() if record.created_at else None
        })
    
    return {
        "items": items,  # 待处理记录列表
        "pending_records": len(pending_records),  # 待处理记录总数
        "completed_records": len(completed_records),  # 已完成记录数
        "missing_projects": list(missing_projects.values())  # 缺失项目信息
    }

@app.get("/salary-records", response_model=dict)
async def get_salary_records(
    period: Optional[str] = None,
    employee_name: Optional[str] = None,
    department: Optional[str] = None,
    page: int = 1,
    page_size: int = 10,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(SalaryRecord)
    
    # 应用筛选条件
    if period:
        query = query.filter(SalaryRecord.period == period)
    
    if employee_name:
        query = query.filter(SalaryRecord.employee_name.contains(employee_name))
    
    if department:
        query = query.filter(SalaryRecord.department == department)
    
    if current_user.is_leader and not current_user.role == Role.ADMIN:
        # 组长只能看到自己部门的数据
        if current_user.department_id:
            # 获取用户的部门名称
            user_department = db.query(Department).filter(Department.id == current_user.department_id).first()
            if user_department:
                query = query.filter(SalaryRecord.department == user_department.name)
    
    # 计算总数
    total = query.count()
    
    # 应用分页
    offset = (page - 1) * page_size
    records = query.offset(offset).limit(page_size).all()
    
    # 将SQLAlchemy模型转换为Pydantic模型
    salary_records = []
    for record in records:
        salary_records.append(SalaryRecordResponse(
            id=record.id,
            period=record.period,
            department=record.department,
            project=record.project,
            task_id=record.task_id,
            role=record.role,
            employee_name=record.employee_name,
            employee_level=record.employee_level,
            settlement_quantity=record.settlement_quantity,
            unit_price=record.unit_price,
            settlement_ratio=record.settlement_ratio,
            final_points=record.final_points or 0.0,  # 为None提供默认值
            quality_deduction=record.quality_deduction,
            training_days=record.training_days,
            training_unit_price=record.training_unit_price,
            training_score=record.training_score,
            training_settlement=record.training_settlement,
            additional_amount=record.additional_amount,
            final_salary=record.final_salary or 0.0,  # 为None提供默认值
            calculation_status=record.calculation_status,
            created_at=record.created_at
        ))
    
    return {
        "items": salary_records,
        "total": total,
        "page": page,
        "page_size": page_size
    }

@app.delete("/salary-records/{record_id}")
async def delete_salary_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除薪资记录（管理员功能）"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以删除薪资记录")
    
    # 查找记录
    record = db.query(SalaryRecord).filter(SalaryRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")
    
    # 删除记录
    db.delete(record)
    db.commit()
    
    return {"message": "薪资记录删除成功"}

@app.post("/salary-records/bulk-delete")
async def bulk_delete_salary_records(
    record_ids: List[int],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量删除薪资记录（管理员功能）"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以批量删除薪资记录")
    
    if not record_ids:
        raise HTTPException(status_code=400, detail="请提供要删除的记录ID列表")
    
    # 查找所有记录
    records = db.query(SalaryRecord).filter(SalaryRecord.id.in_(record_ids)).all()
    
    if len(records) != len(record_ids):
        raise HTTPException(status_code=404, detail="部分记录不存在")
    
    # 批量删除记录
    deleted_count = 0
    for record in records:
        db.delete(record)
        deleted_count += 1
    
    db.commit()
    
    return {
        "message": f"成功删除 {deleted_count} 条薪资记录",
        "deleted_count": deleted_count
    }

@app.post("/projects", response_model=ProjectResponse)
async def create_project(
    project: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以创建项目")
    
    db_project = Project(**project.dict())
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    return db_project

@app.get("/projects", response_model=List[ProjectResponse])
async def get_projects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(Project).all()

@app.post("/projects/import")
async def import_projects(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """从Excel文件导入项目数据"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以导入项目")
    
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="请上传Excel文件")
    
    try:
        contents = await file.read()
        df = pd.read_excel(BytesIO(contents))
        
        # 验证必需的列
        required_columns = ['A', 'B', 'C', 'D', 'E', 'F', 'H', 'J']
        missing_columns = []
        for col in required_columns:
            if col not in df.columns:
                missing_columns.append(col)
        
        if missing_columns:
            raise HTTPException(status_code=400, detail=f"Excel文件缺少必需的列: {', '.join(missing_columns)}")
        
        # G列（作业项等级）是可选的，给出提示
        if 'G' not in df.columns:
            print("警告: Excel文件缺少G列（作业项等级），将使用默认值")
        
        imported_count = 0
        errors = []
        
        # 逐行处理数据
        for index, row in df.iterrows():
            try:
                # 跳过空行
                if pd.isna(row['A']) or pd.isna(row['B']) or pd.isna(row['C']):
                    continue
                
                # 提取数据
                period = str(row['A']).strip()  # A列：周期
                first_level_project = str(row['B']).strip()  # B列：一级项目
                work_item_name = str(row['C']).strip()  # C列：作业项名称
                client = str(row['D']).strip() if not pd.isna(row['D']) else ''  # D列：甲方
                role = str(row['E']).strip() if not pd.isna(row['E']) else '制作'  # E列：类型（角色）
                settlement_type = str(row['F']).strip() if not pd.isna(row['F']) else '点'  # F列：结算类型
                work_item_level = str(row['G']).strip() if 'G' in df.columns and not pd.isna(row['G']) else None  # G列：作业项等级
                efficiency_standard = float(row['H']) if not pd.isna(row['H']) else 0  # H列：标效
                unit_price = float(row['J']) if not pd.isna(row['J']) else 0  # J列：积分
                
                # 验证结算类型
                valid_settlement_types = ['点', '线', '框', '帧', '3D框', '2D框']
                if settlement_type not in valid_settlement_types:
                    errors.append(f"第{index + 2}行: 结算类型'{settlement_type}'无效，必须是: {', '.join(valid_settlement_types)}")
                    continue
                
                # 验证角色
                valid_roles = ['质检', '制作']
                if role not in valid_roles:
                    role = '制作'  # 默认为制作
                
                # 检查是否已存在相同的项目
                existing_project = db.query(Project).filter(
                    Project.period == period,
                    Project.first_level_project == first_level_project,
                    Project.work_item_name == work_item_name,
                    Project.role == role
                ).first()
                
                if existing_project:
                    # 更新现有项目
                    existing_project.client = client
                    existing_project.settlement_type = settlement_type
                    existing_project.work_item_level = work_item_level
                    existing_project.efficiency_standard = efficiency_standard
                    existing_project.unit_price = unit_price
                else:
                    # 创建新项目
                    new_project = Project(
                        period=period,
                        first_level_project=first_level_project,
                        work_item_name=work_item_name,
                        work_item_level=work_item_level,
                        client=client,
                        role=role,
                        settlement_type=settlement_type,
                        efficiency_standard=efficiency_standard,
                        unit_price=unit_price
                    )
                    db.add(new_project)
                
                imported_count += 1
                
            except Exception as e:
                errors.append(f"第{index + 2}行: {str(e)}")
        
        db.commit()
        
        return {
            "message": f"成功导入 {imported_count} 个项目",
            "imported_count": imported_count,
            "errors": errors[:10]  # 最多返回10个错误
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"导入失败: {str(e)}")

@app.put("/projects/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: int,
    project: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新项目"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以更新项目")
    
    db_project = db.query(Project).filter(Project.id == project_id).first()
    if not db_project:
        raise HTTPException(status_code=404, detail="项目不存在")
    
    # 更新项目字段
    for key, value in project.dict().items():
        setattr(db_project, key, value)
    
    db.commit()
    db.refresh(db_project)
    return db_project

@app.delete("/projects/batch")
async def batch_delete_projects(
    project_ids: List[int],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量删除项目"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以删除项目")

    if not project_ids:
        raise HTTPException(status_code=400, detail="请提供要删除的项目ID列表")

    # 查找要删除的项目
    projects_to_delete = db.query(Project).filter(Project.id.in_(project_ids)).all()

    if not projects_to_delete:
        raise HTTPException(status_code=404, detail="未找到要删除的项目")

    # 获取删除的项目名称用于返回信息
    deleted_projects = [f"{p.first_level_project}-{p.work_item_name}" for p in projects_to_delete]

    # 批量删除
    for project in projects_to_delete:
        db.delete(project)

    db.commit()

    return {
        "message": f"成功删除 {len(projects_to_delete)} 个项目",
        "deleted_count": len(projects_to_delete),
        "deleted_projects": deleted_projects
    }

@app.delete("/projects/{project_id}")
async def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除项目"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以删除项目")

    db_project = db.query(Project).filter(Project.id == project_id).first()
    if not db_project:
        raise HTTPException(status_code=404, detail="项目不存在")

    db.delete(db_project)
    db.commit()

    return {"message": "项目删除成功"}

@app.get("/final-summary")
async def get_final_summary(
    period: str,
    departments: str = "",
    format: str = "excel",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取最终汇总表（结算周期、姓名、部门、总积分、人员等级、最终价格）"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以查看汇总表")
    
    # 获取薪资记录
    query = db.query(SalaryRecord).filter(SalaryRecord.period == period)
    
    if departments:
        dept_list = departments.split(",")
        query = query.filter(SalaryRecord.department.in_(dept_list))
    
    records = query.all()
    
    if not records:
        raise HTTPException(status_code=404, detail="没有找到数据")
    
    # 获取员工等级信息（从薪资记录中获取）
    employee_levels = {}
    for record in records:
        if record.employee_name not in employee_levels:
            employee_levels[record.employee_name] = record.employee_level or 'P1'
    
    # 获取等级单价信息
    level_rates = {}
    rates = db.query(EmployeeLevelRate).all()
    for rate in rates:
        level_rates[rate.level] = rate.rate
    
    # 按员工汇总数据
    summary = {}
    for record in records:
        key = f"{record.department}_{record.employee_name}"
        if key not in summary:
            # 获取员工等级，如果为None则使用默认值
            employee_level = employee_levels.get(record.employee_name, 'P1')  # 默认为P1
            if employee_level is None:
                employee_level = 'P1'  # 如果等级为None，使用P1作为默认值
            # 获取等级单价
            level_rate = level_rates.get(employee_level, 1.0)  # 默认为1.0
            
            summary[key] = {
                "period": record.period,
                "employee_name": record.employee_name,
                "department": record.department,
                "total_points": 0,
                "employee_level": employee_level,
                "level_rate": level_rate,
                "final_price": 0
            }
        
        # 累加总积分
        summary[key]["total_points"] += record.final_points
    
    # 计算最终价格（总积分 × 等级单价）
    for key, data in summary.items():
        summary[key]["final_price"] = data["total_points"] * data["level_rate"]
    
    summary_data = list(summary.values())
    
    if format == "excel":
        # 创建Excel文件
        wb = Workbook()
        ws = wb.active
        ws.title = f"最终汇总_{period}"
        
        # 设置标题
        ws.merge_cells('A1:F1')
        ws['A1'] = f"最终汇总表 - {period}"
        ws['A1'].font = Font(size=16, bold=True)
        ws['A1'].alignment = Alignment(horizontal='center')
        
        # 设置表头 - 按照要求的格式
        headers = ['结算周期', '姓名', '部门', '总积分', '人员等级', '最终价格']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=2, column=col, value=header)
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="CCCCCC", end_color="CCCCCC", fill_type="solid")
            cell.alignment = Alignment(horizontal='center')
        
        # 填充数据
        for idx, data in enumerate(summary_data, 1):
            row = idx + 2
            ws.cell(row=row, column=1, value=data['period'])
            ws.cell(row=row, column=2, value=data['employee_name'])
            ws.cell(row=row, column=3, value=data['department'])
            ws.cell(row=row, column=4, value=data['total_points'])
            ws.cell(row=row, column=5, value=data['employee_level'])
            ws.cell(row=row, column=6, value=data['final_price'])
        
        # 设置列宽
        for col in range(1, 7):
            ws.column_dimensions[chr(64 + col)].width = 15
        
        # 创建内存文件
        excel_file = BytesIO()
        wb.save(excel_file)
        excel_file.seek(0)
        
        # 返回文件 - 使用安全的文件名
        safe_period = period.replace('年', '_').replace('月', '_month_').replace('日', '_day_')
        return StreamingResponse(
            excel_file,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=final_summary_{safe_period}.xlsx"}
        )
    else:
        # CSV格式
        output = []
        output.append(f"最终汇总表 - {period}")
        output.append("结算周期,姓名,部门,总积分,人员等级,最终价格")
        
        for data in summary_data:
            output.append(f"{data['period']},{data['employee_name']},{data['department']},{data['total_points']},{data['employee_level']},{data['final_price']}")
        
        csv_content = "\n".join(output)
        
        # 返回文件 - 使用安全的文件名
        safe_period = period.replace('年', '_').replace('月', '_month_').replace('日', '_day_')
        return StreamingResponse(
            BytesIO(csv_content.encode('utf-8-sig')),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=final_summary_{safe_period}.csv"}
        )

@app.get("/final-summary/preview")
async def preview_final_summary(
    period: str,
    departments: str = "",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """预览最终汇总数据"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以预览汇总数据")
    
    # 获取薪资记录
    query = db.query(SalaryRecord).filter(SalaryRecord.period == period)
    
    if departments:
        dept_list = departments.split(",")
        query = query.filter(SalaryRecord.department.in_(dept_list))
    
    records = query.all()
    
    if not records:
        return []
    
    # 获取员工等级信息（从薪资记录中获取）
    employee_levels = {}
    for record in records:
        if record.employee_name not in employee_levels:
            employee_levels[record.employee_name] = record.employee_level or 'P1'
    
    # 获取等级单价信息
    level_rates = {}
    rates = db.query(EmployeeLevelRate).all()
    for rate in rates:
        level_rates[rate.level] = rate.rate
    
    # 按员工汇总数据
    summary = {}
    for record in records:
        key = f"{record.department}_{record.employee_name}"
        if key not in summary:
            # 获取员工等级，如果为None则使用默认值
            employee_level = employee_levels.get(record.employee_name, 'P1')  # 默认为P1
            if employee_level is None:
                employee_level = 'P1'  # 如果等级为None，使用P1作为默认值
            # 获取等级单价
            level_rate = level_rates.get(employee_level, 1.0)  # 默认为1.0
            
            summary[key] = {
                "period": record.period,
                "employee_name": record.employee_name,
                "department": record.department,
                "total_points": 0,
                "employee_level": employee_level,
                "level_rate": level_rate,
                "final_price": 0
            }
        
        # 累加总积分
        summary[key]["total_points"] += record.final_points
    
    # 计算最终价格（总积分 × 等级单价）
    for key, data in summary.items():
        summary[key]["final_price"] = data["total_points"] * data["level_rate"]
    
    return list(summary.values())

@app.get("/download-summary")
async def download_summary(
    period: str,
    departments: str = "",
    format: str = "excel",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """下载汇总表"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以下载汇总表")
    
    # 获取数据
    query = db.query(SalaryRecord).filter(SalaryRecord.period == period)
    
    if departments:
        dept_list = departments.split(",")
        query = query.filter(SalaryRecord.department.in_(dept_list))
    
    records = query.all()
    
    if not records:
        raise HTTPException(status_code=404, detail="没有找到数据")
    
    # 按员工汇总数据
    summary = {}
    for record in records:
        key = f"{record.department}_{record.employee_name}"
        if key not in summary:
            summary[key] = {
                "department": record.department,
                "employee_name": record.employee_name,
                "project_count": 0,
                "total_points": 0,
                "training_settlement": 0,
                "additional_amount": 0,
                "final_salary": 0
            }
        
        summary[key]["project_count"] += 1
        summary[key]["total_points"] += record.final_points
        summary[key]["training_settlement"] += record.training_settlement
        summary[key]["additional_amount"] += record.additional_amount
        summary[key]["final_salary"] += record.final_salary
    
    summary_data = list(summary.values())
    
    if format == "excel":
        # 创建Excel文件
        wb = Workbook()
        ws = wb.active
        ws.title = f"薪资汇总_{period}"
        
        # 设置标题
        ws.merge_cells('A1:H1')
        ws['A1'] = f"薪资汇总表 - {period}"
        ws['A1'].font = Font(size=16, bold=True)
        ws['A1'].alignment = Alignment(horizontal='center')
        
        # 设置表头
        headers = ['序号', '部门', '员工姓名', '项目数量', '总积分', '培训结算', '附加金额', '最终薪资']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=2, column=col, value=header)
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="CCCCCC", end_color="CCCCCC", fill_type="solid")
            cell.alignment = Alignment(horizontal='center')
        
        # 填充数据
        for idx, data in enumerate(summary_data, 1):
            row = idx + 2
            ws.cell(row=row, column=1, value=idx)
            ws.cell(row=row, column=2, value=data['department'])
            ws.cell(row=row, column=3, value=data['employee_name'])
            ws.cell(row=row, column=4, value=data['project_count'])
            ws.cell(row=row, column=5, value=data['total_points'])
            ws.cell(row=row, column=6, value=data['training_settlement'])
            ws.cell(row=row, column=7, value=data['additional_amount'])
            ws.cell(row=row, column=8, value=data['final_salary'])
        
        # 设置列宽
        for col in range(1, 9):
            ws.column_dimensions[chr(64 + col)].width = 15
        
        # 创建内存文件
        excel_file = BytesIO()
        wb.save(excel_file)
        excel_file.seek(0)
        
        # 返回文件 - 使用安全的文件名（移除中文字符）
        safe_period = period.replace('年', '_').replace('月', '_month_').replace('日', '_day_')
        return StreamingResponse(
            excel_file,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=salary_summary_{safe_period}.xlsx"}
        )
    else:
        # CSV格式
        output = []
        output.append(f"薪资汇总表 - {period}")
        output.append("序号,部门,员工姓名,项目数量,总积分,培训结算,附加金额,最终薪资")
        
        for idx, data in enumerate(summary_data, 1):
            output.append(f"{idx},{data['department']},{data['employee_name']},{data['project_count']},{data['total_points']},{data['training_settlement']},{data['additional_amount']},{data['final_salary']}")
        
        csv_content = "\n".join(output)
        
        # 返回文件 - 使用安全的文件名（移除中文字符）
        safe_period = period.replace('年', '_').replace('月', '_month_').replace('日', '_day_')
        return StreamingResponse(
            BytesIO(csv_content.encode('utf-8-sig')),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=salary_summary_{safe_period}.csv"}
        )

@app.post("/recalculate-pending-records")
async def recalculate_pending_records(
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """重新计算待处理的薪资记录（管理员功能）"""
    period = data.get("period")
    if not period:
        raise HTTPException(status_code=400, detail="请提供结算周期")
    
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以重新计算薪资")
    
    # 获取所有待处理的记录
    pending_records = db.query(SalaryRecord).filter(
        SalaryRecord.period == period,
        SalaryRecord.calculation_status == 'pending'
    ).all()
    
    recalculated_count = 0
    
    for record in pending_records:
        # 重新查询项目信息
        project_info = db.query(Project).filter(
            Project.period == record.period,
            Project.work_item_name == record.project,
            Project.role == record.role
        ).first()
        
        if project_info and project_info.unit_price is not None:
            # 重新计算
            record.unit_price = project_info.unit_price
            record.final_points = record.settlement_quantity * project_info.unit_price
            record.calculation_status = 'completed'
            
            # 重新计算最终薪资
            base_salary = record.final_points * 1.0
            record.final_salary = base_salary + record.training_settlement + record.additional_amount
            
            recalculated_count += 1
        # 如果没有找到项目配置，保持pending状态，不进行处理
    
    db.commit()
    
    return {
        "message": f"重新计算完成，共处理 {recalculated_count} 条记录",
        "recalculated_records": recalculated_count  # 与前端保持一致
    }

@app.get("/users", response_model=List[UserResponse])
async def get_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取用户列表（仅管理员）"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以查看用户列表")
    
    users = db.query(User).all()
    return users

@app.put("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    user_update: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新用户信息（仅管理员）"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以更新用户信息")
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    # 更新用户信息
    for key, value in user_update.items():
        if key == "password" and value:
            user.hashed_password = get_password_hash(value)
        elif key in ["username", "role", "is_leader", "department_id"]:
            setattr(user, key, value)
    
    db.commit()
    db.refresh(user)
    return user

@app.delete("/users/{user_id}")
async def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除用户（仅管理员）"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以删除用户")
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    # 不能删除自己
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="不能删除当前登录用户")
    
    db.delete(user)
    db.commit()
    return {"message": "用户删除成功"}

@app.get("/settings/training-price", response_model=SystemSettingsResponse)
async def get_training_price(
    current_user: User = Depends(get_current_user)
):
    """获取培训单价设置"""
    db = next(get_db())
    try:
        settings = db.query(SystemSettings).first()
        if not settings:
            # 如果没有设置，创建默认设置
            settings = SystemSettings(training_unit_price=100.0)
            db.add(settings)
            db.commit()
            db.refresh(settings)
        return settings
    finally:
        db.close()

@app.put("/settings/training-price")
async def update_training_price(
    price: float,
    current_user: User = Depends(get_current_user)
):
    """更新培训单价设置（仅管理员）"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以修改培训单价")
    
    db = next(get_db())
    try:
        settings = db.query(SystemSettings).first()
        if not settings:
            settings = SystemSettings(training_unit_price=price)
            db.add(settings)
        else:
            settings.training_unit_price = price
        
        db.commit()
        db.refresh(settings)
        return {"message": "培训单价更新成功", "training_unit_price": settings.training_unit_price}
    finally:
        db.close()

@app.get("/export-history")
async def get_export_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取导出历史（仅管理员）"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以查看导出历史")
    
    # 模拟导出历史数据
    return [
        {
            "period": "2024-01",
            "export_time": "2024-02-01 10:30:00",
            "file_size": "2.3MB",
            "status": "成功",
            "file_path": "salary_summary_2024-01.xlsx"
        },
        {
            "period": "2023-12",
            "export_time": "2024-01-01 09:15:00",
            "file_size": "2.1MB",
            "status": "成功",
            "file_path": "salary_summary_2023-12.xlsx"
        }
    ]

@app.get("/download/{file_path:path}")
async def download_file(
    file_path: str,
    current_user: User = Depends(get_current_user)
):
    """下载文件（仅管理员）"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以下载文件")
    
    # 这里应该实现实际的文件下载逻辑
    # 暂时返回404，因为文件不存在
    raise HTTPException(status_code=404, detail="文件不存在")

@app.get("/salary-records/periods")
async def get_periods(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    periods = db.query(SalaryRecord.period).distinct().order_by(SalaryRecord.period.desc()).all()
    return [p[0] for p in periods]

@app.get("/departments", response_model=List[DepartmentResponse])
async def get_departments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取部门列表"""
    departments = db.query(Department).all()
    return departments

@app.post("/departments", response_model=DepartmentResponse)
async def create_department(
    department: DepartmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """创建部门（仅管理员）"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以创建部门")
    
    # 检查部门名称是否已存在
    existing_dept = db.query(Department).filter(Department.name == department.name).first()
    if existing_dept:
        raise HTTPException(status_code=400, detail="部门名称已存在")
    
    db_department = Department(**department.dict())
    db.add(db_department)
    db.commit()
    db.refresh(db_department)
    return db_department

@app.delete("/departments/{department_id}")
async def delete_department(
    department_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除部门（仅管理员）"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以删除部门")
    
    department = db.query(Department).filter(Department.id == department_id).first()
    if not department:
        raise HTTPException(status_code=404, detail="部门不存在")
    
    # 检查是否有用户属于该部门
    user_count = db.query(User).filter(User.department_id == department_id).count()
    if user_count > 0:
        raise HTTPException(status_code=400, detail="该部门下还有用户，无法删除")
    
    db.delete(department)
    db.commit()
    return {"message": "部门删除成功"}

@app.get("/salary-records/preview")
async def preview_salary_records(
    period: str,
    departments: str = "",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以预览汇总数据")
    
    query = db.query(SalaryRecord).filter(SalaryRecord.period == period)
    
    if departments:
        dept_list = departments.split(",")
        query = query.filter(SalaryRecord.department.in_(dept_list))
    
    records = query.all()
    
    # 按部门、项目、员工分组，显示详细数据
    detailed_data = []
    for record in records:
        detailed_data.append({
            "department": record.department,
            "project": record.project,
            "employee_name": record.employee_name,
            "task_id": record.task_id,
            "role": record.role,
            "settlement_quantity": record.settlement_quantity,
            "settlement_ratio": record.settlement_ratio,
            "final_points": record.final_points,
            "quality_deduction": record.quality_deduction,
            "training_days": record.training_days,
            "training_settlement": record.training_settlement,
            "additional_amount": record.additional_amount,
            "final_salary": record.final_salary
        })
    
    return detailed_data

@app.get("/dashboard/stats")
async def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取仪表盘统计数据"""
    try:
        # 获取当前月份
        current_month = datetime.now().strftime("%Y-%m")
        
        # 总员工数（去重统计）
        total_employees = db.query(SalaryRecord.employee_name).distinct().count()
        
        # 本月记录数
        monthly_records = db.query(SalaryRecord).filter(SalaryRecord.period == current_month).count()
        
        # 本月薪资总额
        monthly_salary_result = db.query(func.sum(SalaryRecord.final_salary)).filter(
            SalaryRecord.period == current_month
        ).first()
        monthly_salary = monthly_salary_result[0] if monthly_salary_result[0] else 0
        
        # 平均积分
        avg_points_result = db.query(func.avg(SalaryRecord.final_points)).first()
        avg_points = round(avg_points_result[0], 2) if avg_points_result[0] else 0
        
        # 最近薪资记录（最近4条）
        recent_records_query = db.query(SalaryRecord).order_by(SalaryRecord.id.desc()).limit(4)
        recent_records = recent_records_query.all()
        
        # 部门统计
        dept_stats = db.query(
            SalaryRecord.department,
            func.count(SalaryRecord.id).label('count'),
            func.sum(SalaryRecord.final_salary).label('total_salary')
        ).group_by(SalaryRecord.department).all()
        
        department_stats = []
        max_salary = max([stat.total_salary or 0 for stat in dept_stats]) if dept_stats else 1
        
        for stat in dept_stats:
            percentage = round((stat.total_salary or 0) / max_salary * 100, 2) if max_salary > 0 else 0
            
            # 根据百分比设置状态
            if percentage >= 80:
                status = 'success'
            elif percentage >= 60:
                status = 'warning'
            else:
                status = 'exception'
            
            department_stats.append({
                'name': stat.department,
                'count': stat.count,
                'percentage': percentage,
                'status': status
            })
        
        return {
            'totalEmployees': total_employees,
            'monthlyRecords': monthly_records,
            'monthlySalary': f'{monthly_salary:,.2f}',
            'avgPoints': avg_points,
            'recentRecords': [
                {
                    'employee_name': record.employee_name,
                    'project': record.project,
                    'final_points': record.final_points,
                    'final_salary': record.final_salary
                } for record in recent_records
            ],
            'departmentStats': department_stats
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取统计数据失败: {str(e)}")

@app.get("/employee-level-rates", response_model=List[EmployeeLevelRateResponse])
async def get_employee_level_rates(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取人员等级积分单价列表（仅管理员）"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以查看人员等级单价")
    
    rates = db.query(EmployeeLevelRate).order_by(EmployeeLevelRate.level).all()
    return rates

@app.put("/employee-level-rates/{level}", response_model=EmployeeLevelRateResponse)
async def update_employee_level_rate(
    level: str,
    rate_update: EmployeeLevelRateUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新人员等级积分单价（仅管理员）"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以修改人员等级单价")
    
    rate = db.query(EmployeeLevelRate).filter(EmployeeLevelRate.level == level).first()
    if not rate:
        raise HTTPException(status_code=404, detail=f"等级 {level} 不存在")
    
    rate.rate = rate_update.rate
    db.commit()
    db.refresh(rate)
    return rate

@app.post("/employee-level-rates/init")
async def init_employee_level_rates(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """初始化人员等级积分单价（仅管理员）"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以初始化人员等级单价")
    
    # 检查是否已存在数据
    existing_count = db.query(EmployeeLevelRate).count()
    if existing_count > 0:
        return {"message": "人员等级单价已存在，无需初始化"}
    
    # 默认等级单价
    default_rates = {
        'P1': 1.0,   # P1等级：1积分 = 1元人民币
        'P2': 1.3,   # P2等级：1积分 = 1.3元人民币
        'P3': 1.6,   # P3等级：1积分 = 1.6元人民币
        'P4': 1.9,   # P4等级：1积分 = 1.9元人民币
        'P5': 2.2,   # P5等级：1积分 = 2.2元人民币
        'P6': 2.6    # P6等级：1积分 = 2.6元人民币
    }
    
    # 创建默认记录
    for level, rate in default_rates.items():
        db_rate = EmployeeLevelRate(level=level, rate=rate)
        db.add(db_rate)
    
    db.commit()
    return {"message": "人员等级单价初始化成功"}

# 客户数据上传和解析相关API
@app.post("/upload-customer-data", response_model=FileUploadResponse)
async def upload_customer_data(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """上传并解析客户数据Excel文件"""
    if current_user.role not in [Role.ADMIN, Role.LEADER]:
        raise HTTPException(status_code=403, detail="只有管理员或负责人可以上传数据")

    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="只支持Excel文件格式")

    try:
        # 创建上传目录
        upload_dir = "uploads"
        if not os.path.exists(upload_dir):
            os.makedirs(upload_dir)

        # 生成唯一文件名
        file_extension = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join(upload_dir, unique_filename)

        # 保存文件
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)

        # 创建文件记录
        uploaded_file = UploadedFile(
            filename=unique_filename,
            original_filename=file.filename,
            file_path=file_path,
            file_size=len(content),
            uploader_id=current_user.id
        )
        db.add(uploaded_file)
        db.commit()
        db.refresh(uploaded_file)

        # 解析Excel文件
        try:
            print(f"Reading Excel file: {file_path}")
            df = pd.read_excel(file_path, sheet_name=0, engine='openpyxl')
            print(f"Excel columns found: {list(df.columns)}")
            print(f"Excel shape: {df.shape}")

            # 检查必要的列
            required_columns = ['任务编码', '项目ID', '产线名称', '样本数', '角色名称']
            missing_columns = [col for col in required_columns if col not in df.columns]
            print(f"Missing columns: {missing_columns}")
            if missing_columns:
                raise HTTPException(status_code=400, detail=f"Excel文件缺少必要的列: {missing_columns}")

            # 处理数据
            record_count = 0
            print(f"Processing {len(df)} rows...")
            for index, row in df.iterrows():
                if index % 1000 == 0:  # 每处理1000行打印一次进度
                    print(f"Processing row {index + 1}/{len(df)}")

                if pd.isna(row['任务编码']) or pd.isna(row['项目ID']):
                    continue  # 跳过空行

                # 辅助函数：安全转换整数值
                def safe_int(value, default=0):
                    if pd.isna(value) or value == '' or value == '-':
                        return default
                    try:
                        return int(float(value))  # 先转为float再转为int，处理小数形式的数字
                    except (ValueError, TypeError):
                        return default

                # 辅助函数：安全转换浮点数值
                def safe_float(value, default=0.0):
                    if pd.isna(value) or value == '' or value == '-':
                        return default
                    try:
                        return float(value)
                    except (ValueError, TypeError):
                        return default

                # 辅助函数：安全转换字符串
                def safe_str(value, default=''):
                    if pd.isna(value) or value == '' or value == '-':
                        return default
                    return str(value)

                # 创建任务记录
                task_record = CustomerTaskRecord(
                    task_code=safe_str(row['任务编码']),
                    project_id=safe_str(row['项目ID']),
                    production_line=safe_str(row['产线名称']),
                    sample_count=safe_int(row['样本数']),
                    role_name=safe_str(row['角色名称']),
                    invalid_sample_count=safe_int(row.get('无效样本数', 0)),
                    no_object_sample_count=safe_int(row.get('无对象样本数', 0)),
                    point_elements=safe_int(row.get('点要素数', 0)),
                    line_elements=safe_int(row.get('线要素数', 0)),
                    line_length=safe_float(row.get('线长度', 0)),
                    box_elements=safe_int(row.get('框要素数', 0)),
                    face_elements=safe_int(row.get('面要素数', 0)),
                    relation_elements=safe_int(row.get('关系要素数', 0)),
                    global_attribute_elements=safe_int(row.get('全图属性要素数', 0)),
                    classification_attribute_elements=safe_int(row.get('分类属性要素数', 0)),
                    rotation_rectangle_count=safe_int(row.get('旋转矩形要素数', 0)),
                    box_3d_count=safe_int(row.get('3D框要素数', 0)),
                    line_3d_shape_points=safe_int(row.get('3D线形状点个数', 0)),
                    line_3d_elements=safe_int(row.get('3D线要素', 0)),
                    line_3d_length=safe_float(row.get('3D线长度', 0)),
                    polygon_3d_shape_points=safe_int(row.get('3D多边形形状点个数', 0)),
                    polygon_3d_elements=safe_int(row.get('3D多边形要素', 0)),
                    polygon_3d_perimeter=safe_float(row.get('3D多变形周长', 0)),
                    work_hours=safe_float(row.get('作业工时', 0)),
                    qc_hours=safe_float(row.get('质检工时', 0)),
                    worker=safe_str(row.get('作业员', '')),
                    acceptance_pass_count=safe_int(row.get('验收通过次数', 0)),
                    upload_file_id=uploaded_file.id
                )
                db.add(task_record)
                record_count += 1

            # 更新文件记录
            uploaded_file.processed = True
            uploaded_file.processed_time = datetime.now()
            uploaded_file.record_count = record_count
            db.commit()

            return FileUploadResponse(
                success=True,
                message=f"成功上传并解析 {record_count} 条记录",
                file_id=uploaded_file.id,
                records_count=record_count,
                original_filename=uploaded_file.original_filename
            )

        except Exception as e:
            # 如果解析失败，删除已上传的文件
            if os.path.exists(file_path):
                os.remove(file_path)
            db.delete(uploaded_file)
            db.commit()
            import traceback
            error_detail = f"Excel文件解析失败: {str(e)}\n{traceback.format_exc()}"
            print(f"Upload error: {error_detail}")  # 添加控制台日志
            raise HTTPException(status_code=400, detail=error_detail)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"文件上传失败: {str(e)}")

@app.get("/uploaded-files", response_model=List[UploadedFileResponse])
async def get_uploaded_files(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取已上传文件列表"""
    if current_user.role not in [Role.ADMIN, Role.LEADER]:
        raise HTTPException(status_code=403, detail="权限不足")

    files = db.query(UploadedFile).order_by(UploadedFile.upload_time.desc()).all()
    return files

@app.get("/customer-task-records")
async def get_customer_task_records(
    file_id: Optional[int] = None,
    task_code: Optional[str] = None,
    project_id: Optional[str] = None,
    production_line: Optional[str] = None,
    worker: Optional[str] = None,
    acceptance_status: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取客户任务记录"""
    if current_user.role not in [Role.ADMIN, Role.LEADER]:
        raise HTTPException(status_code=403, detail="权限不足")

    query = db.query(CustomerTaskRecord)

    if file_id:
        query = query.filter(CustomerTaskRecord.upload_file_id == file_id)
    if task_code:
        query = query.filter(CustomerTaskRecord.task_code.contains(task_code))
    if project_id:
        query = query.filter(CustomerTaskRecord.project_id == project_id)
    if production_line:
        query = query.filter(CustomerTaskRecord.production_line == production_line)  # 精确匹配
    if worker:
        query = query.filter(CustomerTaskRecord.worker == worker)  # 精确匹配
    if acceptance_status:
        if acceptance_status == "passed":
            query = query.filter(CustomerTaskRecord.acceptance_pass_count >= 1)
        elif acceptance_status == "failed":
            query = query.filter(CustomerTaskRecord.acceptance_pass_count < 1)

    # 获取总数
    total = query.count()

    # 获取分页数据
    records = query.order_by(CustomerTaskRecord.created_at.desc()).offset(skip).limit(limit).all()

    # 转换为响应格式
    records_data = []
    for record in records:
        record_dict = {
            "id": record.id,
            "task_code": record.task_code,
            "project_id": record.project_id,
            "production_line": record.production_line,
            "sample_count": record.sample_count,
            "role_name": record.role_name,
            "invalid_sample_count": record.invalid_sample_count,
            "no_object_sample_count": record.no_object_sample_count,
            "point_elements": record.point_elements,
            "line_elements": record.line_elements,
            "line_length": record.line_length,
            "box_elements": record.box_elements,
            "face_elements": record.face_elements,
            "relation_elements": record.relation_elements,
            "global_attribute_elements": record.global_attribute_elements,
            "classification_attribute_elements": record.classification_attribute_elements,
            "rotation_rectangle_count": record.rotation_rectangle_count,
            "box_3d_count": record.box_3d_count,
            "line_3d_shape_points": record.line_3d_shape_points,
            "line_3d_elements": record.line_3d_elements,
            "line_3d_length": record.line_3d_length,
            "polygon_3d_shape_points": record.polygon_3d_shape_points,
            "polygon_3d_elements": record.polygon_3d_elements,
            "polygon_3d_perimeter": record.polygon_3d_perimeter,
            "work_hours": record.work_hours,
            "qc_hours": record.qc_hours,
            "worker": record.worker,
            "acceptance_pass_count": record.acceptance_pass_count,
            "upload_file_id": record.upload_file_id,
            "created_at": record.created_at.isoformat() if record.created_at else None
        }
        records_data.append(record_dict)

    return {
        "records": records_data,
        "total": total,
        "skip": skip,
        "limit": limit
    }

@app.get("/production-lines")
async def get_production_lines(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取所有唯一的产线名称列表"""
    if current_user.role not in [Role.ADMIN, Role.LEADER]:
        raise HTTPException(status_code=403, detail="权限不足")

    # 获取所有唯一的产线名称
    production_lines = db.query(CustomerTaskRecord.production_line).distinct().all()

    # 提取并清理产线名称
    unique_lines = []
    for line in production_lines:
        if line[0] and line[0].strip():  # 确保不为空且不只是空白字符
            unique_lines.append(line[0].strip())

    # 排序
    unique_lines.sort()

    return {"production_lines": unique_lines}

@app.get("/workers")
async def get_workers(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取所有唯一的作业员列表"""
    if current_user.role not in [Role.ADMIN, Role.LEADER]:
        raise HTTPException(status_code=403, detail="权限不足")

    # 获取所有唯一的作业员名称
    workers = db.query(CustomerTaskRecord.worker).distinct().all()

    # 提取并清理作业员名称
    unique_workers = []
    for worker in workers:
        if worker[0] and worker[0].strip():  # 确保不为空且不只是空白字符
            unique_workers.append(worker[0].strip())

    # 排序
    unique_workers.sort()

    return {"workers": unique_workers}

@app.get("/customer-task-records/stats")
async def get_customer_task_stats(
    file_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取客户任务统计数据"""
    if current_user.role not in [Role.ADMIN, Role.LEADER]:
        raise HTTPException(status_code=403, detail="权限不足")

    query = db.query(CustomerTaskRecord)
    if file_id:
        query = query.filter(CustomerTaskRecord.upload_file_id == file_id)

    # 基本统计
    total_records = query.count()
    total_samples = query.with_entities(func.sum(CustomerTaskRecord.sample_count)).scalar() or 0
    total_work_hours = query.with_entities(func.sum(CustomerTaskRecord.work_hours)).scalar() or 0
    total_qc_hours = query.with_entities(func.sum(CustomerTaskRecord.qc_hours)).scalar() or 0

    # 验收状态统计
    passed_count = query.filter(CustomerTaskRecord.acceptance_pass_count >= 1).count()
    failed_count = total_records - passed_count
    pass_rate = (passed_count / total_records * 100) if total_records > 0 else 0

    # 按产线分组统计
    production_line_stats = db.query(
        CustomerTaskRecord.production_line,
        func.count(CustomerTaskRecord.id).label('record_count'),
        func.sum(CustomerTaskRecord.sample_count).label('total_samples'),
        func.sum(CustomerTaskRecord.work_hours).label('total_hours')
    ).filter(
        CustomerTaskRecord.upload_file_id == file_id if file_id else True
    ).group_by(CustomerTaskRecord.production_line).all()

    # 按角色分组统计
    role_stats = db.query(
        CustomerTaskRecord.role_name,
        func.count(CustomerTaskRecord.id).label('record_count'),
        func.sum(CustomerTaskRecord.sample_count).label('total_samples')
    ).filter(
        CustomerTaskRecord.upload_file_id == file_id if file_id else True
    ).group_by(CustomerTaskRecord.role_name).all()

    return {
        "total_records": total_records,
        "total_samples": total_samples,
        "total_work_hours": total_work_hours,
        "total_qc_hours": total_qc_hours,
        "passed_count": passed_count,
        "failed_count": failed_count,
        "pass_rate": round(pass_rate, 2),
        "production_line_stats": [
            {
                "production_line": stat.production_line,
                "record_count": stat.record_count,
                "total_samples": stat.total_samples or 0,
                "total_hours": stat.total_hours or 0
            } for stat in production_line_stats
        ],
        "role_stats": [
            {
                "role_name": stat.role_name,
                "record_count": stat.record_count,
                "total_samples": stat.total_samples or 0
            } for stat in role_stats
        ]
    }

@app.delete("/uploaded-files/{file_id}")
async def delete_uploaded_file(
    file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除上传的文件及其相关数据"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以删除文件")

    uploaded_file = db.query(UploadedFile).filter(UploadedFile.id == file_id).first()
    if not uploaded_file:
        raise HTTPException(status_code=404, detail="文件不存在")

    try:
        # 删除文件系统中的文件
        if os.path.exists(uploaded_file.file_path):
            os.remove(uploaded_file.file_path)

        # 删除数据库中的相关记录（由于外键约束，会级联删除）
        db.delete(uploaded_file)
        db.commit()

        return {"message": "文件及相关数据删除成功"}

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")

@app.post("/upload-worker-data")
async def upload_worker_data(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """上传作业人员数据（仅管理员可访问）"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以上传作业人员数据")
    
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="请上传Excel文件")
    
    # 创建上传记录
    upload_dir = "uploads/worker_data"
    os.makedirs(upload_dir, exist_ok=True)
    
    # 生成唯一文件名
    file_id = str(uuid.uuid4())
    file_extension = os.path.splitext(file.filename)[1]
    new_filename = f"{file_id}{file_extension}"
    file_path = os.path.join(upload_dir, new_filename)
    
    # 保存文件
    contents = await file.read()
    with open(file_path, "wb") as f:
        f.write(contents)
    
    # 创建文件记录
    uploaded_file = UploadedFile(
        filename=new_filename,
        original_filename=file.filename,
        file_path=file_path,
        file_size=len(contents),
        uploader_id=current_user.id
    )
    db.add(uploaded_file)
    db.commit()
    db.refresh(uploaded_file)
    
    try:
        # 读取Excel文件
        df = pd.read_excel(BytesIO(contents))
        
        # 打印列名以便调试
        print(f"Excel文件列名: {df.columns.tolist()}")
        
        # 验证必需的列
        required_columns = ['任务编码', '项目ID', '产线名称', '3D框要数数', '质检轮次']  # 使用实际列名
        missing_columns = []
        for col in required_columns:
            if col not in df.columns:
                missing_columns.append(col)
        
        if missing_columns:
            raise HTTPException(status_code=400, detail=f"Excel文件缺少必需的列: {', '.join(missing_columns)}")
        
        # 处理数据：按任务编码分组，保留质检轮次最多的记录
        processed_data = []
        task_code_groups = df.groupby('任务编码')
        
        for task_code, group in task_code_groups:
            # 找到质检轮次最多的记录
            max_qc_round_row = group.loc[group['质检轮次'].idxmax()]
            
            # 提取所需数据
            task_code_value = str(max_qc_round_row['任务编码']).strip() if not pd.isna(max_qc_round_row['任务编码']) else ""
            project_id = str(max_qc_round_row['项目ID']).strip() if not pd.isna(max_qc_round_row['项目ID']) else ""
            production_line = str(max_qc_round_row['产线名称']).strip() if not pd.isna(max_qc_round_row['产线名称']) else ""
            box_count = int(max_qc_round_row['3D框要数数']) if not pd.isna(max_qc_round_row['3D框要数数']) else 0
            qc_round = int(max_qc_round_row['质检轮次']) if not pd.isna(max_qc_round_row['质检轮次']) else 0
            
            # 跳过空记录
            if not task_code_value:
                continue
                
            # 创建任务记录
            task_record = CustomerTaskRecord(
                task_code=task_code_value,
                project_id=project_id,
                production_line=production_line,
                box_elements=box_count,  # 框数量存储在box_elements字段
                acceptance_pass_count=qc_round,  # 质检轮次存储在acceptance_pass_count字段
                upload_file_id=uploaded_file.id
            )
            
            processed_data.append(task_record)
        
        # 批量保存到数据库
        db.add_all(processed_data)
        
        # 更新文件记录状态
        uploaded_file.processed = True
        uploaded_file.processed_time = datetime.now()
        uploaded_file.record_count = len(processed_data)
        
        db.commit()
        
        return {
            "message": "作业人员数据上传成功",
            "file_id": uploaded_file.id,
            "records_count": len(processed_data),
            "original_records": len(df),
            "deduplicated_records": len(df) - len(processed_data)
        }
        
    except Exception as e:
        db.rollback()
        # 如果处理失败，删除已上传的文件
        if os.path.exists(file_path):
            os.remove(file_path)
        
        # 删除数据库记录
        db.delete(uploaded_file)
        db.commit()
        
        # 打印详细错误信息
        import traceback
        error_details = traceback.format_exc()
        print(f"处理作业人员数据时出错: {str(e)}")
        print(f"错误详情: {error_details}")
        
        raise HTTPException(status_code=500, detail=f"数据处理失败: {str(e)}")

@app.post("/upload-acceptance-data", response_model=FileUploadResponse)
async def upload_acceptance_data(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """上传验收数据（仅管理员可访问）"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以上传验收数据")

    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="请上传Excel文件")

    try:
        # 创建上传目录
        upload_dir = "uploads/acceptance_data"
        if not os.path.exists(upload_dir):
            os.makedirs(upload_dir)

        # 生成唯一文件名
        file_extension = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join(upload_dir, unique_filename)

        # 保存文件
        contents = await file.read()
        with open(file_path, "wb") as buffer:
            buffer.write(contents)

        # 创建文件记录
        uploaded_file = UploadedFile(
            filename=unique_filename,
            original_filename=file.filename,
            file_path=file_path,
            file_size=len(contents),
            uploader_id=current_user.id
        )
        db.add(uploaded_file)
        db.commit()
        db.refresh(uploaded_file)

        # 解析Excel文件
        try:
            print(f"Reading Excel file: {file_path}")
            df = pd.read_excel(file_path, sheet_name=0, engine='openpyxl')
            print(f"Excel columns found: {list(df.columns)}")
            print(f"Excel shape: {df.shape}")

            # 检查必要的列
            # A列：结算周期，C列：项目，D列：任务ID，E列：角色，F列：人员姓名，G列：结算量
            required_columns = ['结算周期', '项目', '任务ID', '角色', '人员姓名', '结算量']
            missing_columns = [col for col in required_columns if col not in df.columns]
            print(f"Missing columns: {missing_columns}")
            if missing_columns:
                raise HTTPException(status_code=400, detail=f"Excel文件缺少必要的列: {missing_columns}")

            # 处理数据
            record_count = 0
            print(f"Processing {len(df)} rows...")
            for index, row in df.iterrows():
                if index % 1000 == 0:  # 每处理1000行打印一次进度
                    print(f"Processing row {index + 1}/{len(df)}")

                # 跳过空行
                if pd.isna(row['结算周期']) or pd.isna(row['项目']) or pd.isna(row['任务ID']):
                    continue

                # 辅助函数：安全转换浮点数值
                def safe_float(value, default=0.0):
                    if pd.isna(value) or value == '' or value == '-':
                        return default
                    try:
                        return float(value)
                    except (ValueError, TypeError):
                        return default

                # 辅助函数：安全转换字符串
                def safe_str(value, default=''):
                    if pd.isna(value) or value == '' or value == '-':
                        return default
                    return str(value).strip()

                # 创建验收数据记录
                acceptance_record = AcceptanceData(
                    settlement_period=safe_str(row['结算周期']),
                    project=safe_str(row['项目']),
                    task_id=safe_str(row['任务ID']),
                    role=safe_str(row['角色']),
                    employee_name=safe_str(row['人员姓名']),
                    settlement_quantity=safe_float(row['结算量']),
                    upload_file_id=uploaded_file.id
                )
                db.add(acceptance_record)
                record_count += 1

            # 更新文件记录
            uploaded_file.processed = True
            uploaded_file.processed_time = datetime.now()
            uploaded_file.record_count = record_count
            db.commit()

            return FileUploadResponse(
                success=True,
                message=f"成功上传并解析 {record_count} 条验收数据记录",
                file_id=uploaded_file.id,
                records_count=record_count,
                original_filename=uploaded_file.original_filename
            )

        except Exception as e:
            # 如果解析失败，删除已上传的文件
            if os.path.exists(file_path):
                os.remove(file_path)
            db.delete(uploaded_file)
            db.commit()
            import traceback
            error_detail = f"Excel文件解析失败: {str(e)}\n{traceback.format_exc()}"
            print(f"Upload error: {error_detail}")  # 添加控制台日志
            raise HTTPException(status_code=400, detail=error_detail)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"文件上传失败: {str(e)}")

@app.get("/acceptance-data")
async def get_acceptance_data(
    settlement_period: Optional[str] = None,
    project: Optional[str] = None,
    task_id: Optional[str] = None,
    role: Optional[str] = None,
    employee_name: Optional[str] = None,
    file_id: Optional[int] = None,
    page: int = 1,
    size: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取验收数据列表（仅管理员可访问）"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以查看验收数据")

    query = db.query(AcceptanceData)

    # 应用筛选条件
    if settlement_period:
        query = query.filter(AcceptanceData.settlement_period == settlement_period)
    if project:
        query = query.filter(AcceptanceData.project == project)
    if task_id:
        query = query.filter(AcceptanceData.task_id.contains(task_id))
    if role:
        query = query.filter(AcceptanceData.role == role)
    if employee_name:
        query = query.filter(AcceptanceData.employee_name.contains(employee_name))
    if file_id:
        query = query.filter(AcceptanceData.upload_file_id == file_id)

    # 计算总数
    total = query.count()
    
    # 分页
    skip = (page - 1) * size
    records = query.offset(skip).limit(size).all()
    
    # 转换为响应格式
    result = {
        "items": [
            {
                "id": record.id,
                "settlementPeriod": record.settlement_period,
                "project": record.project,
                "taskId": record.task_id,
                "role": record.role,
                "employeeName": record.employee_name,
                "settlementQuantity": record.settlement_quantity,
                "createdAt": record.created_at
            }
            for record in records
        ],
        "total": total,
        "page": page,
        "size": size,
        "pages": (total + size - 1) // size  # 总页数
    }
    
    return result

@app.get("/acceptance-data/filters")
async def get_acceptance_data_filters(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取验收数据的筛选选项（仅管理员可访问）"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以查看验收数据")

    # 获取所有唯一的结算周期
    settlement_periods = db.query(AcceptanceData.settlement_period).distinct().all()
    settlement_periods = [sp[0] for sp in settlement_periods if sp[0]]
    
    # 获取所有唯一的角色
    roles = db.query(AcceptanceData.role).distinct().all()
    roles = [role[0] for role in roles if role[0]]
    
    # 获取所有唯一的项目
    projects = db.query(AcceptanceData.project).distinct().all()
    projects = [project[0] for project in projects if project[0]]
    
    return {
        "settlementPeriods": sorted(settlement_periods),
        "roles": sorted(roles),
        "projects": sorted(projects)
    }

# 数据匹配相关API
@app.get("/data-matching/filters", response_model=DataMatchingFilters)
async def get_data_matching_filters(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取数据匹配的筛选选项"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以查看数据匹配")

    # 获取验收数据的角色列表
    acceptance_roles = db.query(AcceptanceData.role).distinct().all()
    roles = [role[0] for role in acceptance_roles if role[0]]

    # 获取验收数据的项目列表
    acceptance_projects = db.query(AcceptanceData.project).distinct().all()
    projects = [project[0] for project in acceptance_projects if project[0]]

    # 获取验收数据的结算周期列表
    settlement_periods = db.query(AcceptanceData.settlement_period).distinct().all()
    settlement_periods = [sp[0] for sp in settlement_periods if sp[0]]

    # 获取作业人员数据的产线列表（只从有匹配的验收数据对应的作业记录中获取）
    # 获取所有验收数据的task_id
    acceptance_task_ids = db.query(AcceptanceData.task_id).distinct().all()
    task_ids = [task_id[0] for task_id in acceptance_task_ids if task_id[0]]

    if task_ids:
        # 只从这些task_id对应的作业记录中获取产线
        production_lines = db.query(CustomerTaskRecord.production_line).filter(
            CustomerTaskRecord.project_id.in_(task_ids)
        ).distinct().all()
        production_lines = [line[0] for line in production_lines if line[0] and line[0].strip()]
    else:
        production_lines = []

    return DataMatchingFilters(
        roles=sorted(roles),
        projects=sorted(projects),
        settlementPeriods=sorted(settlement_periods),
        productionLines=sorted(production_lines)
    )

@app.get("/data-matching/statistics", response_model=DataMatchingStatistics)
async def get_data_matching_statistics(
    role: Optional[str] = None,
    project: Optional[str] = None,
    production_line: Optional[str] = None,
    settlement_period: Optional[str] = None,
    comparison_result: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取数据匹配的统计信息"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以查看数据匹配统计")

    # 调试信息
    print(f"Data matching statistics API called with params: role={role}, project={project}, production_line={production_line}, settlement_period={settlement_period}, comparison_result={comparison_result}")

    # 筛选验收数据（制作、质检、验收角色）
    acceptance_query = db.query(AcceptanceData)
    if settlement_period:
        # 支持多选，用逗号分隔
        periods = [p.strip() for p in settlement_period.split(',') if p.strip()]
        if len(periods) == 1:
            acceptance_query = acceptance_query.filter(AcceptanceData.settlement_period == periods[0])
        else:
            acceptance_query = acceptance_query.filter(AcceptanceData.settlement_period.in_(periods))
    if project:
        # 支持多选，用逗号分隔
        projects = [p.strip() for p in project.split(',') if p.strip()]
        if len(projects) == 1:
            acceptance_query = acceptance_query.filter(AcceptanceData.project == projects[0])
        else:
            acceptance_query = acceptance_query.filter(AcceptanceData.project.in_(projects))
    if role:
        # 支持多选，用逗号分隔
        roles = [r.strip() for r in role.split(',') if r.strip()]
        if len(roles) == 1:
            acceptance_query = acceptance_query.filter(AcceptanceData.role == roles[0])
        else:
            acceptance_query = acceptance_query.filter(AcceptanceData.role.in_(roles))

    acceptance_data = acceptance_query.all()

    # 先收集所有匹配结果
    all_matches = []

    # 对每条验收数据进行匹配
    for acceptance in acceptance_data:
        # 根据验收数据的项目匹配到作业人员数据的产线，通过任务ID进行匹配
        # 为每个任务编码只取一条记录（最新的一条），避免重复匹配
        worker_record = db.query(CustomerTaskRecord).filter(
            CustomerTaskRecord.project_id == acceptance.task_id  # 项目ID匹配任务ID
        )

        if production_line:
            # 支持多选，用逗号分隔
            lines = [l.strip() for l in production_line.split(',') if l.strip()]
            if len(lines) == 1:
                worker_record = worker_record.filter(CustomerTaskRecord.production_line == lines[0])
            else:
                worker_record = worker_record.filter(CustomerTaskRecord.production_line.in_(lines))

        # 按创建时间倒序，取第一条记录（最新的）
        worker_record = worker_record.order_by(CustomerTaskRecord.created_at.desc()).first()

        if worker_record:
            # 找到匹配的数据
            box_elements = worker_record.box_elements or 0
            settlement_quantity = acceptance.settlement_quantity or 0
            difference = box_elements - settlement_quantity

            # 添加到匹配结果列表
            all_matches.append(difference)

    # 根据对比结果进行筛选
    if comparison_result:
        print(f"Before filtering by {comparison_result}: total items = {len(all_matches)}")
        if comparison_result == "equal":
            all_matches = [d for d in all_matches if d == 0]
        elif comparison_result == "worker_higher":
            all_matches = [d for d in all_matches if d > 0]
        elif comparison_result == "acceptance_higher":
            all_matches = [d for d in all_matches if d < 0]
        print(f"After filtering by {comparison_result}: total items = {len(all_matches)}")

    # 计算统计数据
    total_matches = len(all_matches)
    acceptance_higher_count = len([d for d in all_matches if d < 0])
    worker_higher_count = len([d for d in all_matches if d > 0])
    equal_count = len([d for d in all_matches if d == 0])
    total_difference = sum(abs(d) for d in all_matches)
    average_difference = round(total_difference / total_matches, 2) if total_matches > 0 else 0

    print(f"Statistics: total={total_matches}, worker_higher={worker_higher_count}, acceptance_higher={acceptance_higher_count}, equal={equal_count}")

    return DataMatchingStatistics(
        totalMatches=total_matches,
        acceptanceHigherCount=acceptance_higher_count,
        workerHigherCount=worker_higher_count,
        equalCount=equal_count,
        averageDifference=average_difference
    )

@app.get("/data-matching", response_model=DataMatchingResponse)
async def get_data_matching(
    role: Optional[str] = None,
    project: Optional[str] = None,
    production_line: Optional[str] = None,
    settlement_period: Optional[str] = None,
    comparison_result: Optional[str] = None,
    page: int = 1,
    size: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取数据匹配结果"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以查看数据匹配")

    # 调试信息
    print(f"Data matching API called with params: role={role}, project={project}, production_line={production_line}, settlement_period={settlement_period}, comparison_result={comparison_result}, page={page}, size={size}")

    # 筛选验收数据（制作、质检、验收角色）
    acceptance_query = db.query(AcceptanceData)
    if settlement_period:
        # 支持多选，用逗号分隔
        periods = [p.strip() for p in settlement_period.split(',') if p.strip()]
        if len(periods) == 1:
            acceptance_query = acceptance_query.filter(AcceptanceData.settlement_period == periods[0])
        else:
            acceptance_query = acceptance_query.filter(AcceptanceData.settlement_period.in_(periods))
    if project:
        # 支持多选，用逗号分隔
        projects = [p.strip() for p in project.split(',') if p.strip()]
        if len(projects) == 1:
            acceptance_query = acceptance_query.filter(AcceptanceData.project == projects[0])
        else:
            acceptance_query = acceptance_query.filter(AcceptanceData.project.in_(projects))
    if role:
        # 支持多选，用逗号分隔
        roles = [r.strip() for r in role.split(',') if r.strip()]
        if len(roles) == 1:
            acceptance_query = acceptance_query.filter(AcceptanceData.role == roles[0])
        else:
            acceptance_query = acceptance_query.filter(AcceptanceData.role.in_(roles))

    acceptance_data = acceptance_query.all()

    # 先收集所有匹配结果
    all_matched_items = []

    # 对每条验收数据进行匹配
    for acceptance in acceptance_data:
        # 根据验收数据的项目匹配到作业人员数据的产线，通过任务ID进行匹配
        # 为每个任务编码只取一条记录（最新的一条），避免重复匹配
        worker_record = db.query(CustomerTaskRecord).filter(
            CustomerTaskRecord.project_id == acceptance.task_id  # 项目ID匹配任务ID
        )

        if production_line:
            # 支持多选，用逗号分隔
            lines = [l.strip() for l in production_line.split(',') if l.strip()]
            if len(lines) == 1:
                worker_record = worker_record.filter(CustomerTaskRecord.production_line == lines[0])
            else:
                worker_record = worker_record.filter(CustomerTaskRecord.production_line.in_(lines))

        # 按创建时间倒序，取第一条记录（最新的）
        worker_record = worker_record.order_by(CustomerTaskRecord.created_at.desc()).first()

        if worker_record:
            # 找到匹配的数据
            box_elements = worker_record.box_elements or 0
            settlement_quantity = acceptance.settlement_quantity or 0

            difference = box_elements - settlement_quantity

            # 确定对比结果
            if difference > 0:
                result = "框要素数多于验收量"
                acceptance_higher = False
            elif difference < 0:
                result = "验收量多于框要素数"
                acceptance_higher = True
            else:
                result = "验收量等于框要素数"
                acceptance_higher = None

            # 构建匹配项
            matched_item = {
                "acceptanceData": {
                    "id": acceptance.id,
                    "settlementPeriod": acceptance.settlement_period,
                    "project": acceptance.project,
                    "taskId": acceptance.task_id,
                    "role": acceptance.role,
                    "employeeName": acceptance.employee_name,
                    "settlementQuantity": acceptance.settlement_quantity,
                    "createdAt": acceptance.created_at
                },
                "workerData": {
                    "taskCode": worker_record.task_code,
                    "projectId": worker_record.project_id,
                    "productionLine": worker_record.production_line,
                    "boxElements": worker_record.box_elements or 0,
                    "worker": worker_record.worker
                },
                "comparison": {
                    "difference": difference,
                    "result": result,
                    "acceptanceHigher": acceptance_higher
                }
            }

            all_matched_items.append(matched_item)

    # 根据对比结果进行筛选
    if comparison_result:
        print(f"Before filtering by {comparison_result}: total matched items = {len(all_matched_items)}")
        if comparison_result == "equal":
            all_matched_items = [item for item in all_matched_items if item["comparison"]["difference"] == 0]
        elif comparison_result == "worker_higher":
            all_matched_items = [item for item in all_matched_items if item["comparison"]["difference"] > 0]
        elif comparison_result == "acceptance_higher":
            all_matched_items = [item for item in all_matched_items if item["comparison"]["difference"] < 0]
        print(f"After filtering by {comparison_result}: total matched items = {len(all_matched_items)}")

    matched_items = all_matched_items

    # 计算总数
    total = len(matched_items)
    print(f"Final total items to return: {total}")

    # 分页处理
    start_index = (page - 1) * size
    end_index = start_index + size
    paginated_items = matched_items[start_index:end_index]

    return DataMatchingResponse(
        items=paginated_items,
        total=total,
        page=page,
        size=size
    )

@app.get("/data-matching/export")
async def export_data_matching(
    role: Optional[str] = None,
    project: Optional[str] = None,
    production_line: Optional[str] = None,
    settlement_period: Optional[str] = None,
    comparison_result: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """导出数据匹配结果为Excel"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以导出数据匹配")

    # 调试信息
    print(f"Data matching export API called with params: role={role}, project={project}, production_line={production_line}, settlement_period={settlement_period}, comparison_result={comparison_result}")

    # 筛选验收数据（制作、质检、验收角色）
    acceptance_query = db.query(AcceptanceData)
    if settlement_period:
        # 支持多选，用逗号分隔
        periods = [p.strip() for p in settlement_period.split(',') if p.strip()]
        if len(periods) == 1:
            acceptance_query = acceptance_query.filter(AcceptanceData.settlement_period == periods[0])
        else:
            acceptance_query = acceptance_query.filter(AcceptanceData.settlement_period.in_(periods))
    if project:
        # 支持多选，用逗号分隔
        projects = [p.strip() for p in project.split(',') if p.strip()]
        if len(projects) == 1:
            acceptance_query = acceptance_query.filter(AcceptanceData.project == projects[0])
        else:
            acceptance_query = acceptance_query.filter(AcceptanceData.project.in_(projects))
    if role:
        # 支持多选，用逗号分隔
        roles = [r.strip() for r in role.split(',') if r.strip()]
        if len(roles) == 1:
            acceptance_query = acceptance_query.filter(AcceptanceData.role == roles[0])
        else:
            acceptance_query = acceptance_query.filter(AcceptanceData.role.in_(roles))

    acceptance_data = acceptance_query.all()

    # 收集所有匹配结果
    export_data = []

    # 对每条验收数据进行匹配
    for acceptance in acceptance_data:
        # 根据验收数据的项目匹配到作业人员数据的产线，通过任务ID进行匹配
        worker_record = db.query(CustomerTaskRecord).filter(
            CustomerTaskRecord.project_id == acceptance.task_id  # 项目ID匹配任务ID
        )

        if production_line:
            # 支持多选，用逗号分隔
            lines = [l.strip() for l in production_line.split(',') if l.strip()]
            if len(lines) == 1:
                worker_record = worker_record.filter(CustomerTaskRecord.production_line == lines[0])
            else:
                worker_record = worker_record.filter(CustomerTaskRecord.production_line.in_(lines))

        # 按创建时间倒序，取第一条记录（最新的）
        worker_record = worker_record.order_by(CustomerTaskRecord.created_at.desc()).first()

        if worker_record:
            # 找到匹配的数据
            box_elements = worker_record.box_elements or 0
            settlement_quantity = acceptance.settlement_quantity or 0
            difference = box_elements - settlement_quantity

            # 判断哪一方更多
            if difference > 0:
                result = "框要素数多于验收量"
                acceptance_higher = False
            elif difference < 0:
                result = "验收量多于框要素数"
                acceptance_higher = True
            else:
                result = "完全匹配"
                acceptance_higher = None

            # 根据对比结果进行筛选
            if comparison_result:
                if comparison_result == "equal" and difference != 0:
                    continue
                elif comparison_result == "worker_higher" and difference <= 0:
                    continue
                elif comparison_result == "acceptance_higher" and difference >= 0:
                    continue

            # 添加到导出数据
            export_data.append({
                "结算周期": acceptance.settlement_period,
                "项目": acceptance.project,
                "任务ID": acceptance.task_id,
                "验收角色": acceptance.role,
                "验收人员": acceptance.employee_name,
                "验收结算量": settlement_quantity,
                "作业产线": worker_record.production_line,
                "作业员": worker_record.worker,
                "任务编码": worker_record.task_code,
                "框要素数": box_elements,
                "差值": difference,
                "对比结果": result,
                "匹配状态": "完全匹配" if difference == 0 else "存在差异"
            })

    # 创建Excel文件
    wb = Workbook()
    ws = wb.active
    ws.title = "数据匹配结果"

    # 设置标题
    title_period = f"所有周期" if not settlement_period else settlement_period
    ws.merge_cells('A1:M1')
    ws['A1'] = f"数据匹配结果导出 - {title_period}"
    ws['A1'].font = Font(size=16, bold=True)
    ws['A1'].alignment = Alignment(horizontal='center')

    # 设置表头
    headers = [
        "结算周期", "项目", "任务ID", "角色", "人员姓名", "结算量",
        "作业产线", "作业员", "任务编码", "框要素数", "差值", "对比结果", "匹配状态"
    ]

    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=2, column=col, value=header)
        cell.font = Font(bold=True)
        cell.fill = PatternFill(start_color="CCCCCC", end_color="CCCCCC", fill_type="solid")
        cell.alignment = Alignment(horizontal='center')

    # 填充数据
    for idx, data in enumerate(export_data, 1):
        row = idx + 2
        ws.cell(row=row, column=1, value=data["结算周期"])
        ws.cell(row=row, column=2, value=data["项目"])
        ws.cell(row=row, column=3, value=data["任务ID"])
        ws.cell(row=row, column=4, value=data["验收角色"])
        ws.cell(row=row, column=5, value=data["验收人员"])
        ws.cell(row=row, column=6, value=data["验收结算量"])
        ws.cell(row=row, column=7, value=data["作业产线"])
        ws.cell(row=row, column=8, value=data["作业员"])
        ws.cell(row=row, column=9, value=data["任务编码"])
        ws.cell(row=row, column=10, value=data["框要素数"])
        ws.cell(row=row, column=11, value=data["差值"])
        ws.cell(row=row, column=12, value=data["对比结果"])
        ws.cell(row=row, column=13, value=data["匹配状态"])

        # 根据匹配状态设置行颜色
        if data["差值"] == 0:
            for col in range(1, 14):
                cell = ws.cell(row=row, column=col)
                cell.fill = PatternFill(start_color="90EE90", end_color="90EE90", fill_type="solid")  # 浅绿色
        elif data["差值"] > 0:
            for col in range(1, 14):
                cell = ws.cell(row=row, column=col)
                cell.fill = PatternFill(start_color="FFB6C1", end_color="FFB6C1", fill_type="solid")  # 浅红色
        else:
            for col in range(1, 14):
                cell = ws.cell(row=row, column=col)
                cell.fill = PatternFill(start_color="FFE4B5", end_color="FFE4B5", fill_type="solid")  # 浅橙色

    # 调整列宽
    column_widths = [12, 20, 15, 10, 12, 12, 15, 12, 15, 10, 8, 15, 10]
    for col, width in enumerate(column_widths, 1):
        ws.column_dimensions[chr(64 + col)].width = width

    # 添加统计信息
    stats_row = len(export_data) + 4
    total_count = len(export_data)
    equal_count = sum(1 for item in export_data if item["差值"] == 0)
    worker_higher_count = sum(1 for item in export_data if item["差值"] > 0)
    acceptance_higher_count = sum(1 for item in export_data if item["差值"] < 0)

    ws.cell(row=stats_row, column=1, value="统计信息:").font = Font(bold=True)
    ws.cell(row=stats_row + 1, column=1, value=f"总匹配数: {total_count}")
    ws.cell(row=stats_row + 2, column=1, value=f"完全匹配数: {equal_count}")
    ws.cell(row=stats_row + 3, column=1, value=f"框要素数多于验收量: {worker_higher_count}")
    ws.cell(row=stats_row + 4, column=1, value=f"验收量多于框要素数: {acceptance_higher_count}")

    # 保存为Excel文件
    excel_file = BytesIO()
    wb.save(excel_file)
    excel_file.seek(0)

    # 生成文件名
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"data_matching_export_{timestamp}.xlsx"

    return StreamingResponse(
        excel_file,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@app.post("/upload-company-settlement-data", response_model=FileUploadResponse)
async def upload_company_settlement_data(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """上传公司结算数据Excel文件"""
    if current_user.role not in [Role.ADMIN, Role.LEADER]:
        raise HTTPException(status_code=403, detail="只有管理员或负责人可以上传数据")

    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="请上传Excel文件")

    try:
        # 创建上传目录
        upload_dir = "uploads/company_settlement"
        if not os.path.exists(upload_dir):
            os.makedirs(upload_dir)

        # 生成唯一文件名
        file_extension = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join(upload_dir, unique_filename)

        # 保存文件
        contents = await file.read()
        with open(file_path, "wb") as buffer:
            buffer.write(contents)

        # 创建文件记录
        uploaded_file = UploadedFile(
            filename=unique_filename,
            original_filename=file.filename,
            file_path=file_path,
            file_size=len(contents),
            uploader_id=current_user.id
        )
        db.add(uploaded_file)
        db.commit()
        db.refresh(uploaded_file)

        # 解析Excel文件
        try:
            print(f"Reading Excel file: {file_path}")
            df = pd.read_excel(file_path, sheet_name=0, engine='openpyxl')
            print(f"Excel columns found: {list(df.columns)}")
            print(f"Excel shape: {df.shape}")

            # 检查必要的列
            # 支持两种列名格式：字母列名（A, B, C...）或中文列名（结算周期, 部门, 产线...）
            letter_columns = ['A', 'B', 'C', 'D', 'E', 'F', 'G']
            chinese_columns = ['结算周期', '部门', '产线', '项目ID', '角色', '姓名', '结算量']
            
            # 检查是否使用字母列名
            use_letter_columns = all(col in df.columns for col in letter_columns)
            # 检查是否使用中文列名
            use_chinese_columns = all(col in df.columns for col in chinese_columns)
            
            if not use_letter_columns and not use_chinese_columns:
                raise HTTPException(status_code=400, detail="Excel文件列名格式不正确，请使用字母列名（A, B, C...）或中文列名（结算周期, 部门, 产线...）")
            
            # 根据列名格式确定使用的列名映射
            if use_letter_columns:
                column_mapping = {
                    'settlement_period': 'A',
                    'department': 'B',
                    'production_line': 'C',
                    'project_id': 'D',
                    'role': 'E',
                    'employee_name': 'F',
                    'settlement_quantity': 'G'
                }
            else:
                column_mapping = {
                    'settlement_period': '结算周期',
                    'department': '部门',
                    'production_line': '产线',
                    'project_id': '项目ID',
                    'role': '角色',
                    'employee_name': '姓名',
                    'settlement_quantity': '结算量'
                }

            # 处理数据
            record_count = 0
            skipped_count = 0
            print(f"Processing {len(df)} rows...")
            for index, row in df.iterrows():
                if index % 1000 == 0:  # 每处理1000行打印一次进度
                    print(f"Processing row {index + 1}/{len(df)}")

                # 跳过项目ID为空的行
                project_id_col = column_mapping['project_id']
                if pd.isna(row[project_id_col]) or str(row[project_id_col]).strip() == '':
                    skipped_count += 1
                    continue

                # 辅助函数：安全转换浮点数值
                def safe_float(value, default=0.0):
                    if pd.isna(value) or value == '' or value == '-':
                        return default
                    try:
                        return float(value)
                    except (ValueError, TypeError):
                        return default

                # 辅助函数：安全转换字符串
                def safe_str(value, default=''):
                    if pd.isna(value) or value == '' or value == '-':
                        return default
                    return str(value).strip()

                # 创建公司结算数据记录
                settlement_record = CompanySettlementData(
                    settlement_period=safe_str(row[column_mapping['settlement_period']]),
                    department=safe_str(row[column_mapping['department']]),
                    production_line=safe_str(row[column_mapping['production_line']]),
                    project_id=safe_str(row[column_mapping['project_id']]),
                    role=safe_str(row[column_mapping['role']]),
                    employee_name=safe_str(row[column_mapping['employee_name']]),
                    settlement_quantity=safe_float(row[column_mapping['settlement_quantity']]),
                    upload_file_id=uploaded_file.id
                )
                db.add(settlement_record)
                record_count += 1

            # 更新文件记录
            uploaded_file.processed = True
            uploaded_file.processed_time = datetime.now()
            uploaded_file.record_count = record_count
            db.commit()

            message = f"成功上传并解析 {record_count} 条记录"
            if skipped_count > 0:
                message += f"，跳过 {skipped_count} 条项目ID为空的记录"

            return FileUploadResponse(
                success=True,
                message=message,
                file_id=uploaded_file.id,
                records_count=record_count,
                original_filename=uploaded_file.original_filename
            )

        except Exception as e:
            # 如果解析失败，删除已上传的文件
            if os.path.exists(file_path):
                os.remove(file_path)
            db.delete(uploaded_file)
            db.commit()
            import traceback
            error_detail = f"Excel文件解析失败: {str(e)}\n{traceback.format_exc()}"
            print(f"Upload error: {error_detail}")  # 添加控制台日志
            raise HTTPException(status_code=400, detail=error_detail)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"文件上传失败: {str(e)}")

@app.get("/company-settlement-data")
async def get_company_settlement_data(
    settlement_period: Optional[str] = None,
    department: Optional[str] = None,
    production_line: Optional[str] = None,
    project_id: Optional[str] = None,
    role: Optional[str] = None,
    employee_name: Optional[str] = None,
    file_id: Optional[int] = None,
    page: int = 1,
    size: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取公司结算数据列表"""
    if current_user.role not in [Role.ADMIN, Role.LEADER]:
        raise HTTPException(status_code=403, detail="只有管理员或负责人可以查看结算数据")

    query = db.query(CompanySettlementData)

    # 应用筛选条件
    if settlement_period:
        query = query.filter(CompanySettlementData.settlement_period == settlement_period)
    if department:
        query = query.filter(CompanySettlementData.department == department)
    if production_line:
        query = query.filter(CompanySettlementData.production_line == production_line)
    if project_id:
        query = query.filter(CompanySettlementData.project_id.contains(project_id))
    if role:
        query = query.filter(CompanySettlementData.role == role)
    if employee_name:
        query = query.filter(CompanySettlementData.employee_name.contains(employee_name))
    if file_id:
        query = query.filter(CompanySettlementData.upload_file_id == file_id)

    # 计算总数
    total = query.count()
    
    # 分页
    skip = (page - 1) * size
    records = query.offset(skip).limit(size).all()
    
    # 转换为响应格式
    result = {
        "items": [
            {
                "id": record.id,
                "settlementPeriod": record.settlement_period,
                "department": record.department,
                "productionLine": record.production_line,
                "projectId": record.project_id,
                "role": record.role,
                "employeeName": record.employee_name,
                "settlementQuantity": record.settlement_quantity,
                "createdAt": record.created_at
            }
            for record in records
        ],
        "total": total,
        "page": page,
        "size": size,
        "pages": (total + size - 1) // size  # 总页数
    }
    
    # 添加调试信息
    print(f"Company settlement data query result: {len(records)} records found, total: {total}")
    
    return result

@app.get("/company-settlement-data/filters")
async def get_company_settlement_data_filters(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取公司结算数据的筛选选项"""
    if current_user.role not in [Role.ADMIN, Role.LEADER]:
        raise HTTPException(status_code=403, detail="只有管理员或负责人可以查看筛选选项")

    # 获取所有唯一的结算周期
    settlement_periods = db.query(CompanySettlementData.settlement_period).distinct().all()
    settlement_periods = [sp[0] for sp in settlement_periods if sp[0]]
    
    # 获取所有唯一的部门
    departments = db.query(CompanySettlementData.department).distinct().all()
    departments = [dept[0] for dept in departments if dept[0]]
    
    # 获取所有唯一的产线
    production_lines = db.query(CompanySettlementData.production_line).distinct().all()
    production_lines = [line[0] for line in production_lines if line[0]]
    
    # 获取所有唯一的角色
    roles = db.query(CompanySettlementData.role).distinct().all()
    roles = [role[0] for role in roles if role[0]]
    
    return {
        "settlementPeriods": sorted(settlement_periods),
        "departments": sorted(departments),
        "productionLines": sorted(production_lines),
        "roles": sorted(roles)
    }

@app.post("/upload-customer-settlement-cycle", response_model=FileUploadResponse)
async def upload_customer_settlement_cycle(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """上传客户结算周期Excel文件（包含生产和验收两个sheet）"""
    if current_user.role not in [Role.ADMIN, Role.LEADER]:
        raise HTTPException(status_code=403, detail="只有管理员或负责人可以上传数据")

    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="请上传Excel文件")

    try:
        # 创建上传目录
        upload_dir = "uploads/customer_settlement_cycle"
        if not os.path.exists(upload_dir):
            os.makedirs(upload_dir)

        # 生成唯一文件名
        file_extension = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join(upload_dir, unique_filename)

        # 保存文件
        contents = await file.read()
        with open(file_path, "wb") as buffer:
            buffer.write(contents)

        # 创建文件记录
        uploaded_file = UploadedFile(
            filename=unique_filename,
            original_filename=file.filename,
            file_path=file_path,
            file_size=len(contents),
            uploader_id=current_user.id
        )
        db.add(uploaded_file)
        db.commit()
        db.refresh(uploaded_file)

        # 解析Excel文件
        try:
            print(f"Reading Excel file: {file_path}")
            
            # 读取所有sheet
            df_dict = pd.read_excel(file_path, sheet_name=None, engine='openpyxl')
            print(f"Excel sheets found: {list(df_dict.keys())}")
            
            # 检查是否有生产和验收两个sheet
            required_sheets = ['生产', '验收']
            missing_sheets = [sheet for sheet in required_sheets if sheet not in df_dict]
            if missing_sheets:
                raise HTTPException(status_code=400, detail=f"Excel文件缺少必要的sheet: {missing_sheets}")

            total_record_count = 0
            
            # 处理每个sheet
            for sheet_name, df in df_dict.items():
                if sheet_name not in required_sheets:
                    continue  # 跳过不需要的sheet
                    
                print(f"Processing sheet: {sheet_name}")
                print(f"Sheet columns found: {list(df.columns)}")
                print(f"Sheet shape: {df.shape}")

                # 检查必要的列（A列：项目ID，B列：产线，C列：月份）
                # 支持两种列名格式：字母列名或中文列名
                letter_columns = ['A', 'B', 'C']
                chinese_columns = ['项目ID', '产线', '月份']

                # 检查是否有字母列名
                if all(col in df.columns for col in letter_columns):
                    required_columns = letter_columns
                    column_mapping = {'A': 'project_id', 'B': 'production_line', 'C': 'month'}
                # 检查是否有中文列名
                elif all(col in df.columns for col in chinese_columns):
                    required_columns = chinese_columns
                    column_mapping = {'项目ID': 'project_id', '产线': 'production_line', '月份': 'month'}
                else:
                    raise HTTPException(status_code=400,
                        detail=f"Sheet '{sheet_name}' 缺少必要的列。需要以下列名之一：\n"
                              f"字母列名：{letter_columns}\n"
                              f"中文列名：{chinese_columns}\n"
                              f"当前找到的列：{list(df.columns)}")

                # 处理数据
                sheet_record_count = 0
                print(f"Processing {len(df)} rows in sheet '{sheet_name}'...")
                for index, row in df.iterrows():
                    if index % 1000 == 0:  # 每处理1000行打印一次进度
                        print(f"Processing row {index + 1}/{len(df)} in sheet '{sheet_name}'")

                    # 获取项目ID列名（根据映射关系）
                    project_id_col = next(key for key, value in column_mapping.items() if value == 'project_id')

                    # 跳过项目ID为空的行
                    if pd.isna(row[project_id_col]) or str(row[project_id_col]).strip() == '':
                        continue

                    # 辅助函数：安全转换字符串
                    def safe_str(value, default=''):
                        if pd.isna(value) or value == '' or value == '-':
                            return default
                        return str(value).strip()

                    # 创建客户结算周期记录
                    cycle_record = CustomerSettlementCycle(
                        project_id=safe_str(row[project_id_col]),  # 项目ID列
                        production_line=safe_str(row[next(key for key, value in column_mapping.items() if value == 'production_line')]),  # 产线列
                        month=safe_str(row[next(key for key, value in column_mapping.items() if value == 'month')]),  # 月份列
                        data_type=sheet_name,  # 数据类型：生产或验收
                        upload_file_id=uploaded_file.id
                    )
                    db.add(cycle_record)
                    sheet_record_count += 1

                total_record_count += sheet_record_count
                print(f"Processed {sheet_record_count} records from sheet '{sheet_name}'")

            # 更新文件记录
            uploaded_file.processed = True
            uploaded_file.processed_time = datetime.now()
            uploaded_file.record_count = total_record_count
            db.commit()

            return FileUploadResponse(
                success=True,
                message=f"成功上传并解析 {total_record_count} 条客户结算周期记录",
                file_id=uploaded_file.id,
                records_count=total_record_count,
                original_filename=uploaded_file.original_filename
            )

        except Exception as e:
            # 如果解析失败，删除已上传的文件
            if os.path.exists(file_path):
                os.remove(file_path)
            db.delete(uploaded_file)
            db.commit()
            import traceback
            error_detail = f"Excel文件解析失败: {str(e)}\n{traceback.format_exc()}"
            print(f"Upload error: {error_detail}")  # 添加控制台日志
            raise HTTPException(status_code=400, detail=error_detail)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"文件上传失败: {str(e)}")

@app.get("/customer-settlement-cycle")
async def get_customer_settlement_cycle(
    project_id: Optional[str] = None,
    production_line: Optional[str] = None,
    month: Optional[str] = None,
    data_type: Optional[str] = None,
    file_id: Optional[int] = None,
    page: int = 1,
    size: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取客户结算周期数据列表"""
    if current_user.role not in [Role.ADMIN, Role.LEADER]:
        raise HTTPException(status_code=403, detail="只有管理员或负责人可以查看结算周期数据")

    query = db.query(CustomerSettlementCycle)

    # 应用筛选条件
    if project_id:
        query = query.filter(CustomerSettlementCycle.project_id.contains(project_id))
    if production_line:
        query = query.filter(CustomerSettlementCycle.production_line == production_line)
    if month:
        query = query.filter(CustomerSettlementCycle.month == month)
    if data_type:
        query = query.filter(CustomerSettlementCycle.data_type == data_type)
    if file_id:
        query = query.filter(CustomerSettlementCycle.upload_file_id == file_id)

    # 计算总数
    total = query.count()
    
    # 分页
    skip = (page - 1) * size
    records = query.offset(skip).limit(size).all()
    
    # 转换为响应格式
    result = {
        "items": [
            {
                "id": record.id,
                "projectId": record.project_id,
                "productionLine": record.production_line,
                "month": record.month,
                "dataType": record.data_type,
                "createdAt": record.created_at
            }
            for record in records
        ],
        "total": total,
        "page": page,
        "size": size,
        "pages": (total + size - 1) // size  # 总页数
    }
    
    return result

@app.get("/customer-settlement-cycle/filters")
async def get_customer_settlement_cycle_filters(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取客户结算周期数据的筛选选项"""
    if current_user.role not in [Role.ADMIN, Role.LEADER]:
        raise HTTPException(status_code=403, detail="只有管理员或负责人可以查看筛选选项")

    # 获取所有唯一的项目ID
    project_ids = db.query(CustomerSettlementCycle.project_id).distinct().all()
    project_ids = [pid[0] for pid in project_ids if pid[0]]
    
    # 获取所有唯一的产线
    production_lines = db.query(CustomerSettlementCycle.production_line).distinct().all()
    production_lines = [line[0] for line in production_lines if line[0]]
    
    # 获取所有唯一的月份
    months = db.query(CustomerSettlementCycle.month).distinct().all()
    months = [month[0] for month in months if month[0]]
    
    # 获取所有唯一的数据类型
    data_types = db.query(CustomerSettlementCycle.data_type).distinct().all()
    data_types = [dt[0] for dt in data_types if dt[0]]
    
    return {
        "projectIds": sorted(project_ids),
        "productionLines": sorted(production_lines),
        "months": sorted(months),
        "dataTypes": sorted(data_types)
    }

# 数据管理API端点
class DataTypeRequest(BaseModel):
    data_type: str  # 数据类型：salary_records, projects, customer_task_records, acceptance_data, company_settlement_data, customer_settlement_cycle

class BatchDeleteRequest(BaseModel):
    data_type: str
    record_ids: List[int]  # 要删除的记录ID列表

class DataStatsResponse(BaseModel):
    data_type: str
    table_name: str
    total_records: int
    oldest_record: Optional[str]
    newest_record: Optional[str]
    file_count: int  # 关联的文件数量

@app.post("/data-management/stats")
async def get_data_stats(
    request: DataTypeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取指定数据类型的统计信息"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以查看数据统计")

    data_type = request.data_type
    stats = []

    # 定义各种数据类型的映射
    data_mappings = {
        "salary_records": {
            "model": SalaryRecord,
            "table_name": "薪资记录",
            "file_field": None  # 薪资记录没有upload_file_id字段
        },
        "projects": {
            "model": Project,
            "table_name": "项目",
            "file_field": None
        },
        "customer_task_records": {
            "model": CustomerTaskRecord,
            "table_name": "客户任务记录",
            "file_field": "upload_file_id"
        },
        "acceptance_data": {
            "model": AcceptanceData,
            "table_name": "验收数据",
            "file_field": "upload_file_id"
        },
        "company_settlement_data": {
            "model": CompanySettlementData,
            "table_name": "公司结算数据",
            "file_field": "upload_file_id"
        },
        "customer_settlement_cycle": {
            "model": CustomerSettlementCycle,
            "table_name": "客户结算周期",
            "file_field": "upload_file_id"
        }
    }

    # 如果指定了特定数据类型
    if data_type in data_mappings:
        mapping = data_mappings[data_type]
        model = mapping["model"]

        # 获取总记录数
        total_records = db.query(model).count()

        # 获取最早和最晚记录时间
        if hasattr(model, 'created_at'):
            oldest = db.query(model).order_by(model.created_at.asc()).first()
            newest = db.query(model).order_by(model.created_at.desc()).first()
            oldest_record = oldest.created_at.strftime('%Y-%m-%d %H:%M:%S') if oldest else None
            newest_record = newest.created_at.strftime('%Y-%m-%d %H:%M:%S') if newest else None
        else:
            oldest_record = newest_record = None

        # 获取关联文件数量
        file_count = 0
        if mapping["file_field"]:
            file_ids = db.query(getattr(model, mapping["file_field"])).distinct().all()
            file_ids = [fid[0] for fid in file_ids if fid[0]]
            file_count = len(file_ids)

        stats.append(DataStatsResponse(
            data_type=data_type,
            table_name=mapping["table_name"],
            total_records=total_records,
            oldest_record=oldest_record,
            newest_record=newest_record,
            file_count=file_count
        ))
    else:
        # 获取所有数据类型的统计信息
        for dtype, mapping in data_mappings.items():
            model = mapping["model"]

            # 获取总记录数
            total_records = db.query(model).count()

            # 获取最早和最晚记录时间
            if hasattr(model, 'created_at'):
                oldest = db.query(model).order_by(model.created_at.asc()).first()
                newest = db.query(model).order_by(model.created_at.desc()).first()
                oldest_record = oldest.created_at.strftime('%Y-%m-%d %H:%M:%S') if oldest else None
                newest_record = newest.created_at.strftime('%Y-%m-%d %H:%M:%S') if newest else None
            else:
                oldest_record = newest_record = None

            # 获取关联文件数量
            file_count = 0
            if mapping["file_field"]:
                file_ids = db.query(getattr(model, mapping["file_field"])).distinct().all()
                file_ids = [fid[0] for fid in file_ids if fid[0]]
                file_count = len(file_ids)

            stats.append(DataStatsResponse(
                data_type=dtype,
                table_name=mapping["table_name"],
                total_records=total_records,
                oldest_record=oldest_record,
                newest_record=newest_record,
                file_count=file_count
            ))

    return {"stats": stats}

@app.post("/data-management/batch-delete")
async def batch_delete_records(
    request: BatchDeleteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量删除指定数据类型的记录"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以删除数据")

    data_type = request.data_type
    record_ids = request.record_ids

    if not record_ids:
        raise HTTPException(status_code=400, detail="请提供要删除的记录ID")

    # 定义各种数据类型的映射
    data_mappings = {
        "salary_records": SalaryRecord,
        "projects": Project,
        "customer_task_records": CustomerTaskRecord,
        "acceptance_data": AcceptanceData,
        "company_settlement_data": CompanySettlementData,
        "customer_settlement_cycle": CustomerSettlementCycle
    }

    if data_type not in data_mappings:
        raise HTTPException(status_code=400, detail=f"不支持的数据类型: {data_type}")

    model = data_mappings[data_type]

    try:
        # 批量删除记录
        deleted_count = db.query(model).filter(model.id.in_(record_ids)).delete(synchronize_session=False)
        db.commit()

        return {
            "message": f"成功删除 {deleted_count} 条记录",
            "deleted_count": deleted_count,
            "data_type": data_type
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")

class ClearAllRequest(BaseModel):
    data_type: str
    confirm: bool = False

@app.post("/data-management/clear-all")
async def clear_all_data(
    request: ClearAllRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """清空指定数据类型的所有数据"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以清空数据")

    if not request.confirm:
        raise HTTPException(status_code=400, detail="请确认要清空数据")

    data_type = request.data_type

    # 定义各种数据类型的映射
    data_mappings = {
        "salary_records": {"model": SalaryRecord, "table": "薪资记录"},
        "projects": {"model": Project, "table": "项目"},
        "customer_task_records": {"model": CustomerTaskRecord, "table": "客户任务记录"},
        "acceptance_data": {"model": AcceptanceData, "table": "验收数据"},
        "company_settlement_data": {"model": CompanySettlementData, "table": "公司结算数据"},
        "customer_settlement_cycle": {"model": CustomerSettlementCycle, "table": "客户结算周期"}
    }

    if data_type not in data_mappings:
        raise HTTPException(status_code=400, detail=f"不支持的数据类型: {data_type}")

    model = data_mappings[data_type]["model"]
    table_name = data_mappings[data_type]["table"]

    try:
        # 获取删除前的记录数
        total_records = db.query(model).count()

        # 删除所有记录
        db.query(model).delete()
        db.commit()

        return {
            "message": f"成功清空 {table_name} 的所有数据",
            "deleted_count": total_records,
            "data_type": data_type,
            "table_name": table_name
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"清空失败: {str(e)}")

@app.get("/data-management/records")
async def get_data_records(
    data_type: str,
    page: int = 1,
    size: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取指定数据类型的记录列表"""
    if current_user.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="只有管理员可以查看数据记录")

    # 定义各种数据类型的映射
    data_mappings = {
        "salary_records": {
            "model": SalaryRecord,
            "table_name": "薪资记录"
        },
        "projects": {
            "model": Project,
            "table_name": "项目"
        },
        "customer_task_records": {
            "model": CustomerTaskRecord,
            "table_name": "客户任务记录"
        },
        "acceptance_data": {
            "model": AcceptanceData,
            "table_name": "验收数据"
        },
        "company_settlement_data": {
            "model": CompanySettlementData,
            "table_name": "公司结算数据"
        },
        "customer_settlement_cycle": {
            "model": CustomerSettlementCycle,
            "table_name": "客户结算周期"
        }
    }

    if data_type not in data_mappings:
        raise HTTPException(status_code=400, detail=f"不支持的数据类型: {data_type}")

    model = data_mappings[data_type]["model"]
    table_name = data_mappings[data_type]["table_name"]

    # 计算总数
    total = db.query(model).count()

    # 分页查询
    skip = (page - 1) * size
    records = db.query(model).offset(skip).limit(size).all()

    # 将记录转换为字典格式
    items = []
    for record in records:
        item = {"id": record.id}

        # 根据不同的模型添加不同的字段
        if data_type == "salary_records":
            item.update({
                "period": record.period,
                "department": record.department,
                "project": record.project,
                "employeeName": record.employee_name,
                "finalSalary": record.final_salary,
                "createdAt": record.created_at
            })
        elif data_type == "projects":
            item.update({
                "period": record.period,
                "firstLevelProject": record.first_level_project,
                "workItemName": record.work_item_name,
                "client": record.client,
                "role": record.role,
                "unitPrice": record.unit_price,
                "createdAt": record.created_at
            })
        elif data_type == "customer_task_records":
            item.update({
                "taskCode": record.task_code,
                "projectId": record.project_id,
                "productionLine": record.production_line,
                "sampleCount": record.sample_count,
                "roleName": record.role_name,
                "worker": record.worker,
                "createdAt": record.created_at
            })
        elif data_type == "acceptance_data":
            item.update({
                "settlementPeriod": record.settlement_period,
                "project": record.project,
                "taskId": record.task_id,
                "role": record.role,
                "employeeName": record.employee_name,
                "settlementQuantity": record.settlement_quantity,
                "createdAt": record.created_at
            })
        elif data_type == "company_settlement_data":
            item.update({
                "settlementPeriod": record.settlement_period,
                "department": record.department,
                "productionLine": record.production_line,
                "projectId": record.project_id,
                "role": record.role,
                "employeeName": record.employee_name,
                "settlementQuantity": record.settlement_quantity,
                "createdAt": record.created_at
            })
        elif data_type == "customer_settlement_cycle":
            item.update({
                "projectId": record.project_id,
                "productionLine": record.production_line,
                "month": record.month,
                "dataType": record.data_type,
                "createdAt": record.created_at
            })

        items.append(item)

    return {
        "items": items,
        "total": total,
        "page": page,
        "size": size,
        "pages": (total + size - 1) // size,
        "table_name": table_name,
        "data_type": data_type
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)