<div align="center">

<img src="docs/banner.svg" alt="WeddingOS — планировщик свадьбы и приглашения для гостей" width="100%">

[![Python 3.12](https://img.shields.io/badge/Python-3.12-DD1F55?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Flask 3.1](https://img.shields.io/badge/Flask-3.1-9C9851?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![SQLite](https://img.shields.io/badge/SQLite-embedded-E4911E?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Docker Compose](https://img.shields.io/badge/Docker-Compose-EB7D3D?style=for-the-badge&logo=docker&logoColor=white)](https://docs.docker.com/compose/)
[![License MIT](https://img.shields.io/badge/License-MIT-DD1F55?style=for-the-badge)](LICENSE)

**WeddingOS** — небольшой self-hosted планировщик свадьбы: закрытая админка для организации и красивая публичная страница-приглашение для гостей.

</div>

<p align="center">
  <img src="app/static/invitation-polish/og-invitation.jpg" alt="Превью страницы-приглашения: Анна и Иван, 3 сентября 2027" width="720">
</p>

---

## Возможности

### Планирование

- **Дашборд** — ближайшие задачи, количество гостей и подрядчиков, план и факт бюджета, обратный отсчёт до свадьбы.
- **Гости** — сторона или кем приходится, телефон, RSVP, заметки, проживание (статус, количество человек, даты заезда и выезда), экспорт в Excel.
- **Рассадка** — столы с вместимостью, назначение гостей, номера мест, проверка свободных мест. Отказавшиеся гости не занимают места.
- **Задачи** — статус, срок, ответственный, приоритет, заметки.
- **Подрядчики** — категория, контакты, стоимость, статус, заметки.
- **Бюджет** — план, факт, оплачено, остаток, зона ответственности, заметки.
- **Тайминг** — программа дня по времени; эти же события попадают в приглашение.

### Страница-приглашение

- Публичный предпросмотр `/invitation` и **персональные ссылки** гостей с подписанным токеном.
- Персональное обращение по имени.
- RSVP: «Обязательно приду!» / «К сожалению, не смогу» с CSRF-защитой. Ответ обновляет статус гостя в списке; при отказе место в рассадке освобождается, а гость исключается из расчётов проживания.
- Обратный отсчёт, календарь месяца, программа дня из «Тайминга», место, дресс-код, контакты координаторов и блок трансфера.
- Кнопка добавления события в календарь (`.ics`).
- Отдельная летняя палитра, локальные шрифты Playfair Display и Manrope, адаптивность, анимации с поддержкой `prefers-reduced-motion`, OG/Twitter-карточка ссылки, favicon и иконка для iOS.

### Доступ и безопасность

- Роли `admin`, `editor`, `viewer`.
- Хеширование паролей, CSRF-защита форм, `Secure` / `HttpOnly` / `SameSite=Lax` cookies, ограничение размера запросов.
- CSP и другие security-заголовки; Caddy автоматически получает сертификат Let's Encrypt и перенаправляет HTTP → HTTPS.
- Публичные персональные ссылки подписываются `SECRET_KEY` через `itsdangerous`. Смена `SECRET_KEY` инвалидирует старые ссылки гостей.

### Летняя палитра

| Цвет | Hex | Где используется |
|---|---|---|
| Яркая роза | `#DD1F55` | акценты, кнопки, розовый блок обратного отсчёта |
| Сочный абрикос | `#EB7D3D` | градиенты, карточки, декор |
| Медовый закат | `#E4911E` | подсветки, иллюстрации, мелкие акценты |
| Тёплая олива | `#9C9851` | подвал приглашения, спокойные акценты |

---

## Стек

| Слой | Технологии |
|---|---|
| Backend | Python 3.12, Flask 3.1.2, Flask-SQLAlchemy 3.1.1, Flask-Login, Flask-WTF |
| Данные | SQLite, SQLAlchemy; экспорт в Excel через openpyxl |
| Web-сервер | Gunicorn |
| Фронтенд | Jinja2, Bootstrap 5.3.3, собственные CSS и ванильный JavaScript |
| Инфраструктура | Docker Compose, Caddy 2 (HTTPS, HTTP/2, ACME) |

## Как это работает

```mermaid
flowchart LR
    B["Браузер гостя или организатора"] -->|"HTTPS :443"| C["Caddy<br/>Let's Encrypt · HTTP/1.1 + HTTP/2"]
    C -->|"HTTP app:8000"| A["Flask + Gunicorn<br/>WeddingOS"]
    A --> D[("SQLite<br/>/data/weddingos.db")]
    A -.-> X["openpyxl → XLSX"]
    T["cloudflared<br/>необязательный профиль tunnel"] -.->|"резервный вход"| A
```

Обычный режим — прямое HTTPS-подключение к Caddy. Caddy сам получает и продлевает сертификат для домена из переменной `DOMAIN`. Старый порт `8443` оставлен в `Caddyfile` только как редирект на основной HTTPS-адрес.

## Структура проекта

```text
app/
  __init__.py                  модели, маршруты, фабрика create_app
  invitation_content.py        тексты и данные приглашения (демо-значения)
  static/
    style.css                  летняя тема админки
    invitation.css             стили страницы-приглашения
    invitation.js              обратный отсчёт, reveal-анимации
    invitation-polish/         локальные шрифты, favicon, OG, дополнительные CSS/JS
    countdown.js               обратный отсчёт на дашборде
  templates/                   Jinja2-шаблоны
backup.sh                      резервная копия SQLite через docker compose
docs/banner.svg                баннер для README
Dockerfile
docker-compose.yml
Caddyfile
generate_invitation_assets.py  генератор OG-карточки и иконки (dev)
requirements.txt
wsgi.py
```

---

## Быстрый старт

Нужны Docker Engine и Docker Compose v2, а также VPS с публичным IPv4.

1. **DNS.** Укажите A-запись домена на IP сервера. Для прямой работы с Caddy прокси-слой не нужен — только DNS (DNS only).
2. **Firewall.** Откройте входящие `80/tcp` и `443/tcp`: порт 80 нужен для ACME HTTP-01 и редиректа, 443 — для HTTPS.
3. **Конфигурация.**

   ```bash
   cp .env.example .env
   # отредактируйте .env: DOMAIN, SECRET_KEY, ADMIN_*, WEDDING_DATE, ...
   ```

4. **Запуск.**

   ```bash
   docker compose up -d --build
   docker compose ps
   ```

5. **Вход.** Откройте `https://<ваш-домен>` и войдите под `ADMIN_EMAIL` / `ADMIN_PASSWORD`.

> [!TIP]
> На Linux можно запустить `./backup.sh` для согласованной резервной копии базы. Каталоги `data/` и `backups/` не попадают в Git.

> [!NOTE]
> В `docker-compose.yml` остался необязательный сервис `cloudflared` под профилем `tunnel` — резервный вход для окружений без открытых портов. В обычном режиме он не запускается. Для него нужны `CLOUDFLARE_TUNNEL_TOKEN` и настроенный public hostname в Cloudflare.

---

## Приглашение и персональные ссылки

- `/invitation` — общий предпросмотр без формы RSVP.
- В админке **Гости → Приглашение** в строке гостя открывается его персональная ссылка `/invitation/<подписанный токен>`.
- Гость выбирает «Обязательно приду!» или «К сожалению, не смогу». Ответ сохраняется в существующем поле `Guest.rsvp`; отдельная таблица RSVP не используется.
- При отказе место в рассадке освобождается, гость исключается из сводок проживания и не занимает вместимость столов. При повторном подтверждении место автоматически не возвращается — его нужно назначить заново.
- Если в «Тайминге» нет событий, в приглашении показывается демо-программа из `app/invitation_content.py`.

<details>
<summary><strong>Как перегенерировать OG-карточку приглашения</strong></summary>

<br>

`generate_invitation_assets.py` перерисовывает `og-invitation.jpg` и `apple-touch-icon.png` по текущим именам, дате и площадке из `app/invitation_content.py`.

```bash
pip install pillow numpy
python generate_invitation_assets.py
```

Это dev-утилита. По умолчанию используются системные шрифты Windows Georgia и Segoe UI с кириллицей; пути можно переопределить переменными `OG_FONT_*`. После изменения имён или даты приглашения просто перегенерируйте карточку.

</details>

---

## Переменные окружения

| Переменная | Назначение |
|---|---|
| `DOMAIN` | Домен для Caddy и HTTPS, например `wed.example.com`. |
| `WEDDING_DATE` | Дата свадьбы `YYYY-MM-DD`. |
| `SECRET_KEY` | Секрет для сессий и подписи персональных ссылок. Обязателен, держите в тайне. |
| `ADMIN_NAME`, `ADMIN_EMAIL`, `ADMIN_PASSWORD` | Первый администратор. Пароль — уникальный, от 12 символов. |
| `WEDDING_PUBLIC_URL` | Публичный URL для абсолютных OG/Twitter-ссылок, например `https://wed.example.com`. |
| `WEDDING_NAME_1`, `WEDDING_NAME_2` | Имена пары в приглашении. |
| `WEDDING_TIME`, `WEDDING_END_TIME` | Время начала и окончания для шапки и календаря. |
| `WEDDING_VENUE`, `WEDDING_ADDRESS`, `WEDDING_MAP_URL` | Площадка, адрес и ссылка на карту. |
| `WEDDING_HERO_PHRASE`, `WEDDING_GREETING`, `WEDDING_DRESS_CODE` | Тексты приглашения. |
| `WEDDING_TRANSFER_INFO` | Текст блока о трансфере. |
| `WEDDING_COORDINATOR_1_NAME`, `WEDDING_COORDINATOR_1_PHONE`, `WEDDING_COORDINATOR_2_NAME`, `WEDDING_COORDINATOR_2_PHONE` | Контакты координаторов дня; если не заданы, выводится нейтральный текст. |
| `CLOUDFLARE_TUNNEL_TOKEN` | Только для необязательного профиля `tunnel`. |

Полный пример со значениями-заглушками — в [`.env.example`](.env.example).

---

## Безопасность и резервные копии

> [!WARNING]
> Не коммитьте `.env`, `data/`, `backups/`, дампы БД, приватные ключи и токены. В репозитории хранится только шаблон `.env.example` с заглушками.

- Если реальные `SECRET_KEY` или `ADMIN_PASSWORD` когда-либо попадали в файл, который может стать публичным, смените их. Смена `SECRET_KEY` сломает ранее отправленные персональные ссылки гостей; после смены их нужно перевыпустить.
- Для публичного интернета используйте только HTTPS. В текущей конфигурации Caddy перенаправляет HTTP на HTTPS, а cookies сессии имеют флаг `Secure`.
- Публичная страница приглашения закрыта от индексации (`meta robots noindex`), но персональную ссылку можно переслать любому, у кого она есть. Не публикуйте ссылки в открытых местах.
- `./backup.sh` делает согласованную копию SQLite внутри контейнера через SQLite backup API, кладёт её в `backups/` и удаляет копии старше 21 дня. Храните копии ещё и за пределами VPS.

## Ограничения

- Схема БД обновляется при старте приложения (`db.create_all()` и несколько `ALTER TABLE`); полноценных миграций Alembic пока нет.
- Проект рассчитан на небольшую закрытую группу и один экземпляр приложения. Rate limiting входа, аудит действий и автоматические тесты пока не включены.
- Шрифты Playfair Display и Manrope распространяются по SIL Open Font License; тексты лицензий лежат рядом со шрифтами в `app/static/invitation-polish/fonts/`.

---

<div align="center">

Сделано с любовью для самого тёплого дня лета ♥

**[Лицензия MIT](LICENSE)**

</div>
