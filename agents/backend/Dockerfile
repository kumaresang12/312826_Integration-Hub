# ── Stage 1: Build ────────────────────────────────────────────────────────────
FROM node:20-alpine AS builder

WORKDIR /app

# Install dependencies (including devDependencies needed for tsc)
COPY package.json package-lock.json* ./
RUN npm install

# Copy source and compile TypeScript
COPY tsconfig.json ./
COPY src/ ./src/
RUN npm run build

# ── Stage 2: Production image ─────────────────────────────────────────────────
FROM node:20-alpine AS runner

WORKDIR /app

# Install only production dependencies
COPY package.json package-lock.json* ./
RUN npm install --omit=dev

# Copy compiled JS from builder stage
COPY --from=builder /app/dist ./dist

# Copy skills markdown files (runtime-read by agents)
COPY src/agents/skills ./dist/agents/skills

# Non-root user for security
RUN addgroup -S appgroup && adduser -S appuser -G appgroup
USER appuser

# Port (overridable via env)
EXPOSE 6001

ENV NODE_ENV=production \
    PORT=6001 \
    HOST=0.0.0.0

CMD ["node", "dist/server.js"]
