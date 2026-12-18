FROM node:24-alpine AS build
WORKDIR /app
RUN corepack enable

COPY bigdfrontend/package.json ./
COPY bigdfrontend/pnpm-lock.yaml ./ 
COPY bigdfrontend/pnpm-workspace.yaml ./

RUN pnpm install --frozen-lockfile

COPY bigdfrontend/ ./

RUN pnpm build

FROM node:24-alpine AS runtime
WORKDIR /app
ENV NODE_ENV=production
ENV HOST=0.0.0.0
ENV PORT=3000

COPY --link --from=build /app/.output ./.output
USER node
EXPOSE 3000
CMD ["node", ".output/server/index.mjs"]