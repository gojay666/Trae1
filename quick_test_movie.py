import socketio
import time

# 创建SocketIO客户端
sio = socketio.Client()

# 连接事件处理
@sio.event
def connect():
    print('已连接到服务器')
    # 加入房间
    sio.emit('join_room', {'username': 'test_user', 'room': 'main_room'})
    
    # 等待加入房间完成
    time.sleep(1)
    
    # 发送测试消息
    test_messages = [
        '@电影[https://www.iqiyi.com/v_19rwxj219k.html]',
        '@电影 https://v.qq.com/x/cover/mzc00200mc6aznu.html',
        '@电影',  # 无效格式
    ]
    
    for msg in test_messages:
        print(f'\n发送消息: {repr(msg)}')
        sio.emit('send_message', {
            'username': 'test_user',
            'message': msg,
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'at_assistant': False
        })
        time.sleep(2)  # 等待服务器响应

# 接收新消息事件处理
@sio.event
def new_message(data):
    print(f'收到消息:')
    print(f'  类型: {data.get("type")}')
    print(f'  用户: {data.get("username")}')
    print(f'  时间: {data.get("time")}')
    if data.get("type") == 'iframe':
        print(f'  内容: [iframe视频播放器]')
    else:
        print(f'  内容: {data.get("message")[:100]}...' if len(data.get("message", "")) > 100 else f'  内容: {data.get("message")}')

# 断开连接事件处理
@sio.event
def disconnect():
    print('已断开与服务器的连接')

# 运行测试
if __name__ == '__main__':
    try:
        # 连接到服务器
        sio.connect('http://127.0.0.1:8888')
        
        # 等待测试完成
        time.sleep(10)
        
        sio.disconnect()
        print('\n测试完成！')
        
    except Exception as e:
        print(f'测试失败: {e}')
        import traceback
        traceback.print_exc()