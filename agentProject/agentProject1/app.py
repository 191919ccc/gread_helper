import os
import sys
import logging

# 设置日志级别
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

logger.info(f"Python version: {sys.version}")
logger.info(f"Current directory: {os.getcwd()}")
logger.info(f"PYTHONPATH: {os.environ.get('PYTHONPATH', '')}")

# 尝试导入必要的库
try:
    from flask import Flask
    logger.info("Flask imported successfully!")
    
    from flask_cors import CORS
    logger.info("Flask-CORS imported successfully!")
    
    import os
    from dotenv import load_dotenv
    logger.info("dotenv imported successfully!")
except Exception as e:
    logger.error(f"Failed to import libraries: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)


# 创建应用工厂函数
def create_app():
    logger.info("Creating app...")
    # 加载环境变量
    load_dotenv()
    logger.info("Environment variables loaded!")
    
    # 创建Flask应用
    app = Flask(__name__)
    logger.info("Flask app created!")
    
    CORS(app)
    logger.info("CORS enabled!")
    
    # 配置应用
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', '123456')
    app.config['UPLOAD_FOLDER'] = os.environ.get('UPLOAD_FOLDER', 'uploads')
    app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max upload size，增加以支持视频文件
    logger.info(f"App config set: {app.config}")

    # 创建上传目录
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    logger.info(f"Upload folder created at: {app.config['UPLOAD_FOLDER']}")

    # 导入路由并注册蓝图
    try:
        logger.info("Importing routes...")
        from routes import bp
        logger.info("Routes imported successfully!")
        
        app.register_blueprint(bp)
        logger.info("Blueprint registered successfully!")
    except Exception as e:
        logger.error(f"Failed to import routes: {e}")
        import traceback
        traceback.print_exc()

    logger.info("App created successfully!")
    return app


# 主程序块
if __name__ == '__main__':
    logger.info("Starting application...")
    try:
        app = create_app()
        logger.info("App created, starting server...")
        app.run(host='0.0.0.0', port=5000, debug=True)
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
