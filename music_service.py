#!/usr/bin/env python3
"""
音乐服务模块
提供音乐搜索和播放功能
"""

import requests
import random
import json
from datetime import datetime
import re

class MusicService:
    """音乐服务类"""
    
    def __init__(self):
        # 初始化音乐服务
        self.api_url = 'https://v2.xxapi.cn/api/randomkuwo'
        # 预定义一些热门音乐作为备选
        self.music_library = [
            {
                'title': '起风了',
                'artist': '买辣椒也用券',
                'url': 'https://music.163.com/song/media/outer/url?id=1330348068.mp3',
                'cover': 'https://p2.music.126.net/diGAyEmpymX8G7JcnElncQ==/109951163699673355.jpg'
            },
            {
                'title': '光年之外',
                'artist': 'G.E.M.邓紫棋',
                'url': 'https://music.163.com/song/media/outer/url?id=441491828.mp3',
                'cover': 'https://p2.music.126.net/fL1JqG9YVnIcVjS4U0bU4w==/109951163088149910.jpg'
            },
            {
                'title': '年少有为',
                'artist': '李荣浩',
                'url': 'https://music.163.com/song/media/outer/url?id=1293886117.mp3',
                'cover': 'https://p2.music.126.net/fL1JqG9YVnIcVjS4U0bU4w==/109951163088149910.jpg'
            },
            {
                'title': '消愁',
                'artist': '毛不易',
                'url': 'https://music.163.com/song/media/outer/url?id=569200212.mp3',
                'cover': 'https://p2.music.126.net/fL1JqG9YVnIcVjS4U0bU4w==/109951163088149910.jpg'
            },
            {
                'title': '成都',
                'artist': '赵雷',
                'url': 'https://music.163.com/song/media/outer/url?id=436514312.mp3',
                'cover': 'https://p2.music.126.net/fL1JqG9YVnIcVjS4U0bU4w==/109951163088149910.jpg'
            }
        ]
    
    def get_random_music(self):
        """随机获取一首音乐"""
        try:
            # 调用用户提供的酷我音乐API
            response = requests.get(self.api_url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if data['code'] == 200 and 'data' in data:
                    # 解析API响应数据
                    music_data = data['data']
                    print(f"酷我音乐API返回数据: {music_data}")
                    
                    # 创建音乐对象
                    music = {
                        'title': music_data.get('name', '未知歌曲'),
                        'artist': music_data.get('singer', '未知歌手'),
                        'url': music_data.get('url', ''),
                        'cover': music_data.get('image', 'https://via.placeholder.com/80x80?text=音乐封面')
                    }
                    
                    # 如果URL不为空，尝试直接使用
                    if music['url']:
                        return music
        except Exception as e:
            print(f"调用音乐API失败: {str(e)}")
        # 如果API调用失败或URL为空，返回备选音乐
        print("使用备选音乐库")
        return random.choice(self.music_library)
    
    def search_music(self, keyword):
        """根据关键词搜索音乐（简化版，实际应该调用音乐API）"""
        # 这里可以集成音乐API，如网易云音乐API、QQ音乐API等
        # 目前使用预定义库进行简单匹配
        matched_music = []
        
        for music in self.music_library:
            if keyword.lower() in music['title'].lower() or keyword.lower() in music['artist'].lower():
                matched_music.append(music)
        
        if matched_music:
            return random.choice(matched_music)
        else:
            # 如果没有匹配到，返回随机音乐
            return self.get_random_music()
    
    def get_music_player_html(self, music_info):
        """生成音乐播放器HTML代码"""
        # 使用本地音频URL
        audio_url = music_info.get('local_url', music_info['url'])
        
        return f'''
<div class="music-player">
    <div class="music-info">
        <div class="music-cover">
            <img src="{music_info['cover']}" alt="{music_info['title']}" onerror="this.src='https://via.placeholder.com/80x80?text=音乐封面'">
        </div>
        <div class="music-details">
            <div class="music-title">{music_info['title']}</div>
            <div class="music-artist">{music_info['artist']}</div>
        </div>
    </div>
    <audio controls class="audio-player">
        <source src="{audio_url}" type="audio/mpeg">
        您的浏览器不支持音频播放
    </audio>
</div>
'''

def get_local_audio_url(music_url):
    """获取本地音频URL"""
    # 直接返回原始URL，不经过本地音频服务器中转
    # 这样可以避免URL格式不兼容的问题
    return music_url

# 创建全局音乐服务实例
music_service = MusicService()

def get_music_response():
    """获取音乐响应"""
    music = music_service.get_random_music()
    
    # 使用本地音频URL
    local_url = get_local_audio_url(music['url'])
    music['local_url'] = local_url
    
    player_html = music_service.get_music_player_html(music)
    
    return {
        'message': player_html,
        'music_info': music
    }