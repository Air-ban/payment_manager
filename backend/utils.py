import pandas as pd
import io
from typing import List, Dict, Any
import re
from datetime import datetime
from sqlalchemy.orm import Session
from models import Project, SalaryRecord, SystemSettings, EmployeeLevelRate

def get_employee_level_rates(db: Session):
    """从数据库获取人员等级对应的积分单价"""
    rates = {}
    level_rates = db.query(EmployeeLevelRate).all()
    
    # 如果数据库中没有数据，初始化默认值
    if not level_rates:
        default_rates = {
            'P1': 1.0,   # P1等级：1积分 = 1元人民币
            'P2': 1.2,   # P2等级：1积分 = 1.2元人民币
            'P3': 1.5,   # P3等级：1积分 = 1.5元人民币
            'P4': 1.8,   # P4等级：1积分 = 1.8元人民币
            'P5': 2.2,   # P5等级：1积分 = 2.2元人民币
            'P6': 2.6    # P6等级：1积分 = 2.6元人民币
        }
        
        # 创建默认记录
        for level, rate in default_rates.items():
            db_rate = EmployeeLevelRate(level=level, rate=rate)
            db.add(db_rate)
            rates[level] = rate
        
        db.commit()
    else:
        # 从数据库获取现有数据
        for level_rate in level_rates:
            rates[level_rate.level] = level_rate.rate
    
    return rates

def parse_excel_data(df_dict: Dict[str, pd.DataFrame], db: Session = None) -> tuple[List[Dict[str, Any]], List[str]]:
    """解析Excel文件中的薪资数据
    返回：(解析的记录列表, 缺失项目的警告信息列表)
    """
    records = []
    missing_projects_warnings = []
    pending_records_count = 0
    
    # 获取人员等级对应的积分单价
    rates = get_employee_level_rates(db) if db else {}
    
    # 首先解析结算汇总表，获取人员等级信息
    employee_levels = {}
    if '结算汇总' in df_dict:
        summary_df = df_dict['结算汇总']
        for _, row in summary_df.iterrows():
            if pd.isna(row.iloc[0]):  # C列为姓名
                continue
            
            employee_name = str(row.iloc[2])  # C列：姓名
            level = str(row.iloc[3]) if len(row) > 3 else 'P1'  # D列：人员等级
            
            # 验证等级是否有效，默认为P1
            if level not in rates:
                level = 'P1'
            
            employee_levels[employee_name] = level
    
    # 解析作业数据汇总表
    if '作业数据汇总' in df_dict:
        work_df = df_dict['作业数据汇总']
        for _, row in work_df.iterrows():
            if pd.isna(row.iloc[0]):  # A列为空则跳过
                continue
                
            period = str(row.iloc[0])  # A列：结算周期
            project_name = str(row.iloc[2])  # C列：具体项目
            role = str(row.iloc[4])  # E列：角色
            settlement_quantity = float(row.iloc[6]) if not pd.isna(row.iloc[6]) else 0  # G列：结算量
            
            # H列：积分单价（可能为空）
            unit_price = None
            if len(row) > 7 and not pd.isna(row.iloc[7]):
                unit_price = float(row.iloc[7])
            
            # 严格的项目存在性验证
            project_exists = False
            if db is not None:
                from models import Project
                project_info = db.query(Project).filter(
                    Project.period == period,
                    Project.work_item_name == project_name,
                    Project.role == role
                ).first()
                
                if project_info:
                    unit_price = project_info.unit_price
                    project_exists = True
                else:
                    # 记录缺失的项目信息
                    warning_msg = f"未找到项目配置: {period} - {project_name} - {role}"
                    if warning_msg not in missing_projects_warnings:
                        missing_projects_warnings.append(warning_msg)
            else:
                # 如果没有数据库连接，也视为项目不存在
                warning_msg = f"无法验证项目配置: {period} - {project_name} - {role}（数据库连接失败）"
                if warning_msg not in missing_projects_warnings:
                    missing_projects_warnings.append(warning_msg)
            
            # 获取员工姓名
            employee_name = str(row.iloc[5])  # F列：实际人员姓名
            
            # 获取员工等级（从结算汇总表中获取）
            employee_level = employee_levels.get(employee_name, 'P1')  # 默认为P1
            level_rate = rates.get(employee_level, 1.0)  # 获取等级对应的积分单价
            
            # 计算最终结算积分
            settlement_ratio = float(row.iloc[8]) if len(row) > 8 and not pd.isna(row.iloc[8]) else 0  # I列：积分结算比例
            
            # 计算最终结算积分 - 关键逻辑修改
            final_points = 0
            if len(row) > 9 and not pd.isna(row.iloc[9]):
                # J列有值，使用J列的值，但项目必须存在才能计算
                if project_exists:
                    final_points = float(row.iloc[9])  # J列：最终结算积分（已有值）
                else:
                    # 项目不存在，即使J列有值也不能计算，标记为待处理
                    final_points = 0
            elif unit_price is not None and settlement_quantity > 0:
                # J列 = G列 * H列（结算量 * 积分单价）- 项目存在时计算
                if project_exists:
                    final_points = settlement_quantity * unit_price
                else:
                    final_points = 0
            elif settlement_quantity > 0:
                # 如果H列也没有积分单价，使用人员等级对应的单价 - 项目存在时计算
                if project_exists:
                    final_points = settlement_quantity * level_rate
                else:
                    final_points = 0
            else:
                final_points = 0
            
            record = {
                'period': period,
                'department': str(row.iloc[1]),  # B列：部门
                'project': project_name,
                'task_id': str(row.iloc[3]),  # D列：任务ID
                'role': role,
                'employee_name': employee_name,  # F列：实际人员姓名
                'employee_level': employee_level,  # 人员等级
                'settlement_quantity': settlement_quantity,
                'unit_price': unit_price,  # 积分单价
                'settlement_ratio': settlement_ratio,
                'final_points': final_points,
                'quality_deduction': float(row.iloc[10]) if len(row) > 10 and not pd.isna(row.iloc[10]) else 0,  # K列：质量扣分
                'training_days': 0,
                'training_unit_price': 0,
                'training_score': 0,
                'training_settlement': 0,
                'additional_amount': 0,
                'calculation_status': 'completed' if project_exists else 'pending'  # 计算状态：项目存在为completed，不存在为pending
            }
            records.append(record)
    
    # 解析培训表
    if '培训' in df_dict:
        training_df = df_dict['培训']
        training_records = {}
        
        for _, row in training_df.iterrows():
            if pd.isna(row.iloc[0]):
                continue
                
            key = f"{row.iloc[0]}_{row.iloc[3]}"  # 结算周期_人员姓名
            training_records[key] = {
                'training_days': float(row.iloc[5]) if not pd.isna(row.iloc[5]) else 0,  # F列：培训天数
                'training_unit_price': float(row.iloc[6]) if not pd.isna(row.iloc[6]) else 0,  # G列：培训单价
                'training_score': float(row.iloc[7]) if not pd.isna(row.iloc[7]) else 0,  # H列：培训评分
                'training_settlement': float(row.iloc[8]) if not pd.isna(row.iloc[8]) else 0  # I列：培训结算
            }
        
        # 合并培训数据到工作记录
        for record in records:
            key = f"{record['period']}_{record['employee_name']}"
            if key in training_records:
                record.update(training_records[key])
    
    # 解析运营&扣款表
    if '运营&扣款' in df_dict:
        operation_df = df_dict['运营&扣款']
        operation_records = {}
        
        for _, row in operation_df.iterrows():
            if pd.isna(row.iloc[0]):
                continue
                
            key = f"{row.iloc[0]}_{row.iloc[3]}"  # 结算周期_人员姓名
            operation_records[key] = {
                'additional_amount': float(row.iloc[6]) if not pd.isna(row.iloc[6]) else 0  # G列：附加结算金额
            }
        
        # 合并运营数据到工作记录
        for record in records:
            key = f"{record['period']}_{record['employee_name']}"
            if key in operation_records:
                record.update(operation_records[key])
    
    # 计算最终薪资
    for record in records:
        if record['calculation_status'] == 'completed':
            # 只有计算状态为completed时才计算最终薪资
            # 使用人员等级对应的积分单价计算基础薪资
            level_rate = rates.get(record.get('employee_level', 'P1'), 1.0)
            base_salary = record['final_points'] * level_rate  # 基础薪资 = 最终积分 * 人员等级单价
            record['final_salary'] = base_salary + record['training_settlement'] + record['additional_amount']
        else:
            # 状态为pending时，最终薪资为0
            record['final_salary'] = 0
    
    # 统计待处理记录数量
    pending_records_count = sum(1 for record in records if record.get('calculation_status') == 'pending')
    
    # 如果有待处理记录，在警告信息中添加统计
    if pending_records_count > 0:
        missing_projects_warnings.insert(0, f"发现 {pending_records_count} 条记录因项目配置缺失被标记为待处理，需要管理员补充项目设置后才能计算")
    
    return records, missing_projects_warnings

def generate_summary_excel(records: List[Dict[str, Any]]) -> bytes:
    """生成汇总Excel文件"""
    # 按部门和人员汇总数据
    summary_data = {}
    
    for record in records:
        key = f"{record['department']}_{record['employee_name']}"
        if key not in summary_data:
            summary_data[key] = {
                '部门': record['department'],
                '人员姓名': record['employee_name'],
                '结算周期': record['period'],
                '总积分': 0,
                '培训结算': 0,
                '附加金额': 0,
                '最终薪资': 0
            }
        
        summary_data[key]['总积分'] += record['final_points']
        summary_data[key]['培训结算'] += record['training_settlement']
        summary_data[key]['附加金额'] += record['additional_amount']
        summary_data[key]['最终薪资'] += record['final_salary']
    
    # 创建DataFrame
    df = pd.DataFrame(list(summary_data.values()))
    
    # 生成Excel文件
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='薪资汇总', index=False)
    
    return output.getvalue()