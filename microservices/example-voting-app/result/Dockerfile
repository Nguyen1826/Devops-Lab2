FROM node:22-slim AS base

# add curl for healthcheck
RUN apt-get update && apt-get upgrade -y && \
    apt-get install -y --no-install-recommends curl tini && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /usr/local/app

COPY package*.json ./

RUN npm ci && \
 npm cache clean --force && \
 mv /usr/local/app/node_modules /node_modules

COPY . .
ENV PORT=4000

FROM base AS dev
# Development tooling stays out of the production image.
RUN npm install -g nodemon
USER node

FROM base AS test
USER node
RUN node --test tests/percentages.test.cjs

FROM node:22-slim AS final
USER root
RUN apt-get update && apt-get upgrade -y && \
    apt-get install -y --no-install-recommends tini && \
    rm -rf /var/lib/apt/lists/* /usr/local/lib/node_modules /root/.npm /opt/yarn* && \
    rm -f /usr/local/bin/npm /usr/local/bin/npx /usr/local/bin/corepack /usr/local/bin/yarn /usr/local/bin/yarnpkg
WORKDIR /usr/local/app
COPY --from=base /node_modules /node_modules
COPY --from=base /usr/local/app /usr/local/app

USER node
ENV PORT=4000
EXPOSE 4000

ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["node", "server.js"]
