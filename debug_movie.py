import socketio
import time
import json

# 创建SocketIO客户端
sio = socketio.Client()

# 连接事件处理
@sio.event
def connect():
    print('已连接到服务器')
    # 加入房间
    sio.emit('join_room', {'username': 'debug_user', 'room': 'main_room'})
    
    # 等待加入房间完成
    time.sleep(1)
    
    # 发送测试消息
    test_message = '@电影[https://www.iqiyi.com/v_19rwxj219k.html]'
    print(f'发送消息: {repr(test_message)}')
    
    sio.emit('send_message', {
        'username': 'debug_user',
        'message': test_message,
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
        'at_assistant': False
    })

# 接收新消息事件处理
@sio.event
def new_message(data):
    print('\n=== 收到新消息 ===')
    print(f'消息类型: {data.get("type")}')
    print(f'用户名: {data.get("username")}')
    print(f'时间: {data.get("time")}')
    print(f'消息内容: {data.get("message")}')
    print(f'完整数据: {json.dumps(data, ensure_ascii=False, indent=2)}')
    print('================\n')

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
        time.sleep(5)
        
        sio.disconnect()
        print('\n调试完成！')
        
    except Exception as e:
        print(f'调试失败: {e}')
        import traceback
        traceback.print_exc()