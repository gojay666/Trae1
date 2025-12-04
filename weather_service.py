"""
天气服务模块
提供城市天气查询功能
"""

import requests
import json
from datetime import datetime
import logging
import re
from config import Config

logger = logging.getLogger(__name__)

class WeatherService:
    """天气服务类"""
    
    def __init__(self):
        # 天气API配置
        self.weather_apis = [
            {
                'name': 'wttr.in',
                'url': 'https://wttr.in/',
                'key_param': '',  # 这个API不需要key
                'key_value': '',
                'city_param': '',  # 直接在URL中拼接城市名
                'response_parser': self._parse_wttr_response,
                'headers': {
                    'User-Agent': 'curl/7.68.0'
                }
            },
            {
                'name': '和风天气',
                'url': 'https://devapi.qweather.com/v7/weather/now',
                'key_param': 'key',
                'key_value': Config.QWEATHER_API_KEY,
                'city_param': 'location',
                'response_parser': self._parse_qweather_response
            },
            {
                'name': 'OpenWeatherMap',
                'url': 'https://api.openweathermap.org/data/2.5/weather',
                'key_param': 'appid',
                'key_value': Config.OPENWEATHER_API_KEY,
                'city_param': 'q',
                'response_parser': self._parse_openweather_response
            }
        ]
        
        # 模拟天气数据（当API不可用时使用）
        self.mock_weather_data = {
            '北京': {
                'city': '北京',
                'weather': '晴',
                'temperature': '25',
                'humidity': '45',
                'wind': '东南风 3级',
                'update_time': datetime.now().strftime('%H:%M')
            },
            '上海': {
                'city': '上海',
                'weather': '多云',
                'temperature': '28',
                'humidity': '65',
                'wind': '东风 2级',
                'update_time': datetime.now().strftime('%H:%M')
            },
            '广州': {
                'city': '广州',
                'weather': '阵雨',
                'temperature': '30',
                'humidity': '75',
                'wind': '南风 1级',
                'update_time': datetime.now().strftime('%H:%M')
            },
            '深圳': {
                'city': '深圳',
                'weather': '雷阵雨',
                'temperature': '29',
                'humidity': '80',
                'wind': '西南风 2级',
                'update_time': datetime.now().strftime('%H:%M')
            },
            '杭州': {
                'city': '杭州',
                'weather': '阴',
                'temperature': '26',
                'humidity': '60',
                'wind': '北风 1级',
                'update_time': datetime.now().strftime('%H:%M')
            }
        }
        
        # 城市气候特征映射
        self.city_climate = {
            '北京': {'type': '温带季风', 'temp_range': (-10, 35), 'humidity_range': (20, 80)},
            '上海': {'type': '亚热带季风', 'temp_range': (0, 38), 'humidity_range': (50, 90)},
            '广州': {'type': '亚热带季风', 'temp_range': (5, 40), 'humidity_range': (60, 95)},
            '深圳': {'type': '亚热带季风', 'temp_range': (8, 38), 'humidity_range': (65, 95)},
            '杭州': {'type': '亚热带季风', 'temp_range': (0, 38), 'humidity_range': (50, 90)},
            '成都': {'type': '亚热带季风', 'temp_range': (0, 35), 'humidity_range': (60, 90)},
            '重庆': {'type': '亚热带季风', 'temp_range': (5, 40), 'humidity_range': (70, 95)},
            '武汉': {'type': '亚热带季风', 'temp_range': (-5, 38), 'humidity_range': (50, 90)},
            '南京': {'type': '亚热带季风', 'temp_range': (-5, 38), 'humidity_range': (50, 90)},
            '西安': {'type': '温带季风', 'temp_range': (-10, 38), 'humidity_range': (30, 80)},
            '天津': {'type': '温带季风', 'temp_range': (-10, 35), 'humidity_range': (30, 80)},
            '沈阳': {'type': '温带季风', 'temp_range': (-20, 32), 'humidity_range': (40, 85)},
            '哈尔滨': {'type': '温带季风', 'temp_range': (-30, 30), 'humidity_range': (50, 85)},
            '昆明': {'type': '亚热带高原', 'temp_range': (5, 28), 'humidity_range': (50, 85)},
            '拉萨': {'type': '高原山地', 'temp_range': (-15, 25), 'humidity_range': (20, 70)},
            '乌鲁木齐': {'type': '温带大陆', 'temp_range': (-25, 35), 'humidity_range': (20, 60)}
        }
    
    def get_weather(self, city_name):
        """
        获取城市天气信息
        
        Args:
            city_name (str): 城市名称
            
        Returns:
            dict: 天气信息字典
        """
        if not city_name or not city_name.strip():
            return self._create_error_response('请输入城市名称')
        
        city_name = city_name.strip()
        
        # 首先尝试使用API获取实时天气
        api_result = self._get_weather_from_api(city_name)
        if api_result:
            return api_result
        
        # 如果API不可用，使用模拟数据
        logger.info("天气API不可用，使用模拟数据")
        return self._get_mock_weather(city_name)
    
    def _get_mock_weather(self, city_name):
        """获取模拟天气数据"""
        if city_name in self.mock_weather_data:
            return self._create_success_response(self.mock_weather_data[city_name])
        else:
            # 对于不在模拟数据中的城市，生成更真实的模拟天气
            return self._create_success_response(self._generate_realistic_weather(city_name))
    
    def _generate_realistic_weather(self, city_name):
        """生成更真实的模拟天气数据"""
        import random
        from datetime import datetime
        
        # 获取当前月份
        current_month = datetime.now().month
        
        # 根据城市气候特征生成天气
        if city_name in self.city_climate:
            climate = self.city_climate[city_name]
            temp_range = climate['temp_range']
            humidity_range = climate['humidity_range']
            
            # 根据季节调整温度范围
            if current_month in [12, 1, 2]:  # 冬季
                temperature = random.randint(max(temp_range[0], -15), min(temp_range[1], 15))
            elif current_month in [3, 4, 5]:  # 春季
                temperature = random.randint(max(temp_range[0], 5), min(temp_range[1], 25))
            elif current_month in [6, 7, 8]:  # 夏季
                temperature = random.randint(max(temp_range[0], 20), min(temp_range[1], 40))
            else:  # 秋季
                temperature = random.randint(max(temp_range[0], 10), min(temp_range[1], 30))
            
            # 根据季节和气候类型生成天气状况
            weather_types = self._get_seasonal_weather(current_month, climate['type'])
            weather = random.choice(weather_types)
            
            # 根据天气状况调整湿度和风力
            humidity = random.randint(humidity_range[0], humidity_range[1])
            if weather in ['晴', '多云']:
                humidity = max(humidity - 10, humidity_range[0])
            elif weather in ['雨', '阵雨', '雷阵雨', '暴雨']:
                humidity = min(humidity + 15, humidity_range[1])
            
            wind_speeds = ['微风', '1级', '2级', '3级', '4级', '5级']
            wind_directions = ['北风', '东北风', '东风', '东南风', '南风', '西南风', '西风', '西北风']
            wind = f"{random.choice(wind_directions)} {random.choice(wind_speeds)}"
            
        else:
            # 对于未知城市，使用通用逻辑
            if current_month in [12, 1, 2]:  # 冬季
                temperature = random.randint(-10, 10)
                weather = random.choice(['晴', '多云', '阴', '小雪'])
            elif current_month in [6, 7, 8]:  # 夏季
                temperature = random.randint(25, 38)
                weather = random.choice(['晴', '多云', '阴', '阵雨', '雷阵雨'])
            else:  # 春秋季
                temperature = random.randint(10, 28)
                weather = random.choice(['晴', '多云', '阴', '小雨'])
            
            humidity = random.randint(40, 80)
            wind_speeds = ['微风', '1级', '2级', '3级']
            wind_directions = ['北风', '东北风', '东风', '东南风', '南风', '西南风', '西风', '西北风']
            wind = f"{random.choice(wind_directions)} {random.choice(wind_speeds)}"
        
        return {
            'city': city_name,
            'weather': weather,
            'temperature': str(temperature),
            'humidity': str(humidity),
            'wind': wind,
            'update_time': datetime.now().strftime('%H:%M'),
            'note': '（模拟数据）'
        }
    
    def _get_seasonal_weather(self, month, climate_type):
        """根据季节和气候类型获取可能的天气状况"""
        if climate_type == '温带季风':
            if month in [12, 1, 2]:  # 冬季
                return ['晴', '多云', '阴', '小雪', '雾']
            elif month in [3, 4, 5]:  # 春季
                return ['晴', '多云', '阴', '小雨', '扬沙']
            elif month in [6, 7, 8]:  # 夏季
                return ['晴', '多云', '阴', '阵雨', '雷阵雨', '暴雨']
            else:  # 秋季
                return ['晴', '多云', '阴', '小雨', '雾']
        elif climate_type == '亚热带季风':
            if month in [12, 1, 2]:  # 冬季
                return ['晴', '多云', '阴', '小雨']
            elif month in [3, 4, 5]:  # 春季
                return ['晴', '多云', '阴', '小雨', '中雨']
            elif month in [6, 7, 8]:  # 夏季
                return ['晴', '多云', '阴', '阵雨', '雷阵雨', '暴雨', '台风']
            else:  # 秋季
                return ['晴', '多云', '阴', '小雨']
        elif climate_type == '亚热带高原':
            return ['晴', '多云', '阴', '小雨']
        elif climate_type == '高原山地':
            return ['晴', '多云', '阴', '小雪', '雨夹雪']
        elif climate_type == '温带大陆':
            if month in [12, 1, 2]:  # 冬季
                return ['晴', '多云', '阴', '小雪', '大雪']
            else:
                return ['晴', '多云', '阴', '小雨']
        else:
            return ['晴', '多云', '阴', '小雨']
    
    def _get_weather_from_api(self, city_name):
        """
        从API获取天气信息
        """
        for api_config in self.weather_apis:
            try:
                # 构建请求URL和参数
                if api_config['name'] == '余烬API':
                    # 余烬API特殊处理，直接在URL中拼接中文城市名
                    url = f"{api_config['url']}?city={city_name}"
                    params = None
                    logger.info(f"调用{api_config['name']} API，URL: {url}")
                elif api_config['name'] == 'wttr.in':
                    # wttr.in API特殊处理，直接在URL中拼接城市名并添加格式参数
                    url = f"{api_config['url']}{city_name}?format=j1"
                    params = None
                    logger.info(f"调用{api_config['name']} API，URL: {url}")
                else:
                    # 其他API使用params参数
                    url = api_config['url']
                    params = {
                        api_config['city_param']: city_name
                    }
                    
                    # 只有当key_param不为空时才添加key参数
                    if api_config['key_param']:
                        params[api_config['key_param']] = api_config['key_value']
                    
                    logger.info(f"调用{api_config['name']} API，URL: {url}，参数: {params}")
                
                # 构建请求头
                headers = api_config.get('headers', {})
                
                # 发送请求
                response = requests.get(url, params=params, headers=headers, timeout=10)
                
                logger.info(f"{api_config['name']} API响应状态码: {response.status_code}")
                logger.info(f"{api_config['name']} API响应内容: {response.text}")
                
                if response.status_code == 200:
                    # 尝试解析为JSON，如果失败则返回HTML内容
                    try:
                        data = response.json()
                        logger.info(f"{api_config['name']} API响应JSON: {data}")
                    except json.JSONDecodeError:
                        # 如果不是JSON响应，直接传递响应文本
                        data = response.text
                        logger.info(f"{api_config['name']} API响应非JSON: {data}")
                        
                    # 使用对应的解析器解析响应
                    weather_info = api_config['response_parser'](data)
                    logger.info(f"{api_config['name']} API解析结果: {weather_info}")
                    
                    if weather_info:
                        weather_info['city'] = city_name
                        weather_info['update_time'] = datetime.now().strftime('%H:%M')
                        return self._create_success_response(weather_info)
                
            except requests.exceptions.Timeout:
                logger.warning(f"{api_config['name']} API请求超时")
            except requests.exceptions.ConnectionError:
                logger.warning(f"无法连接到{api_config['name']} API")
            except Exception as e:
                logger.error(f"调用{api_config['name']} API时出错: {str(e)}")
        
        return None
    
    def _parse_qweather_response(self, data):
        """解析和风天气API响应"""
        try:
            if data.get('code') == '200':
                now_data = data.get('now', {})
                return {
                    'weather': now_data.get('text', '未知'),
                    'temperature': now_data.get('temp', '未知'),
                    'humidity': now_data.get('humidity', '未知'),
                    'wind': f"{now_data.get('windDir', '')} {now_data.get('windScale', '')}级"
                }
        except Exception as e:
            logger.error(f"解析和风天气响应时出错: {str(e)}")
        return None
    
    def _parse_openweather_response(self, data):
        """解析OpenWeatherMap API响应"""
        try:
            if data.get('cod') == 200:
                weather_data = data.get('weather', [{}])[0]
                main_data = data.get('main', {})
                wind_data = data.get('wind', {})
                
                return {
                    'weather': weather_data.get('description', '未知'),
                    'temperature': str(int(main_data.get('temp', 0) - 273.15)),  # 开尔文转摄氏度
                    'humidity': str(main_data.get('humidity', '未知')),
                    'wind': f"风速 {wind_data.get('speed', '未知')} m/s"
                }
        except Exception as e:
            logger.error(f"解析OpenWeatherMap响应时出错: {str(e)}")
        return None
    
    def _parse_wttr_response(self, data):
        """
        解析wttr.in API的响应
        """
        try:
            # wttr.in返回JSON格式数据
            import json
            if isinstance(data, str):
                data = json.loads(data)
                
            if isinstance(data, dict) and 'current_condition' in data:
                current = data['current_condition'][0]
                
                # 天气描述英文转中文
                weather_desc = current.get('weatherDesc', [''])[0]
                weather_dict = {
                    'Sunny': '晴',
                    'Clear': '晴',
                    'Partly cloudy': '多云',
                    'Cloudy': '多云',
                    'Overcast': '阴',
                    'Mist': '雾',
                    'Fog': '雾',
                    'Rain': '雨',
                    'Drizzle': '小雨',
                    'Light rain': '小雨',
                    'Moderate rain': '中雨',
                    'Heavy rain': '大雨',
                    'Thunderstorm': '雷阵雨',
                    'Snow': '雪',
                    'Light snow': '小雪',
                    'Moderate snow': '中雪',
                    'Heavy snow': '大雪'
                }
                weather = weather_dict.get(weather_desc, weather_desc)
                
                # 改进风力信息格式
                wind_dir = current.get('windDir16Point', '')
                wind_speed = current.get('windspeedKmph', '')
                if wind_dir and wind_speed:
                    wind = f"{wind_dir}风 {wind_speed}公里/小时"
                elif wind_speed:
                    wind = f"{wind_speed}公里/小时"
                else:
                    wind = "未知"
                
                return {
                    'city': '',  # wttr.in返回中没有中文城市名
                    'weather': weather,
                    'temperature': current.get('temp_C', ''),
                    'humidity': current.get('humidity', ''),
                    'wind': wind,
                    'update_time': current.get('localObsDateTime', '')
                }
            else:
                logger.warning(f"wttr.in API响应格式错误: {data}")
                return None
        except Exception as e:
            logger.error(f"解析wttr.in API响应时出错: {e}", exc_info=True)
            return None
    
    def _parse_xxapi_response(self, data):
        """解析新天气API响应"""
        try:
            if data.get('code') == 200:
                weather_data = data.get('data', {})
                city = weather_data.get('city', '')
                
                if weather_data and city:
                    # 获取今日天气数据
                    today_data = weather_data.get('data', [])[0] if weather_data.get('data') else {}
                    
                    # 获取实时天气数据
                    real_time_weather = today_data.get('real_time_weather', [])[0] if today_data.get('real_time_weather') else {}
                    
                    return {
                        'city': city,
                        'weather': real_time_weather.get('weather', ''),
                        'temperature': real_time_weather.get('temperature', ''),
                        'humidity': real_time_weather.get('humidity', ''),
                        'wind': f"{real_time_weather.get('wind_dir', '')} {real_time_weather.get('wind_speed', '')}m/s",
                        'update_time': real_time_weather.get('time', ''),
                        'high_temp': today_data.get('high_temp', ''),
                        'low_temp': today_data.get('low_temp', ''),
                        'weather_from': today_data.get('weather_from', ''),
                        'weather_to': today_data.get('weather_to', ''),
                        'wind_from': today_data.get('wind_from', ''),
                        'wind_level_from': today_data.get('wind_level_from', ''),
                        'wind_level_to': today_data.get('wind_level_to', ''),
                        'wind_to': today_data.get('wind_to', ''),
                        'real_time_list': today_data.get('real_time_weather', [])[:8]  # 获取未来24小时的8个时间点
                    }
        except Exception as e:
            logger.error(f"解析新天气API响应时出错: {str(e)}")
        return None
    
    def _create_success_response(self, weather_info):
        """创建成功响应"""
        return {
            'success': True,
            'weather_info': weather_info,
            'message': self._format_weather_message(weather_info)
        }
    
    def _create_error_response(self, error_message):
        """创建错误响应"""
        return {
            'success': False,
            'error': error_message,
            'message': f'获取天气信息失败: {error_message}'
        }
    
    def _format_weather_message(self, weather_info):
        """格式化天气消息"""
        note = weather_info.get('note', '')
        return (
            f"🌤️ {weather_info['city']}天气情况 {note}\n"
            f"天气：{weather_info['weather']}\n"
            f"温度：{weather_info['temperature']}°C\n"
            f"湿度：{weather_info['humidity']}%\n"
            f"风力：{weather_info['wind']}\n"
            f"更新时间：{weather_info['update_time']}"
        )

def get_weather_response(city_name):
    """
    获取天气响应的便捷函数
    
    Args:
        city_name (str): 城市名称
        
    Returns:
        dict: 天气响应字典
    """
    service = WeatherService()
    return service.get_weather(city_name)