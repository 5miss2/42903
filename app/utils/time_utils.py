from datetime import datetime, timedelta
from flask import current_app

def format_duration(minutes):
    if minutes < 60:
        return f'{minutes}分钟'
    elif minutes < 1440:
        hours = minutes // 60
        mins = minutes % 60
        if mins == 0:
            return f'{hours}小时'
        return f'{hours}小时{mins}分钟'
    else:
        days = minutes // 1440
        hours = (minutes % 1440) // 60
        if hours == 0:
            return f'{days}天'
        return f'{days}天{hours}小时'

def calculate_cost(start_time, end_time=None, order_type='hourly'):
    if end_time is None:
        end_time = datetime.utcnow()
    
    duration = end_time - start_time
    total_minutes = int(duration.total_seconds() / 60)
    
    hourly_rate = current_app.config.get('HOURLY_RATE', 5.0)
    daily_rate = current_app.config.get('DAILY_RATE', 30.0)
    
    if order_type == 'hourly':
        if total_minutes <= 0:
            return 0.0, 0
        hours = total_minutes / 60
        cost = hours * hourly_rate
        return round(cost, 2), total_minutes
    
    elif order_type == 'daily':
        if total_minutes <= 0:
            return 0.0, 0
        days = (total_minutes + 1439) // 1440
        cost = days * daily_rate
        return round(cost, 2), total_minutes
    
    else:
        return 0.0, total_minutes

def calculate_expected_end_time(start_time, duration_hours, order_type='hourly'):
    if order_type == 'hourly':
        return start_time + timedelta(hours=duration_hours)
    elif order_type == 'daily':
        return start_time + timedelta(days=duration_hours)
    else:
        return start_time + timedelta(hours=duration_hours)

def is_qr_expired(expire_time):
    if expire_time is None:
        return True
    return datetime.utcnow() > expire_time
