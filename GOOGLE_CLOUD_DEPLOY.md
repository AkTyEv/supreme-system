# 🚀 Развертывание на Google Cloud

## Предварительные требования

1. **Google аккаунт** с активной картой (для оплаты)
2. **Google Cloud SDK** - https://cloud.google.com/sdk/docs/install
3. **Docker** (если используете Cloud Run) - https://www.docker.com/

## Шаг 1: Установка Google Cloud SDK

### Windows:
```bash
# Скачайте отсюда: https://dl.google.com/dl/cloudsdk/channels/rapid/GoogleCloudSDKInstaller.exe
# Или через Chocolatey:
choco install google-cloud-sdk
```

### Linux/Mac:
```bash
curl https://sdk.cloud.google.com | bash
exec -l $SHELL
gcloud init
```

## Шаг 2: Инициализация проекта

```bash
# Вход в Google Cloud
gcloud auth login

# Создание нового проекта
gcloud projects create casino-bot-project --name="Casino Bot"

# Установка текущего проекта
gcloud config set project casino-bot-project
```

## Шаг 3: Подготовка переменных окружения

В Google Cloud Console:
1. Перейти в **Secret Manager**
2. Создать секреты:
   - `MAIN_BOT_TOKEN`: ваш токен
   - `ADMIN_BOT_TOKEN`: токен админа
   - `ADMIN_IDS`: ваш ID

Или задать их в `app.yaml`

## Вариант А: Google Cloud Run (Рекомендуемо)

### Шаг 1: Включение APIs
```bash
gcloud services enable run.googleapis.com
gcloud services enable containerregistry.googleapis.com
```

### Шаг 2: Сборка и развертывание образа
```bash
cd C:\Users\theja\telegram-casino-bot

# Сборка Docker образа
gcloud builds submit --tag gcr.io/casino-bot-project/casino-bot

# Развертывание на Cloud Run
gcloud run deploy casino-bot \
  --image gcr.io/casino-bot-project/casino-bot \
  --platform managed \
  --region europe-west1 \
  --no-allow-unauthenticated \
  --memory 512Mi \
  --timeout 3600 \
  --set-env-vars MAIN_BOT_TOKEN=YOUR_TOKEN,ADMIN_BOT_TOKEN=YOUR_TOKEN,ADMIN_IDS=YOUR_ID
```

**Стоимость**: ~$0.40/месяц (если бот активен 1 час в день)

---

## Вариант Б: Google Cloud App Engine (Дешевле)

### Шаг 1: Включение App Engine
```bash
gcloud services enable appengine.googleapis.com
```

### Шаг 2: Инициализация
```bash
gcloud app create --region=europe-west
```

### Шаг 3: Развертывание
```bash
cd C:\Users\theja\telegram-casino-bot

# Отредактируйте app.yaml и установите переменные:
gcloud app deploy app.yaml
```

**Стоимость**: ~$5-11/месяц (включает всегда работающий инстанс)

---

## Вариант В: Google Compute Engine (VM)

Самый дешевый долгосрочный вариант (~$3-5/месяц)

### Шаг 1: Создание VM
```bash
gcloud compute instances create casino-bot \
  --image-family=debian-11 \
  --image-project=debian-cloud \
  --machine-type=e2-micro \
  --zone=europe-west1-b \
  --scopes=default
```

### Шаг 2: Подключение через SSH
```bash
gcloud compute ssh casino-bot --zone=europe-west1-b
```

### Шаг 3: На сервере
```bash
# Обновление пакетов
sudo apt update && sudo apt upgrade -y

# Установка Python и Git
sudo apt install python3-pip git -y

# Клонирование репозитория
git clone https://github.com/ВАШ_АККАУНТ/telegram-casino-bot.git
cd telegram-casino-bot

# Установка зависимостей
pip3 install -r requirements.txt

# Запуск в фоне (используя nohup)
nohup python3 main_bot.py &
nohup python3 admin_bot.py &
```

---

## 🎯 Рекомендация

| Вариант | Стоимость | Сложность | Минусы |
|---------|----------|-----------|--------|
| **Cloud Run** | $0.40/мес | Средняя | Может отключаться |
| **App Engine** | $5-11/мес | Легкая | Дороже для малого использования |
| **Compute Engine** | $3-5/мес | Сложная | Нужна настройка Linux |

**Я рекомендую**: **Cloud Run** - дешево и просто!

---

## Проверка статуса

```bash
# Cloud Run
gcloud run services list

# App Engine
gcloud app describe

# Logs
gcloud logs read --limit 50
```

## Остановка

```bash
# Cloud Run
gcloud run services delete casino-bot

# App Engine
gcloud app versions list
gcloud app versions delete VERSION_ID
```

---

Нужна помощь с конкретным вариантом?
