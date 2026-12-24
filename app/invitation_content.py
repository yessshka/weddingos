import os


# Демонстрационные тексты и данные публичной страницы-приглашения WeddingOS.
# Значения можно переопределить переменными окружения (например, в .env)
# или изменить здесь под свою свадьбу.
INVITATION = {
    'partner_one': os.getenv('WEDDING_NAME_1', 'Анна'),
    'partner_two': os.getenv('WEDDING_NAME_2', 'Иван'),
    'wedding_time': os.getenv('WEDDING_TIME', '15:00'),
    'wedding_end_time': os.getenv('WEDDING_END_TIME', '23:00'),
    'venue_name': os.getenv('WEDDING_VENUE', 'Летняя веранда'),
    'venue_address': os.getenv('WEDDING_ADDRESS', 'Город, улица, дом'),
    'venue_map_url': os.getenv('WEDDING_MAP_URL', ''),
    'contact_name': os.getenv('WEDDING_CONTACT_NAME', 'Координатор'),
    'contact_phone': os.getenv('WEDDING_CONTACT_PHONE', ''),
    'hero_phrase': os.getenv(
        'WEDDING_HERO_PHRASE',
        'Приглашаем вас разделить с нами самый тёплый день лета',
    ),
    'greeting': os.getenv(
        'WEDDING_GREETING',
        'Мы очень ждём этот день и будем счастливы разделить его с вами — '
        'самыми близкими и дорогими людьми.',
    ),
    'dress_code': os.getenv(
        'WEDDING_DRESS_CODE',
        'Будем счастливы, если вы поддержите нашу летнюю палитру. '
        'Достаточно одной яркой детали — платка, галстука, украшения или букета.',
    ),
    # Эта программа показывается, только если раздел «Тайминг» в WeddingOS пуст.
    'fallback_program': [
        {
            'start_time': '14:30',
            'end_time': '15:00',
            'duration_minutes': 30,
            'title': 'Сбор гостей',
            'location': 'Welcome-зона',
            'responsible': '',
            'description': 'Знакомимся, обнимаемся и настраиваемся на праздник.',
        },
        {
            'start_time': '15:00',
            'end_time': '16:00',
            'duration_minutes': 60,
            'title': 'Церемония',
            'location': '',
            'responsible': '',
            'description': 'Самый трогательный момент этого дня.',
        },
        {
            'start_time': '16:30',
            'end_time': '18:00',
            'duration_minutes': 90,
            'title': 'Банкет',
            'location': '',
            'responsible': '',
            'description': 'Время вкусной еды, тёплых слов и улыбок.',
        },
        {
            'start_time': '21:00',
            'end_time': '22:00',
            'duration_minutes': 60,
            'title': 'Завершение вечера',
            'location': '',
            'responsible': '',
            'description': 'Финальный танец и самые тёплые объятия.',
        },
    ],
}


PALETTE = [
    {'slug': 'berry', 'name': 'Яркая роза', 'code': '#DD1F55'},
    {'slug': 'papaya', 'name': 'Сочный абрикос', 'code': '#EB7D3D'},
    {'slug': 'honey', 'name': 'Медовый закат', 'code': '#E4911E'},
    {'slug': 'olive', 'name': 'Тёплая олива', 'code': '#9C9851'},
]
