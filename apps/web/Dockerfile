FROM node@sha256:f3690d9da7fcdea20facb2f14f08cbd0f6e442164d8b4bae44f11e850597b48f AS builder

WORKDIR /build

COPY package.json package-lock.json ./

RUN npm ci --include=dev

COPY . .

RUN npm run lint \
    && npm run build

FROM nginxinc/nginx-unprivileged@sha256:f5116ed4606f3eb015dd4a8e28cb9b351476dc0ad4bc6e9f93b19cec130cdf03 AS runtime

COPY nginx.conf /etc/nginx/conf.d/default.conf

COPY --from=builder /build/dist /usr/share/nginx/html

USER 101:101

EXPOSE 8080

ENTRYPOINT ["nginx", "-g", "daemon off;"]
