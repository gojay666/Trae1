#!/usr/bin/env python3
"""
视频服务模块
提供小视频获取和播放功能
"""

import requests
import random
import json
from datetime import datetime

class VideoService:
    """视频服务类"""
    
    def __init__(self):
        # 初始化视频服务
        self.api_url = 'https://api.yujn.cn/api/xjj.php'
    
    def get_random_video(self):
        """随机获取一个视频，只能使用指定API"""
        # 直接使用API URL作为视频源，因为API返回的是视频文件
        params = {'type': 'video'}
        # 构建完整的视频API URL
        full_url = f"{self.api_url}?type=video"
        
        return {
            'success': True,
            'title': '精彩小视频',
            'url': full_url,
            'cover': 'https://via.placeholder.com/320x180?text=视频封面'
        }
    
    def get_video_player_html(self, video_info):
        """生成视频播放器HTML代码"""
        video_url = video_info['url']
        video_cover = video_info['cover']
        video_title = video_info['title']
        
        return f'''<div class="video-player" style="max-width: 100%; margin: 10px 0;">
    <div class="video-info">
        <div class="video-title" style="font-size: 14px; font-weight: bold; margin-bottom: 5px;">{video_title}</div>
    </div>
    <video controls class="video-element" poster="{video_cover}" style="max-width: 100%; height: auto; max-height: 300px;">
        <source src="{video_url}" type="video/mp4">
        您的浏览器不支持视频播放
    </video>
</div>'''

# 创建全局视频服务实例
video_service = VideoService()

# 测试函数
def get_video_response():
    """获取视频响应，只能使用指定API"""
    try:
        video = video_service.get_random_video()
        player_html = video_service.get_video_player_html(video)
        
        return {
            'success': True,
            'message': player_html,
            'video_info': video
        }
    except Exception as e:
        print(f"获取视频响应失败: {str(e)}")
        return {
            'success': False,
            'message': f"视频API调用失败：{str(e)}",
            'video_info': None
        }
