import socket
import time

def check_port(host, port):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(2)
    try:
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except Exception as e:
        sock.close()
        return False

# 检查5005端口
is_open = check_port('127.0.0.1', 5005)
print(f"Port 5005 is {'open' if is_open else 'closed'}")

# 如果端口打开，尝试获取响应
if is_open:
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect(('127.0.0.1', 5005))
        sock.send(b'GET / HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n')
        time.sleep(0.5)
        response = sock.recv(1024)
        sock.close()
        print(f"Response received: {response.decode('utf-8', 'ignore')}")
    except Exception as e:
        print(f"Error getting response: {e}")
