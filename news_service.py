"""
新闻服务模块
提供热点新闻查询功能
"""

import requests
import json
from datetime import datetime, timedelta
import logging
from config import Config

logger = logging.getLogger(__name__)

class NewsService:
    """新闻服务类"""
    
    def __init__(self):
        # 新闻API配置
        self.news_apis = [
            {
                'name': 'QQSUU新闻API',
                'url': 'https://api.qqsuu.cn/api/dm-bulletin',
                'key_param': None,  # 新API不需要密钥
                'key_value': None,
                'params': {},  # 新API不需要额外参数
                'response_parser': self._parse_qqsuu_response
            }
        ]
        
        # 模拟新闻数据（当API不可用时使用）
        self.mock_news_data = [
            {
                'title': '人工智能技术取得重大突破，助力产业升级',
                'description': '最新研究显示，AI技术在多个领域实现突破性进展。',
                'source': '科技日报',
                'published_at': datetime.now().strftime('%Y-%m-%d %H:%M'),
                'url': '#'
            },
            {
                'title': '新能源汽车销量持续增长，市场前景广阔',
                'description': '随着环保意识提升，新能源汽车市场迎来爆发式增长。',
                'source': '经济参考报',
                'published_at': datetime.now().strftime('%Y-%m-%d %H:%M'),
                'url': '#'
            },
            {
                'title': '5G网络建设加速推进，覆盖范围不断扩大',
                'description': '全国5G基站建设进度超预期，用户体验显著提升。',
                'source': '通信世界',
                'published_at': datetime.now().strftime('%Y-%m-%d %H:%M'),
                'url': '#'
            },
            {
                'title': '数字经济成为经济增长新引擎',
                'description': '数字化转型助力传统产业升级，创造新的增长点。',
                'source': '人民日报',
                'published_at': datetime.now().strftime('%Y-%m-%d %H:%M'),
                'url': '#'
            },
            {
                'title': '健康中国行动持续推进，全民健康水平提升',
                'description': '医疗卫生服务体系不断完善，居民健康素养显著提高。',
                'source': '健康报',
                'published_at': datetime.now().strftime('%Y-%m-%d %H:%M'),
                'url': '#'
            },
            {
                'title': '乡村振兴战略成效显著，农村面貌焕然一新',
                'description': '农村基础设施不断完善，农民生活水平持续提升。',
                'source': '农民日报',
                'published_at': datetime.now().strftime('%Y-%m-%d %H:%M'),
                'url': '#'
            },
            {
                'title': '文化产业发展迅速，文化自信不断增强',
                'description': '优秀传统文化得到传承创新，文化产业蓬勃发展。',
                'source': '文化报',
                'published_at': datetime.now().strftime('%Y-%m-%d %H:%M'),
                'url': '#'
            },
            {
                'title': '教育现代化加快推进，教育质量稳步提升',
                'description': '教育改革不断深化，教育公平取得新进展。',
                'source': '教育报',
                'published_at': datetime.now().strftime('%Y-%m-%d %H:%M'),
                'url': '#'
            },
            {
                'title': '生态环境保护成效显著，绿色发展理念深入人心',
                'description': '生态文明建设扎实推进，生态环境质量持续改善。',
                'source': '环境报',
                'published_at': datetime.now().strftime('%Y-%m-%d %H:%M'),
                'url': '#'
            },
            {
                'title': '科技创新引领高质量发展',
                'description': '创新驱动发展战略深入实施，科技实力显著增强。',
                'source': '科技日报',
                'published_at': datetime.now().strftime('%Y-%m-%d %H:%M'),
                'url': '#'
            }
        ]
    
    def get_hot_news(self):
        """
        获取热点新闻
        
        Returns:
            dict: 新闻响应字典
        """
        # 首先尝试使用API获取实时新闻
        api_result = self._get_news_from_api()
        if api_result:
            return api_result
        
        # 如果API不可用，使用模拟数据
        return self._create_success_response(self.mock_news_data)
    
    def _get_news_from_api(self):
        """从API获取新闻信息"""
        for api_config in self.news_apis:
            try:
                # 构建请求参数
                params = api_config['params'].copy()
                if api_config['key_param'] and api_config['key_value']:
                    params[api_config['key_param']] = api_config['key_value']
                
                # 发送请求
                response = requests.get(api_config['url'], params=params, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    # 使用对应的解析器解析响应
                    news_list = api_config['response_parser'](data)
                    if news_list:
                        return self._create_success_response(news_list)
                
            except requests.exceptions.Timeout:
                logger.warning(f"{api_config['name']} API请求超时")
            except requests.exceptions.ConnectionError:
                logger.warning(f"无法连接到{api_config['name']} API")
            except Exception as e:
                logger.error(f"调用{api_config['name']} API时出错: {str(e)}")
        
        return None
    
    def _parse_qqsuu_response(self, data):
        """解析QQSUU新闻API响应"""
        try:
            if data.get('code') == 200 and data.get('msg') == 'success':
                news_items = data.get('data', {}).get('list', [])
                news_list = []
                for item in news_items[:10]:  # 取前10条
                    news_list.append({
                        'title': item.get('title', '无标题'),
                        'description': item.get('digest', '无描述'),
                        'source': '新闻头条',  # 新API没有提供来源字段
                        'published_at': item.get('mtime', ''),
                        'url': '#'  # 新API没有提供原文链接
                    })
                return news_list
        except Exception as e:
            logger.error(f"解析QQSUU新闻API响应时出错: {str(e)}")
        return None
    
    def _create_success_response(self, news_list):
        """创建成功响应"""
        return {
            'success': True,
            'news_info': news_list,  # 用于app.py
            'news_list': news_list,   # 用于前端模板chat.html，保持兼容性
            'count': len(news_list),
            'message': f'获取到{len(news_list)}条热点新闻'
        }
    
    def _create_error_response(self, error_message):
        """创建错误响应"""
        return {
            'success': False,
            'error': error_message,
            'message': f'获取新闻信息失败: {error_message}'
        }

def get_news_response():
    """
    获取新闻响应的便捷函数
    
    Returns:
        dict: 新闻响应字典
    """
    service = NewsService()
    return service.get_hot_news()