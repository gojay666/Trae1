#!/usr/bin/env python3
"""
本地音频服务器
提供音乐文件的本地访问，支持在聊天界面内直接播放
"""

from flask import Flask, send_file, request
import requests
import os
import tempfile
from urllib.parse import urlparse
import threading
import time

app = Flask(__name__)

# 音频文件缓存目录
AUDIO_CACHE_DIR = os.path.join(tempfile.gettempdir(), 'music_cache')
if not os.path.exists(AUDIO_CACHE_DIR):
    os.makedirs(AUDIO_CACHE_DIR)

def download_audio(url, filename):
    """下载音频文件到本地缓存"""
    try:
        # 检查文件是否已存在
        filepath = os.path.join(AUDIO_CACHE_DIR, filename)
        if os.path.exists(filepath):
            return filepath
        
        # 下载音频文件
        response = requests.get(url, stream=True, timeout=30)
        response.raise_for_status()
        
        # 保存到本地
        with open(filepath, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        print(f"音频文件已下载: {filename}")
        return filepath
        
    except Exception as e:
        print(f"下载音频文件失败: {e}")
        return None

def get_filename_from_url(url):
    """从URL生成文件名"""
    parsed = urlparse(url)
    # 使用URL的路径部分作为文件名
    path = parsed.path
    if path:
        # 提取文件名部分
        filename = os.path.basename(path)
        if not filename or filename == '/':
            # 如果没有文件名，使用URL的哈希值
            import hashlib
            filename = hashlib.md5(url.encode()).hexdigest() + '.mp3'
        return filename
    else:
        # 使用URL的哈希值作为文件名
        import hashlib
        return hashlib.md5(url.encode()).hexdigest() + '.mp3'

@app.route('/audio/<path:audio_id>')
def serve_audio(audio_id):
    """提供音频文件服务"""
    try:
        # 从音频ID解析原始URL
        # 这里我们使用简单的映射，实际应该使用数据库或配置文件
        audio_urls = {
            '1330348068': 'https://music.163.com/song/media/outer/url?id=1330348068.mp3',
            '441491828': 'https://music.163.com/song/media/outer/url?id=441491828.mp3',
            '1293886117': 'https://music.163.com/song/media/outer/url?id=1293886117.mp3',
            '461347998': 'https://music.163.com/song/media/outer/url?id=461347998.mp3',
            '536099160': 'https://music.163.com/song/media/outer/url?id=536099160.mp3',
            '496869422': 'https://music.163.com/song/media/outer/url?id=496869422.mp3',
            '569200212': 'https://music.163.com/song/media/outer/url?id=569200212.mp3',
            '436514312': 'https://music.163.com/song/media/outer/url?id=436514312.mp3'
        }
        
        original_url = audio_urls.get(audio_id)
        if not original_url:
            return "Audio not found", 404
        
        # 生成文件名并下载
        filename = get_filename_from_url(original_url)
        filepath = download_audio(original_url, filename)
        
        if filepath and os.path.exists(filepath):
            # 设置正确的MIME类型
            return send_file(filepath, mimetype='audio/mpeg')
        else:
            return "Audio download failed", 500
            
    except Exception as e:
        print(f"音频服务错误: {e}")
        return "Internal server error", 500

@app.route('/health')
def health_check():
    """健康检查"""
    return "Audio server is running"

def get_local_audio_url(music_url):
    """获取本地音频URL"""
    # 从音乐URL中提取ID
    import re
    match = re.search(r'id=(\d+)', music_url)
    if match:
        audio_id = match.group(1)
        return f"http://localhost:9999/audio/{audio_id}"
    return music_url  # 如果无法提取ID，返回原始URL

def start_server():
    """启动服务器"""
    print("启动音频服务器...")
    app.run(host='0.0.0.0', port=9999, debug=False, threaded=True)

if __name__ == '__main__':
    start_server()