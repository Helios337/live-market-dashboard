# Build the app into static assets, then serve them with nginx.
# The previous version ran the Vite dev server in production, which is
# neither stable nor safe for deployment.
FROM node:20-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:1.27-alpine
COPY --from=build /app/dist /usr/share/nginx/html
# Template is rendered by the nginx entrypoint (envsubst) so BACKEND_API_KEY
# can be injected at runtime without rebuilding the image.
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
