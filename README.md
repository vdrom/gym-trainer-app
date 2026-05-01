# Gym Trainer App — Telegram Mini App

Дневник тренировок для тренера и клиентов в Telegram.

## Структура

```
gym-trainer-app/
├── backend/     # FastAPI + PostgreSQL
├── frontend/    # React Telegram Mini App
└── bot/         # Aiogram бот (запускает Mini App)
```

## Быстрый старт

### 1. База данных
Создай PostgreSQL базу данных:
```sql
CREATE DATABASE gymtrainer;
```

### 2. Бэкенд
```bash
cd backend
cp .env.example .env
# Заполни .env:
#   DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/gymtrainer
#   BOT_TOKEN=твой_токен_из_@BotFather
#   WEBAPP_URL=https://твой-домен.com
#   TRAINER_IDS=твой_telegram_id  ← узнай у @userinfobot

pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### 3. Фронтенд
```bash
cd frontend
cp .env.example .env
# VITE_API_URL=https://твой-бэкенд.com

npm install
npm run dev        # разработка
npm run build      # продакшн → папка dist/
```

### 4. Бот
```bash
cd bot
cp ../.env.example .env
pip install -r requirements.txt
python bot.py
```

## Как работает

### Тренер
1. Открывает бота в Telegram → нажимает кнопку
2. Видит список своих клиентов
3. Добавляет клиентов по их Telegram ID
4. Создаёт упражнения с советами по технике, видео (file_id из Telegram) и таймером отдыха
5. Во время тренировки: выбирает клиента → выбирает упражнения → логирует подходы (вес + повторения)
6. Таймер отдыха запускается автоматически после каждого подхода
7. Экран не гаснет во время тренировки (Wake Lock API)

### Клиент
1. Открывает бота → видит свои тренировки
2. Смотрит историю: что делали, сколько подходов, вес и повторения
3. Видит личные рекорды (автоматически обновляются)

## Как узнать Telegram ID клиента
Пусть клиент напишет любое сообщение боту @userinfobot — он ответит с ID.

## Видео для упражнений
1. Отправь видео боту через @BotFather → получишь file_id в ответе
2. Вставь file_id в карточку упражнения

## Деплой на Railway
1. Загрузи репо на GitHub
2. Создай проект на railway.app
3. Добавь PostgreSQL сервис
4. Деплой backend/ с переменными из .env
5. Деплой frontend/ (npm run build → static) или используй Vercel/Netlify
6. Запусти bot.py как отдельный сервис

## Переменные окружения

| Переменная | Где | Описание |
|---|---|---|
| `DATABASE_URL` | backend | postgresql+asyncpg://... |
| `BOT_TOKEN` | backend + bot | Токен от @BotFather |
| `WEBAPP_URL` | backend + bot | URL фронтенда |
| `TRAINER_IDS` | backend | Telegram ID тренеров через запятую |
| `VITE_API_URL` | frontend | URL бэкенда |
