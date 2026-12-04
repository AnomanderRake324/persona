FROM node:24-bookworm-slim AS build
WORKDIR /web
COPY apps/web/package*.json ./
RUN npm ci --no-fund --no-audit
COPY apps/web ./
ENV API_INTERNAL_URL=http://api:8000 NEXT_TELEMETRY_DISABLED=1 PERSONA_STANDALONE=1
RUN npm run build

FROM node:24-bookworm-slim
WORKDIR /web
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 PORT=3000
COPY --from=build --chown=node:node /web/.next/standalone ./
COPY --from=build --chown=node:node /web/.next/static ./.next/static
COPY --from=build --chown=node:node /web/public ./public
USER node
EXPOSE 3000
CMD ["node","server.js"]
