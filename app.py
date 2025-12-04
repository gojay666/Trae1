from flask import Flask, render_template, request, redirect, url_for, jsonify, Response
from flask_socketio import SocketIO, emit, join_room, leave_room
from datetime import datetime
import json
import time
import requests
from config import Config
import logging

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config.from_object(Config)
# 配置Socket.IO，优化参数以提高性能
socketio = SocketIO(
    app, 
    cors_allowed_origins="*", 
    debug=False,
    ping_timeout=30,       # 增加ping超时时间
    ping_interval=25,      # 减少ping频率
    engineio_logger=False  # 禁用engineio日志
)

# 存储在线用户信息，格式: {username: {sid: sid, avatar: avatar}} 
online_users = {}
# 存储聊天记录（预留功能）
chat_history = []

# 登录页面
@app.route('/')
def login():
    return render_template('login.html', socket_servers=Config.SOCKET_SERVERS)

# 登录验证
@app.route('/login', methods=['POST'])
def do_login():
    username = request.form.get('username')
    password = request.form.get('password')
    server_id = request.form.get('server')
    
    # 验证输入
    if not username or not password or not server_id:
        return jsonify({"status": "error", "message": "请填写所有必填项"})
    
    # 验证密码
    if password != Config.FIXED_PASSWORD:
        return jsonify({"status": "error", "message": "密码错误，正确密码为：123456"})
    
    # 查找服务器配置
    server_config = None
    for server in Config.SOCKET_SERVERS:
        if server['id'] == server_id:
            server_config = server
            break
    
    if not server_config:
        return jsonify({"status": "error", "message": "选择的服务器不存在"})
    
    return jsonify({"status": "success", "username": username, "server": server_config})

# 聊天室页面
@app.route('/chat')
def chat():
    username = request.args.get('username')
    if not username:
        return redirect(url_for('login'))
    
    # 获取服务器配置（从URL参数中解析）
    server_id = request.args.get('server_id')
    server_name = request.args.get('server_name')
    server_url = request.args.get('server_url')
    
    return render_template('chat.html', username=username, 
                          server_id=server_id, server_name=server_name, server_url=server_url)

# WebSocket事件处理
@socketio.on('connect')
def handle_connect():
    sid = request.sid
    print(f'Client connected: {sid}')

@socketio.on('disconnect')
def handle_disconnect():
    # 查找断开连接的用户
    disconnected_username = None
    sid = request.sid
    for username, user_info in list(online_users.items()):
        if user_info['sid'] == sid:
            logger.info(f'User {username} disconnected')
            disconnected_username = username
            del online_users[username]
            break
    
    if disconnected_username:
        # 准备在线用户列表，包含用户名和头像
        online_users_data = [
            {'username': user, 'avatar': online_users[user]['avatar']}
            for user in online_users
        ]
        
        # 广播用户离开消息
        emit('user_left', {
            'username': disconnected_username,
            'time': datetime.now().strftime('%H:%M:%S'),
            'online_users': online_users_data
        }, broadcast=True)
    
    logger.info('Client disconnected')

@socketio.on('join_room')
def handle_join_room(data):
    username = data['username']
    room = 'main_room'  # 主聊天室
    
    logger.info(f'User {username} joining room {room}, SID: {request.sid}')
    
    # 使用用户名的第一个字符作为头像内容
    avatar_text = username[0] if username else '?'
    
    # 加入房间并存储用户信息
    join_room(room)
    online_users[username] = {
        'sid': request.sid,
        'avatar_text': avatar_text,
        'avatar': avatar_text  # 兼容前端显示
    }
    
    logger.info(f'Online users: {list(online_users.keys())}')
    
    # 准备在线用户列表，包含用户名和头像文本
    online_users_data = [
        {'username': user, 'avatar_text': online_users[user].get('avatar_text', '?'), 'avatar': online_users[user].get('avatar_text', '?')}
        for user in online_users
    ]
    
    # 广播用户加入消息
    emit('user_joined', {
        'username': username,
        'avatar_text': avatar_text,
        'avatar': avatar_text,
        'time': datetime.now().strftime('%H:%M:%S'),
        'online_users': online_users_data
    }, broadcast=True)
    
    # 发送欢迎消息给新用户
    emit('welcome_message', {
        'message': f'欢迎 {username} 加入聊天室！',
        'time': datetime.now().strftime('%H:%M:%S')
    })

@socketio.on('send_message')
def handle_message(data):
    try:
        username = data.get('username')
        message = data.get('message')
        room = 'main_room'
        
        logger.info(f'Received message from {username}: {message}')
        
        # 处理特殊功能（更新为接收5个返回值）
        response_message, is_ai_query, user_question, cmd_type, cmd_data = process_special_commands(message)
        
        # 获取发送者头像文本
        sender_avatar_text = online_users.get(username, {}).get('avatar_text', '?')
        
        # 构建用户消息数据
        user_message_data = {
            'username': username,
            'avatar_text': sender_avatar_text,
            'avatar': sender_avatar_text,  # 兼容前端显示
            'message': message,
            'time': datetime.now().strftime('%H:%M:%S'),
            'type': 'user'
        }
        
        # 广播用户消息
        emit('new_message', user_message_data, broadcast=True)
        
        # 保存到聊天历史
        chat_history.append(user_message_data)
        if len(chat_history) > 100:
            chat_history.pop(0)
        
        # 处理电影iframe嵌入功能
        if cmd_type == 'movie' and cmd_data:
            # 构建解析服务器URL
            parse_server = 'https://jx.m3u8.tv/jiexi/?url='
            iframe_src = parse_server + cmd_data
            
            # 构建包含iframe的消息
            iframe_message = {
                'username': username,
                'avatar_text': sender_avatar_text,
                'avatar': sender_avatar_text,
                'message': f'<iframe src="{iframe_src}" width="400" height="400" frameborder="0" allowfullscreen></iframe>',
                'time': datetime.now().strftime('%H:%M:%S'),
                'type': 'iframe'
            }
            
            # 广播iframe消息
            emit('new_message', iframe_message, broadcast=True)
            chat_history.append(iframe_message)
        
        # 处理音乐播放功能
        elif cmd_type == 'music':
            from music_service import get_music_response
            
            try:
                music_response = get_music_response()
                
                # 构建音乐消息
                music_message = {
                    'username': '音乐助手',
                    'avatar_text': '♪',
                    'avatar': '♪',
                    'message': music_response['message'],
                    'time': datetime.now().strftime('%H:%M:%S'),
                    'type': 'music',
                    'music_info': music_response['music_info']
                }
                
                # 广播音乐消息
                emit('new_message', music_message, broadcast=True)
                chat_history.append(music_message)
                
            except Exception as e:
                logger.error(f'处理音乐功能时出错: {str(e)}')
                error_message = {
                    'username': '系统',
                    'avatar_text': 'S',
                    'avatar': 'S',
                    'message': '抱歉，音乐功能暂时不可用，请稍后重试。',
                    'time': datetime.now().strftime('%H:%M:%S'),
                    'type': 'system'
                }
                emit('new_message', error_message, broadcast=True)
        
        # 处理天气查询功能
        elif cmd_type == 'weather' and cmd_data:
            from weather_service import get_weather_response
            
            try:
                weather_response = get_weather_response(cmd_data)
                
                if weather_response['success']:
                    # 构建天气消息
                    weather_message = {
                        'username': '天气助手',
                        'avatar_text': '🌤️',
                        'avatar': '🌤️',
                        'message': weather_response['message'],
                        'time': datetime.now().strftime('%H:%M:%S'),
                        'type': 'weather',
                        'weather_info': weather_response['weather_info']
                    }
                    
                    # 广播天气消息
                    emit('new_message', weather_message, broadcast=True)
                    chat_history.append(weather_message)
                else:
                    # 天气查询失败，返回错误消息
                    error_message = {
                        'username': '系统',
                        'avatar_text': 'S',
                        'avatar': 'S',
                        'message': weather_response['message'],
                        'time': datetime.now().strftime('%H:%M:%S'),
                        'type': 'system'
                    }
                    emit('new_message', error_message, broadcast=True)
                    
            except Exception as e:
                logger.error(f'处理天气功能时出错: {str(e)}')
                error_message = {
                    'username': '系统',
                    'avatar_text': 'S',
                    'avatar': 'S',
                    'message': '抱歉，天气功能暂时不可用，请稍后重试。',
                    'time': datetime.now().strftime('%H:%M:%S'),
                    'type': 'system'
                }
                emit('new_message', error_message, broadcast=True)
        
        # 处理新闻查询功能
        elif cmd_type == 'news':
            from news_service import get_news_response
            
            try:
                news_response = get_news_response()
                
                if news_response['success']:
                    # 构建新闻消息
                    news_message = {
                        'username': '新闻助手',
                        'avatar_text': '📰',
                        'avatar': '📰',
                        'message': news_response['message'],
                        'time': datetime.now().strftime('%H:%M:%S'),
                        'type': 'news',
                        'news_info': news_response['news_info'],
                        'news_list': news_response['news_list']
                    }
                    
                    # 广播新闻消息
                    emit('new_message', news_message, broadcast=True)
                    chat_history.append(news_message)
                else:
                    # 新闻查询失败，返回错误消息
                    error_message = {
                        'username': '系统',
                        'avatar_text': 'S',
                        'avatar': 'S',
                        'message': news_response['message'],
                        'time': datetime.now().strftime('%H:%M:%S'),
                        'type': 'system'
                    }
                    emit('new_message', error_message, broadcast=True)
                    
            except Exception as e:
                logger.error(f'处理新闻功能时出错: {str(e)}')
                error_message = {
                    'username': '系统',
                    'avatar_text': 'S',
                    'avatar': 'S',
                    'message': '抱歉，新闻功能暂时不可用，请稍后重试。',
                    'time': datetime.now().strftime('%H:%M:%S'),
                    'type': 'system'
                }
                emit('new_message', error_message, broadcast=True)
        
        # 处理小视频功能
        elif cmd_type == 'video':
            from video_service import get_video_response
            
            try:
                video_response = get_video_response()
                
                # 构建视频消息
                video_message = {
                    'username': '视频助手',
                    'avatar_text': '🎬',
                    'avatar': '🎬',
                    'message': video_response['message'],
                    'time': datetime.now().strftime('%H:%M:%S'),
                    'type': 'video',
                    'video_info': video_response['video_info']
                }
                
                # 广播视频消息
                emit('new_message', video_message, broadcast=True)
                chat_history.append(video_message)
                
            except Exception as e:
                logger.error(f'处理视频功能时出错: {str(e)}')
                error_message = {
                    'username': '系统',
                    'avatar_text': 'S',
                    'avatar': 'S',
                    'message': '抱歉，视频功能暂时不可用，请稍后重试。',
                    'time': datetime.now().strftime('%H:%M:%S'),
                    'type': 'system'
                }
                emit('new_message', error_message, broadcast=True)
        
        # 处理AI查询
        elif is_ai_query:
            # 在单独的线程中调用AI API
            socketio.start_background_task(
                call_ai_api_and_broadcast, 
                user_question=user_question
            )
        
        # 处理其他系统消息响应（包括电影功能的错误提示）
        elif response_message:
            system_message_data = {
                'username': '系统',
                'avatar_text': 'S',
                'avatar': 'S',
                'message': response_message,
                'time': datetime.now().strftime('%H:%M:%S'),
                'type': 'system'
            }
            emit('new_message', system_message_data, broadcast=True)
            chat_history.append(system_message_data)
                
    except Exception as e:
        logger.error(f'Error handling message: {str(e)}')
        # 发送错误消息给客户端
        error_message = {
            'username': '系统',
            'avatar_text': 'S',
            'avatar': 'S',
            'message': f'处理消息时出错: {str(e)}',
            'time': datetime.now().strftime('%H:%M:%S'),
            'type': 'system'
        }
        emit('new_message', error_message, broadcast=True)

# 这个函数已经被更新为支持流式响应的版本，旧版本已删除

@socketio.on('get_history')
def handle_get_history():
    # 预留接口，返回聊天历史
    emit('history_response', {
        'message': '历史记录功能正在建设中...',
        'time': datetime.now().strftime('%H:%M:%S'),
        'type': 'system'
    })





def process_special_commands(message):
    """处理特殊命令和@功能"""
    # 处理@成小理功能
    if f'@{Config.AI_ASSISTANT_NAME}' in message:
        # 提取用户的问题内容（去掉@成小理部分）
        user_question = message.replace(f'@{Config.AI_ASSISTANT_NAME}', '').strip()
        return None, True, user_question, None, None
    
    # 处理@电影功能
    if message.startswith('@电影'):
        # 提取URL部分（匹配多种格式）
        import re
        
        # 先清理消息，移除换行符和多余空格
        cleaned_message = message.replace('\n', '').replace('\r', '').strip()
        
        # 匹配@电影[url]格式
        movie_match = re.match(r'@电影\[(.*?)\]', cleaned_message)
        if movie_match:
            movie_url = movie_match.group(1).strip()
            return None, False, None, 'movie', movie_url
        
        # 匹配@电影 url格式（空格分隔）
        space_match = re.match(r'@电影\s+(.*)', cleaned_message)
        if space_match:
            movie_url = space_match.group(1).strip()
            return None, False, None, 'movie', movie_url
        
        # 匹配@电影url格式（直接连接）
        # 改进正则表达式，确保能正确匹配以http或https开头的URL
        direct_match = re.match(r'@电影(https?://[^\s\[\]]+)', cleaned_message)
        if direct_match:
            movie_url = direct_match.group(1).strip()
            if movie_url:
                return None, False, None, 'movie', movie_url
            
        # 如果没有匹配到有效URL，返回错误提示
        return "请使用正确的格式：@电影[视频URL] 或 @电影 视频URL", False, None, None, None
    
    # 处理@音乐一下命令
    if '@音乐一下' in message:
        return None, False, None, 'music', None
    
    # 处理@新闻功能
    if message.strip().startswith('@新闻'):
        return None, False, None, 'news', None
    
    # 处理@天气功能
    if message.strip().startswith('@天气'):
        # 提取城市名称
        import re
        
        # 清理消息
        cleaned_message = message.replace('\n', '').replace('\r', '').strip()
        
        # 匹配@天气[城市]格式
        weather_match = re.match(r'@天气\[(.*?)\]', cleaned_message)
        if weather_match:
            city_name = weather_match.group(1).strip()
            if city_name:
                return None, False, None, 'weather', city_name
        
        # 匹配@天气 城市格式（空格分隔）
        space_match = re.match(r'@天气\s+(.*)', cleaned_message)
        if space_match:
            city_name = space_match.group(1).strip()
            if city_name:
                return None, False, None, 'weather', city_name
        
        # 匹配@天气城市格式（直接连接）
        direct_match = re.match(r'@天气(\S+)', cleaned_message)
        if direct_match:
            city_name = direct_match.group(1).strip()
            if city_name:
                return None, False, None, 'weather', city_name
            
        # 如果没有匹配到有效城市名称，返回错误提示
        return "请使用正确的格式：@天气[城市名称] 或 @天气 城市名称", False, None, None, None
    
    # 处理@小视频功能
    if message.strip().startswith('@小视频'):
        return None, False, None, 'video', None
    
    special_commands = ['@新闻']
    
    # 处理其他特殊命令
    for cmd in special_commands:
        if cmd in message:
            return f'系统提示：{cmd} 功能正在开发中，敬请期待！', False, None, None, None
    
    # 处理@用户
    if '@' in message:
        # 提取@的用户名
        parts = message.split()
        mentioned_users = []
        for part in parts:
            if part.startswith('@') and len(part) > 1:
                mentioned_username = part[1:]
                if mentioned_username in online_users:
                    mentioned_users.append(mentioned_username)
        
        # 如果有@的用户是在线的，返回特殊消息
        if mentioned_users:
            mentioned_info = f"你提到了：{', '.join(mentioned_users)}"
            return mentioned_info, False, None, None, None
    
    # 处理其他特殊命令（如时间、天气等）
    if message.strip().lower() == '时间':
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        return f"当前时间：{current_time}", False, None, None, None
    
    if message.strip().lower() == '天气':
        return "天气晴朗，温度适宜", False, None, None, None
    
    return None, False, None, None, None

def call_ai_api(user_message):
    """
    调用SiliconFlow AI API获取响应
    使用流式传输（SSE）返回响应
    """
    max_retries = 3
    retry_delay = 1  # 初始重试延迟（秒）
    
    for attempt in range(max_retries):
        try:
            logger.info(f"尝试调用SiliconFlow AI API (第{attempt+1}/{max_retries}次)")
            logger.info(f"用户消息: {user_message}")
            
            # 构建SiliconFlow API请求
            payload = {
                "model": Config.AI_MODEL_NAME,
                "messages": [
                    {
                        "role": "user",
                        "content": user_message
                    }
                ],
                "stream": True,  # 启用流式响应
                "temperature": 0.7,  # 保持适当的随机性
                "max_tokens": 2048  # 设置合理的最大token数
            }
            
            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {Config.AI_API_KEY}'
            }
            
            # 配置请求会话，使用连接池提高性能
            with requests.Session() as session:
                # 配置连接池
                adapter = requests.adapters.HTTPAdapter(
                    pool_connections=10,
                    pool_maxsize=10,
                    max_retries=3
                )
                session.mount('http://', adapter)
                session.mount('https://', adapter)
                
                with session.post(
                    Config.AI_API_URL,
                    headers=headers,
                    json=payload,
                    timeout=20,  # 适当减少超时时间
                    stream=True  # 启用流式响应
                ) as response:
                    logger.info(f"SiliconFlow API响应状态码: {response.status_code}")
                
                    if response.status_code == 200:
                        full_response = ""
                        
                        # 处理流式响应
                        for chunk in response.iter_content(chunk_size=None):
                            if chunk:
                                # 解码chunk
                                chunk_str = chunk.decode('utf-8')
                                
                                # 分割SSE事件
                                events = chunk_str.split('\n\n')
                                for event in events:
                                    if not event or event == '\n':
                                        continue
                                        
                                    # 提取数据部分
                                    if event.startswith('data: '):
                                        data_str = event[6:]
                                        if data_str == '[DONE]':
                                            # 只在调试模式下记录结束信息
                                            if app.config['DEBUG']:
                                                logger.info("SiliconFlow API流式响应结束")
                                            continue
                                        
                                        try:
                                            data = json.loads(data_str)
                                            
                                            # 提取内容
                                            if 'choices' in data and data['choices']:
                                                delta = data['choices'][0].get('delta', {})
                                                if 'content' in delta:
                                                    content = delta['content']
                                                    full_response += content
                                                    # 减少日志记录，只在调试模式下记录
                                                    if app.config['DEBUG']:
                                                        logger.debug(f"SiliconFlow API流式响应内容: {content}")
                                                    yield content
                                        except json.JSONDecodeError:
                                            if app.config['DEBUG']:
                                                logger.error(f"无法解析SiliconFlow API响应块: {data_str}")
                                            continue
                                        except Exception as e:
                                            if app.config['DEBUG']:
                                                logger.error(f"处理SiliconFlow API响应块错误: {str(e)}")
                                            continue
                        
                        logger.info(f"SiliconFlow API完整响应: {full_response}")
                        # API调用成功，函数会自然结束
                        return
                    else:
                        logger.error(f"SiliconFlow API请求失败，状态码: {response.status_code}")
                        logger.error(f"响应内容: {response.text}")
        
        except requests.exceptions.Timeout:
            logger.error(f"API请求超时 (第{attempt+1}/{max_retries}次尝试)")
        except requests.exceptions.ConnectionError as e:
            logger.error(f"网络连接错误 (第{attempt+1}/{max_retries}次尝试): {str(e)}")
        except Exception as e:
            logger.error(f"AI API调用错误 (第{attempt+1}/{max_retries}次尝试): {str(e)}")
        
        # 如果不是最后一次尝试，等待一段时间后重试
        if attempt < max_retries - 1:
            if app.config['DEBUG']:
                logger.info(f"等待 {retry_delay} 秒后重试...")
            time.sleep(retry_delay)
            # 重试延迟递增，但不超过最大延迟
            retry_delay = min(retry_delay * 2, 5)  # 最大延迟5秒
        else:
            # 最后一次尝试也失败了
            yield "抱歉，无法连接到AI服务器，请稍后重试"


def call_ai_api_and_broadcast(user_question):
    """
    调用AI API并将响应广播到聊天界面
    """
    # 生成与前端一致的消息ID格式
    timestamp = int(time.time() * 1000)  # 毫秒级时间戳
    message_id = f"ai_thinking_message_{timestamp}"
    
    # 创建AI思考消息
    thinking_message = {
        'username': Config.AI_ASSISTANT_NAME,
        'avatar_text': 'AI',
        'avatar': 'AI',
        'message': '正在思考中...',
        'time': datetime.now().strftime('%H:%M:%S'),
        'type': 'ai_thinking',
        'id': message_id
    }
    
    # 广播思考消息
    socketio.emit('new_message', thinking_message)
    
    # 调用AI API获取响应
    response_chunks = call_ai_api(user_question)
    
    # 构建完整响应消息
    full_response = ""
    ai_message = None  # 初始化ai_message变量
    
    try:
        # 发送响应消息
        for chunk in response_chunks:
            full_response += chunk
            
            # 通过ai_stream_update事件发送流式更新
            socketio.emit('ai_stream_update', {
                'streaming': True,
                'message': full_response,
                'id': message_id
            })
            
            # 移除模拟延迟，提高响应速度
        
        # 如果有响应内容，保存到聊天历史
        if full_response:
            ai_message = {
                'username': Config.AI_ASSISTANT_NAME,
                'avatar_text': 'AI',
                'avatar': 'AI',
                'message': full_response,
                'time': datetime.now().strftime('%H:%M:%S'),
                'type': 'ai'
            }
            chat_history.append(ai_message)
            if len(chat_history) > 100:
                chat_history.pop(0)
        else:
            # 如果没有获取到响应，发送错误消息
            error_message = {
                'username': Config.AI_ASSISTANT_NAME,
                'avatar_text': 'AI',
                'avatar': 'AI',
                'message': '抱歉，暂时无法获取AI响应，请稍后重试。',
                'time': datetime.now().strftime('%H:%M:%S'),
                'type': 'ai'
            }
            socketio.emit('new_message', error_message)
            chat_history.append(error_message)
            if len(chat_history) > 100:
                chat_history.pop(0)
    except Exception as e:
        logger.error(f"处理AI响应时发生错误: {str(e)}")
        # 发送错误消息
        error_message = {
            'username': Config.AI_ASSISTANT_NAME,
            'avatar_text': 'AI',
            'avatar': 'AI',
            'message': f'抱歉，处理AI响应时发生错误: {str(e)}',
            'time': datetime.now().strftime('%H:%M:%S'),
            'type': 'ai'
        }
        socketio.emit('new_message', error_message)
        chat_history.append(error_message)
        if len(chat_history) > 100:
            chat_history.pop(0)

if __name__ == '__main__':
    print("Starting server on http://127.0.0.1:8888")
    socketio.run(app, host='127.0.0.1', port=8888, debug=False)