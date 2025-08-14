# Фоновая задача для сбора статистики и отправки email

from celery import Celery
from redis import Redis
from datetime import datetime, timedelta
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Настройка Celery
celery = Celery('tasks', broker='redis://localhost:6379/0')
redis = Redis(host='localhost', port=6379, db=0)


@celery.task
def generate_and_send_statistics(email):
    """
    Фоновая задача для сбора статистики и отправки на email
    """
    try:
        # Получаем текущий месяц и год
        now = datetime.now()
        month_start = datetime(now.year, now.month, 1)

        # Собираем статистику по всем продавцам
        sellers_stats = []

        # Здесь должна быть логика получения всех продавцов из БД
        sellers = get_all_sellers()  # Предполагаемая функция

        for seller in sellers:
            # Получаем данные для статистики
            sales_count = get_sales_count(seller.id, month_start, now)
            products_count = get_products_count(seller.id)
            shipments_count = get_shipments_count(seller.id, month_start, now)

            sellers_stats.append({
                'seller_name': seller.name,
                'sales_count': sales_count,
                'products_count': products_count,
                'shipments_count': shipments_count
            })

        # Генерируем отчет
        report = generate_statistics_report(sellers_stats, now)

        # Отправляем email
        send_email(email, "Monthly Sales Statistics", report)

    except Exception as e:
        # Логируем ошибки
        print(f"Error generating statistics: {str(e)}")
        raise self.retry(exc=e, countdown=60)


def get_sales_count(seller_id, start_date, end_date):
    """
    Получаем количество продаж для продавца за период
    """
    # Реальная реализация будет зависеть БД
    # Это пример с использованием Redis для кэширования
    cache_key = f"sales_count_{seller_id}_{start_date.date()}_{end_date.date()}"
    cached = redis.get(cache_key)

    if cached:
        return int(cached)

    # Здесь запрос к БД для получения реальных данных
    count = 5

    # Кэшируем результат на 1 час
    redis.setex(cache_key, 3600, str(count))
    return count


def get_products_count(seller_id):
    """
    Получаем количество товаров продавца
    """
    cache_key = f"products_count_{seller_id}"
    cached = redis.get(cache_key)

    if cached:
        return int(cached)

    # Здесь запрос к БД для получения реальных данных
    count = 5

    # Кэшируем результат на 24 часа
    redis.setex(cache_key, 86400, str(count))
    return count


def get_shipments_count(seller_id, start_date, end_date):
    """
    Получаем количество отгрузок для продавца за период
    """
    cache_key = f"shipments_count_{seller_id}_{start_date.date()}_{end_date.date()}"
    cached = redis.get(cache_key)

    if cached:
        return int(cached)

    # Здесь запрос к БД для получения реальных данных
    count = 5

    # Кэшируем результат на 1 час
    redis.setex(cache_key, 3600, str(count))
    return count


def generate_statistics_report(stats, report_date):
    """
    Генерирует HTML отчет со статистикой
    """
    html = f"""
    <html>
    <head>
        <title>Sales Statistics Report for {report_date.strftime('%B %Y')}</title>
    </head>
    <body>
        <h1>Sales Statistics Report for {report_date.strftime('%B %Y')}</h1>
        <table border="1">
            <tr>
                <th>Seller</th>
                <th>Sales Count</th>
                <th>Products Count</th>
                <th>Shipments Count</th>
            </tr>
    """

    for stat in stats:
        html += f"""
            <tr>
                <td>{stat['seller_name']}</td>
                <td>{stat['sales_count']}</td>
                <td>{stat['products_count']}</td>
                <td>{stat['shipments_count']}</td>
            </tr>
        """

    html += """
        </table>
    </body>
    </html>
    """

    return html


def send_email(to_email, subject, content):
    """
    Отправляет email с отчетом
    """
    # Настройки SMTP (замените на свои)
    smtp_server = "smtp.example.com"
    smtp_port = 587
    smtp_user = "noreply@example.com"
    smtp_password = "password"

    # Создаем сообщение
    msg = MIMEMultipart()
    msg['From'] = smtp_user
    msg['To'] = to_email
    msg['Subject'] = subject

    # Добавляем HTML контент
    msg.attach(MIMEText(content, 'html'))

    # Отправляем email
    with smtplib.SMTP(smtp_server, smtp_port) as server:
        server.starttls()
        server.login(smtp_user, smtp_password)
        server.send_message(msg)