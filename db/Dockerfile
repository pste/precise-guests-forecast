FROM node:24-alpine

WORKDIR /app

COPY package.json ./
RUN npm install

COPY . .

# Esegue le migrations e termina (container one-shot)
CMD ["npm", "run", "migrate"]
