# Docker Notes — Index

> Split from a single `docker.md` export into per-topic files. Images that were inline base64 now live as real files in [images/](images/).

- [overview.md](overview.md) — Study outline / phase roadmap (Phase 1–6)

## Fundamentals

- [fundamentals/what-is-docker.md](fundamentals/what-is-docker.md) — What Docker is, virtualization vs. containers, VM vs. Docker, one-container-one-service
- [fundamentals/docker-components.md](fundamentals/docker-components.md) — Dockerfile, Image, Container, Repository relationship; build → run implementation steps
- [fundamentals/docker-engine-architecture.md](fundamentals/docker-engine-architecture.md) — Client / Daemon / Registry, UNIX domain sockets

## CLI

- [cli/build-and-manage-images.md](cli/build-and-manage-images.md) — `docker build`, `docker pull`, `docker images`, `docker rmi`
- [cli/container-lifecycle.md](cli/container-lifecycle.md) — `docker run`, `docker exec`, start/stop/restart, `docker rm`
- [cli/container-inspection.md](cli/container-inspection.md) — `docker ps`, `docker logs`, `docker inspect`, `docker top`

## Dockerfile

- [dockerfile/instructions.md](dockerfile/instructions.md) — `FROM`, `WORKDIR`, `COPY` vs `ADD`, `RUN`, `EXPOSE`, `CMD` vs `ENTRYPOINT`
- [dockerfile/image-layers-and-caching.md](dockerfile/image-layers-and-caching.md) — Layer stack structure, build cache, cache-break ordering, `docker history`
- [dockerfile/distributing-images.md](dockerfile/distributing-images.md) — Tagging strategy, Docker Hub / private registries, push & pull versioning

## Storage & Networking

- [storage-and-networking/data-persistence.md](storage-and-networking/data-persistence.md) — Volumes vs. bind mounts, what belongs in a volume
- [storage-and-networking/networking.md](storage-and-networking/networking.md) — Bridge (default & user-defined), Host, and None network drivers
- [storage-and-networking/bind-mounts-deep-dive.md](storage-and-networking/bind-mounts-deep-dive.md) — Bind mounts in dev-only workflows, named volumes

## Compose

- [compose/compose-manifest.md](compose/compose-manifest.md) — Writing `docker-compose.yml`, services/volumes/networks, common CLI
- [compose/environment-and-dependencies.md](compose/environment-and-dependencies.md) — `.env` files, `depends_on` and its limits
- [compose/healthcheck.md](compose/healthcheck.md) — `HEALTHCHECK`, self-healing with `restart: always` and orchestrators
- [compose/compose-operations.md](compose/compose-operations.md) — `docker compose up/down`, horizontal scaling with `--scale`

## Production & Optimization

- [production/multi-stage-builds.md](production/multi-stage-builds.md) — Builder stage vs. final stage, why layers can't be "un-deleted"
- [production/minimal-base-images.md](production/minimal-base-images.md) — Slim/Alpine base images, minimizing attack surface
- [production/buildkit-features.md](production/buildkit-features.md) — Parallel compilation, `--mount=type=cache`
- [production/security-hardening.md](production/security-hardening.md) — Non-root `USER`, image vulnerability scanning (Trivy), runtime secret injection
- [production/resource-management-and-logging.md](production/resource-management-and-logging.md) — CPU/RAM limits, log rotation, log routing to aggregators (Loki/ELK)

## Reference

- [reference/notes.md](reference/notes.md) — Misc tips: rebuild-after-code-change, container paths, volume paths
- [reference/compose-examples.md](reference/compose-examples.md) — Worked Compose examples (Redis, Postgres)
- [reference/compiled-vs-interpreted.md](reference/compiled-vs-interpreted.md) — Compiled vs. interpreted languages, why Python still needs a Docker build step
