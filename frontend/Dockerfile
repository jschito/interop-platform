FROM node:22-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
# No VITE_* build args: the SPA talks to /api on its own origin, so there is no
# API URL to bake in and the same image works in dev, staging and production.
RUN npm run build

FROM nginx:1.29-alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
# Included from several blocks of nginx.conf; see that file for why it is not
# simply inline.
COPY nginx-security-headers.conf /etc/nginx/security-headers.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
