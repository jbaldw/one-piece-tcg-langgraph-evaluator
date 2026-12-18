# Builds src/op_tcg_evaluator/engine/sim.mjs from TheCardGoat's engine at a pinned commit.
# Run from the repo root (PowerShell or Git Bash):
#   docker build -f engine/build.Dockerfile --output type=local,dest=src/op_tcg_evaluator/engine engine
# Only needed when changing engine/runner.ts or upgrading the engine; the result is committed.

FROM node:22-bookworm-slim AS build

RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/*

ARG ENGINE_REPO=https://github.com/TheCardGoat/tcg-engines.git
ARG ENGINE_COMMIT=6de59de1c203827edc1bc6faa1bc6184cd126a5f

# The monorepo holds engines for many games; fetch only One Piece and the shared packages
# it links to. Keeping the repo's own layout lets those relative links resolve unchanged.
WORKDIR /src
RUN git init -q . \
    && git remote add origin "$ENGINE_REPO" \
    && git sparse-checkout set \
        submodules/one-piece \
        submodules/agnostic-simulator/packages/bot-core \
        submodules/agnostic-simulator/packages/engine-core \
        submodules/agnostic-simulator/packages/protocol \
        submodules/agnostic-simulator/packages/typescript-config \
    && git fetch -q --depth 1 --filter=blob:none origin "$ENGINE_COMMIT" \
    && git checkout -q FETCH_HEAD

# Mechanics the pinned engine lacks, then the OP18, EB05, and promo cards its catalog is missing
# (written in engine/cards; see engine/README.md). Each card is registered in its type's index.
COPY patches/ /tmp/patches/
RUN git apply /tmp/patches/*.patch
COPY cards/characters/ /overlay/characters/
COPY cards/events/ /overlay/events/
COPY cards/leaders/ /overlay/leaders/
COPY cards/stages/ /overlay/stages/
RUN for type in characters events leaders stages; do \
        dest=submodules/one-piece/packages/cards/src/cards/$type; \
        for f in /overlay/$type/*.ts; do \
            cp "$f" "$dest/"; \
            case "$f" in *.i18n.ts) continue ;; esac; \
            file=$(basename "$f"); \
            name=$(sed -n 's/^export const \([A-Za-z0-9_]*\):.*/\1/p' "$f" | head -1); \
            grep -q "\"./$file\"" "$dest/index.ts" \
                || echo "export { $name } from \"./$file\";" >> "$dest/index.ts"; \
        done; \
    done

WORKDIR /src/submodules/one-piece
ENV CI=1
RUN corepack enable && pnpm install --frozen-lockfile

# The shared packages sit outside One Piece's pnpm workspace, so pnpm leaves their own
# dependencies uninstalled. Node resolution walks up to this folder to find them.
RUN mkdir /deps && cd /deps && npm init -y > /dev/null \
    && npm install --no-audit --no-fund mutative@1.3.0 zod@4.6.7 \
    && mkdir -p /src/submodules/agnostic-simulator/node_modules/@tcg \
    && cp -r /deps/node_modules/. /src/submodules/agnostic-simulator/node_modules/ \
    && ln -s ../../packages/protocol /src/submodules/agnostic-simulator/node_modules/@tcg/protocol

WORKDIR /src/submodules/one-piece/packages/engine
COPY runner.ts ./
RUN echo "export const ENGINE_COMMIT = \"$ENGINE_COMMIT\";" > engine-version.ts \
    && mkdir /out \
    && node "$(ls -d /src/submodules/one-piece/node_modules/.pnpm/rolldown@*/node_modules/rolldown | head -1)/bin/cli.mjs" \
        runner.ts --format esm --platform node -o /out/sim.mjs \
    && cp /src/LICENSE /out/LICENSE-tcg-engines.txt

FROM scratch
COPY --from=build /out/ /
