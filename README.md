## Учебный проект по курсу **VK Education Web**.  


## Описание проекта

Веб-приложение в формате Q&A-платформы, где пользователи могут создавать вопросы, просматривать популярные вопросы, отвечать на них и взаимодействовать с тегами.

Реализовано:
- Регистрация, авторизация, профили с аватарами
- Вопросы, ответы, теги, пагинация
- Лайки/дизлайки, рейтинг, отметка правильного ответа
- Кэширование популярных тегов и лучших участников (Redis)
- Фоновые и периодические задачи (Celery + Celery Beat)
- Real-time уведомления о новых ответах (Centrifugo)
- Email-уведомления автору вопроса
- Полнотекстовый поиск по вопросам
- Настройка веб-серверов: Gunicorn, Nginx, WSGI-скрипт

## Как запустить проект

### Вариант 1. Локальный запуск (через venv)

1. Убедитесь, что установлен Python версии 3.10 или выше.
2. Создайте виртуальное окружение:

   ```bash
   python -m venv venv
   ```

3. Активируйте его:

   **Windows:**
   ```bash
   venv\Scripts\activate
   ```

   **Mac / Linux:**
   ```bash
   source venv/bin/activate
   ```

4. Установите зависимости:

   ```bash
   pip install -r requirements.txt
   ```

5. Запустите Redis и PostgreSQL (например, через Docker):

   ```bash
   docker run -d --name redis -p 6379:6379 redis:7-alpine
   docker run -d --name postgres -e POSTGRES_DB=appdb -e POSTGRES_USER=appuser -e POSTGRES_PASSWORD=apppass -p 5432:5432 postgres:16-alpine
   ```

6. Создайте файл `.env.local` в корне проекта:

   ```env
   DB_NAME=appdb
   DB_USER=appuser
   DB_PASSWORD=apppass
   DB_HOST=127.0.0.1
   DB_PORT=5432
   REDIS_HOST=127.0.0.1
   REDIS_PORT=6379
   SECRET_KEY=your-secret-key
   DEBUG=1
   ALLOWED_HOSTS=localhost,127.0.0.1
   ```

7. Примените миграции и создайте суперпользователя:

   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```

8. В отдельных терминалах запустите Celery worker и Celery beat:

   ```bash
   celery -A application worker --pool=solo --loglevel=info
   celery -A application beat --loglevel=info
   ```

9. Запустите сервер:

   ```bash
   python manage.py runserver
   ```

10. Откройте приложение в браузере:

    http://127.0.0.1:8000/

### Вариант 2. Запуск через Docker Compose 

1. Убедитесь, что установлен и запущен Docker Desktop.
2. Скопируйте файл окружения:

   ```bash
   cp .env.docker.example .env.docker
   ```

3. При необходимости отредактируйте `.env.docker`.
4. Выполните команду:

   ```bash
   docker compose up --build
   ```

5. Откройте приложение:

   http://127.0.0.1:8000/

### Вариант 3. Запуск стека Nginx + Gunicorn 

1. Убедитесь, что Docker Desktop запущен.
2. Выполните команду:

   ```bash
   docker-compose -f docker-compose.nginx.yml up --build
   ```

3. Откройте приложение:

   http://localhost/ (через Nginx)  
   http://localhost:8000/ (напрямую через Gunicorn)



Откройте http://127.0.0.1:8081/?name=Anna&empty= — отобразятся параметры.

## Реализованные страницы и маршруты

| Маршрут | Описание |
|---|---|
| `/` | Главная страница со списком новых вопросов |
| `/hot/` | Список популярных вопросов |
| `/tag/<tag_name>/` | Список вопросов по выбранному тегу |
| `/question/<question_id>/` | Страница вопроса с ответами |
| `/ask/` | Форма создания вопроса |
| `/search/` | Поиск по заголовку и тексту вопросов |
| `/login/` | Страница входа |
| `/signup/` | Страница регистрации |
| `/profile/` | Настройки профиля |
| `/admin/` | Панель администратора Django |

## Структура проекта

- `manage.py` — утилита управления Django-проектом.
- `requirements.txt` — список зависимостей Python.
- `application/` — настройки проекта (settings, urls, wsgi, celery).
- `core/` — приложение аутентификации и профилей.
- `questions/` — основное приложение (вопросы, ответы, теги, задачи, утилиты).
- `questions/templates/questions/` — HTML-шаблоны.
- `core/static/core/` — CSS, JavaScript и изображения.
- `Dockerfile` — конфигурация Docker-образа.
- `docker-compose.yml` — конфигурация запуска контейнеров.
- `Dockerfile.gunicorn` — образ для Gunicorn.
- `Dockerfile.nginx` — образ для Nginx.
- `docker-compose.nginx.yml` — стек Nginx + Gunicorn + DB + Redis.
- `nginx.conf` — конфигурация Nginx (статика, проксирование, кэш).
- `gunicorn.conf.py` — конфигурация Gunicorn с 2 воркерами.
- `simple_wsgi.py` — простой WSGI-скрипт без Django.
- `.env.docker.example` — пример файла окружения для Docker.
