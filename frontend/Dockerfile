FROM node:20-alpine

WORKDIR /app

# Установка зависимостей
COPY package*.json ./
RUN npm install

# Копируем код (для production, в dev будет через volume)
COPY . .

# Порт frontend
EXPOSE 8991

# Запуск dev сервера
CMD ["npm", "run", "dev"]
