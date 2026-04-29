import time
import random
import string
from datetime import datetime

def generate_order_number(prefix='ORD'):
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_suffix = ''.join(random.choices(string.digits, k=6))
    return f'{prefix}{timestamp}{random_suffix}'

def generate_report_code(prefix='FR'):
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_suffix = ''.join(random.choices(string.digits, k=4))
    return f'{prefix}{timestamp}{random_suffix}'

def generate_user_id():
    timestamp = int(time.time())
    random_suffix = random.randint(1000, 9999)
    return int(f'{timestamp}{random_suffix}')
