import sqlite3

# 连接数据库
conn = sqlite3.connect('salary.db')
cursor = conn.cursor()

# 查询样本数据
cursor.execute("SELECT period, employee_name, department, employee_level, final_points FROM salary_records WHERE period='8月' AND department='自动驾驶' LIMIT 3")
results = cursor.fetchall()

print('样本数据:')
for row in results:
    print(f'周期: {row[0]}, 员工: {row[1]}, 部门: {row[2]}, 等级: {row[3]}, 积分: {row[4]}')

# 查询最终汇总数据
cursor.execute("""
    SELECT 
        period,
        employee_name,
        department,
        COALESCE(employee_level, 'P1') as employee_level,
        SUM(final_points) as total_points
    FROM salary_records 
    WHERE period='8月' AND department='自动驾驶'
    GROUP BY period, employee_name, department, COALESCE(employee_level, 'P1')
""")

summary_data = cursor.fetchall()
print("\n最终汇总数据:")
for row in summary_data:
    total_points = row[4]
    level_rate = {'P1': 1.0, 'P2': 1.3, 'P3': 1.6, 'P4': 1.9, 'P5': 2.2, 'P6': 2.6}.get(row[3], 1.0)
    final_price = total_points * level_rate
    print(f"周期: {row[0]}, 员工: {row[1]}, 部门: {row[2]}, 等级: {row[3]}, 总积分: {total_points}, 最终价格: ¥{final_price}")

conn.close()