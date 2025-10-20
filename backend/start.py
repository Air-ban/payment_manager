import uvicorn
from init_db import init_database

if __name__ == "__main__":
    # 初始化数据库
    print("正在初始化数据库...")
    init_database()
    print("数据库初始化完成")
    
    # 启动服务
    print("正在启动FastAPI服务...")
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )