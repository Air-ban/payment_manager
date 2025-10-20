import sqlite3

# 连接数据库
conn = sqlite3.connect('salary.db')
cursor = conn.cursor()

# 更新员工等级为P1
cursor.execute("UPDATE salary_records SET employee_level = 'P1' WHERE employee_name = 'nan' OR employee_name = '张忠宝'")
conn.commit()

print(f'Updated {cursor.rowcount} records')

# 验证更新
cursor.execute("SELECT employee_name, employee_level FROM salary_records WHERE employee_name IN ('nan', '张忠宝') LIMIT 5")
results = cursor.fetchall()
print("\n验证更新结果:")
for row in results:
    print(f"员工: {row[0]}, 等级: {row[1]}")

conn.close()