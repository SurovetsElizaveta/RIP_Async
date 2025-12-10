import requests
import json

url = "http://localhost:8000/api/calculate"
data = {
    "speed_request_id": 12,
    "route_id": 2,
    "distance": 1500.0,
    "delay": 24.0,
    "departure_date": "01.01.2024",  # Теперь с датами!
    "arrival_date": "10.01.2024",    # Теперь с датами!
    "auth_token": "SECRET_ASYNC_TOKEN_DJANGO"
}

print("Отправка запроса с датами...")
print(f"URL: {url}")
print(f"Данные: {json.dumps(data, indent=2)}")

response = requests.post(url, json=data)
print(f"\nСтатус: {response.status_code}")
print(f"Ответ: {response.text}")