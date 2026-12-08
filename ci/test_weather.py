# Source-level tests for the weather data pipeline (no live network required).
from pathlib import Path

source = Path('app.py').read_text(encoding='utf-8')
compile(source, 'app.py', 'exec')

required = [
    'def describe_aqi(value):',
    'def fetch_weather(city):',
    'air-quality-api.open-meteo.com/v1/air-quality',
    "'forecast_days': 7",
    "'precipitation_probability'",
    "'apparent_temperature'",
    "'us_aqi,pm2_5,pm10'",
    'self.weather_air',
    'self.weather_hours',
    'self.weather_days',
    'self.forecast.setText',
]
for marker in required:
    assert marker in source, f'Missing weather feature: {marker}'

# Verify all AQI bands and the missing-data fallback by extracting the pure helper.
import ast
module = ast.parse(source)
func = next(n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == 'describe_aqi')
namespace = {}
exec(compile(ast.Module(body=[func], type_ignores=[]), 'aqi_subset', 'exec'), namespace)
aqi = namespace['describe_aqi']
assert aqi(None) == 'Chưa có dữ liệu AQI'
assert 'Tốt' in aqi(25)
assert 'Trung bình' in aqi(75)
assert 'nhóm nhạy cảm' in aqi(125)
assert 'Kém' in aqi(175)
assert 'Rất kém' in aqi(250)
assert 'Nguy hại' in aqi(350)
print('PASS: weather forecast fields, AQI bands, Dashboard and floating widget wiring')
