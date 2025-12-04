# 配置文件

class Config:
    # WebSocket服务器地址配置
    SOCKET_SERVERS = [
        {"id": "server1", "name": "本地服务器1", "url": "ws://localhost:8888/socket.io"},
        {"id": "server2", "name": "本地服务器2", "url": "ws://localhost:5001/socket.io"},
        {"id": "server3", "name": "公网服务器", "url": "http://ippfoceuz8w1.ngrok.xiaomiqiu123.top"}
    ]
    
    # 固定密码
    FIXED_PASSWORD = "123456"
    
    # 应用配置
    SECRET_KEY = "your-secret-key"
    DEBUG = True
    
    # AI API配置
    AI_API_KEY = "sk-eihjcuurzpkhiyzwyzrtsgarzunokbfgrpphxfcrozwtrmqr"
    AI_MODEL_NAME = "Qwen/Qwen2.5-7B-Instruct"
    AI_API_URL = "https://api.siliconflow.cn/v1/chat/completions"
    AI_ASSISTANT_NAME = "成小理"
    
    # 天气API配置
    QWEATHER_API_KEY = "YOUR_QWEATHER_KEY"  # 和风天气API密钥
    OPENWEATHER_API_KEY = "YOUR_OPENWEATHER_KEY"  # OpenWeatherMap API密钥
    XXAPI_KEY = "e9103cc2e7a1408d"  # 新的天气API密钥
    
    # 新闻API配置
    NEWS_API_KEY = "YOUR_NEWSAPI_KEY"  # NewsAPI密钥
    TIANAPI_KEY = "YOUR_TIANAPI_KEY"  # 天行数据API密钥
    