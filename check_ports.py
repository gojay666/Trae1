import socket

print('检查端口占用情况...')
ports = [8888, 9999, 5001, 5005]

for port in ports:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    result = s.connect_ex(('localhost', port))
    status = '已占用' if result == 0 else '可用'
    print(f'端口 {port}: {status}')
    s.close()