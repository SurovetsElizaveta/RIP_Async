# views.py в Django сервисе
from datetime import datetime
import time
import random
import requests
from concurrent import futures
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

executor = futures.ThreadPoolExecutor(max_workers=5)

CALLBACK_URL = "http://localhost:8080/api/async/result"
AUTH_TOKEN = "SECRET_ASYNC_TOKEN_DJANGO"

def calculate_ship_speed_with_dates(route_data):
    """
    Расчет скорости контейнеровоза с использованием дат
    Формула как в Go сервисе:
    travel_hours = arrival_date - departure_date - delay
    speed_kmh = distance / travel_hours
    speed_knots = speed_kmh / 1.852
    """
    delay_seconds = 5 + random.random() * 5
    time.sleep(delay_seconds)
    
    speed_request_id = route_data.get("speed_request_id")
    route_id = route_data.get("route_id")
    distance = route_data.get("distance", 1000.0)
    delay = route_data.get("delay", 0.0)
    departure_date_str = route_data.get("departure_date")
    arrival_date_str = route_data.get("arrival_date")
    
    ship_speed = 0
    success = True
    message = "Расчет завершен успешно"
    
    try:
        departure_date = datetime.strptime(departure_date_str, "%d.%m.%Y")
        arrival_date = datetime.strptime(arrival_date_str, "%d.%m.%Y")
            
        travel_seconds = (arrival_date - departure_date).total_seconds()
        travel_hours = travel_seconds / 3600.0 - delay
            
        if travel_hours <= 0:
            ship_speed = 0
            success = False
            message = f"Некорректное время в пути: {travel_hours:.2f} часов"
        else:
            speed_kmh = distance / travel_hours
            ship_speed = speed_kmh / 1.852  # Переводим в узлы
            ship_speed = int(ship_speed)
                
    except ValueError as e:
        success = False
        message = f"Ошибка парсинга дат: {str(e)}"
        ship_speed = 0
    except Exception as e:
        success = False
        message = f"Ошибка расчета: {str(e)}"
        ship_speed = 0
        
    return {
        "success": success,
        "calculated_speed": float(ship_speed),
        "speed_request_id": speed_request_id,
        "route_id": route_id,
        "message": message
    }

def callback_to_main_service(task):
    """Отправка результата в основной Go сервис"""
    try:
        result = task.result()
        print(f"Результат расчета: {result}")
        
        payload = {
            "success": result["success"],
            "calculated_speed": result["calculated_speed"],
            "speed_request_id": result["speed_request_id"],
            "route_id": result["route_id"],
            "auth_token": AUTH_TOKEN,
            "message": result["message"]
        }
        
        try:
            response = requests.post(
                CALLBACK_URL,
                json=payload,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            print(f"Результат отправлен в Go, статус: {response.status_code}")
        except Exception as e:
            print(f"Ошибка отправки в Go: {e}")
            
    except Exception as e:
        print(f"Ошибка в колбэке: {e}")

@api_view(['POST'])
def calculate_route_speed(request):
    """Основной endpoint для запуска расчета с датами"""
    print("=" * 50)
    print(f"Получен запрос от Go сервиса: {request.data}")
    print("=" * 50)
    
    required_fields = ["speed_request_id", "route_id", "distance", "delay", "auth_token"]
    
    for field in required_fields:
        if field not in request.data:
            print(f"Отсутствует поле: {field}")
            return Response(
                {"error": f"Отсутствует поле: {field}"},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    if request.data["auth_token"] != AUTH_TOKEN:
        print("Неверный токен авторизации")
        return Response(
            {"error": "Неверный токен авторизации"},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    task = executor.submit(calculate_ship_speed_with_dates, request.data)
    task.add_done_callback(callback_to_main_service)
    
    print(f"Задача запущена для speed_request_id={request.data['speed_request_id']}, route_id={request.data['route_id']}")
    
    return Response(
        {
            "status": "accepted",
            "message": "Расчет скорости запущен в фоновом режиме",
            "speed_request_id": request.data["speed_request_id"],
            "route_id": request.data["route_id"],
            "has_dates": "departure_date" in request.data and "arrival_date" in request.data,
            "estimated_time": "5-10 секунд"
        },
        status=status.HTTP_202_ACCEPTED
    )

@api_view(['GET'])
def health_check(request):
    """Endpoint для проверки работоспособности"""
    return Response({
        "status": "healthy",
        "service": "async-ship-speed-calculator",
        "timestamp": time.time(),
        "endpoint": "/api/calculate",
        "expects_fields": ["speed_request_id", "route_id", "distance", "delay", "auth_token", "departure_date", "arrival_date"]
    })