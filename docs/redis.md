# Redis (single server or replication + Sentinel)

Playbook: `playbooks/redis_install.yml` · Role: `roles/redis` · Groups: `[redis]` (data nodes), `[redis_sentinel]` (HA only)

## Modes (asked when you start the playbook)

| Mode | Inventory | Result |
|---|---|---|
| `single` | 1 host in `[redis]` | One Redis on `127.0.0.1` |
| `ha` | 2+ hosts in `[redis]`, 3 or 5 in `[redis_sentinel]` (can be the same hosts) | First host = master, others = replicas. **Sentinel** watches them and promotes a replica if the master dies |

Skip the question with `-e redis_mode=single|ha`.

## What you get

- Redis from `packages.redis.io` (set `redis_install_source=distro` to use the OS package).
- Your settings in `redis-managed.conf`, included by **one** `include` line; the packaged `redis.conf` is not rewritten.
- Memory limit calculated from RAM (60% by default, room for fork copy-on-write), eviction policy, AOF + RDB persistence.
- OS tuning: `vm.overcommit_memory=1`, `somaxconn`, THP off, limits; firewall for 6379 and 26379.
- In HA: password everywhere (`requirepass`, `masterauth`, Sentinel `auth-pass`).

## Quick start: single

```bash
ansible-playbook playbooks/redis_install.yml -e redis_mode=single
```

## Quick start: HA (3 hosts)

Inventory:

```ini
[redis]
rd-01 ansible_host=10.0.0.31
rd-02 ansible_host=10.0.0.32
rd-03 ansible_host=10.0.0.33

[redis_sentinel]
rd-01
rd-02
rd-03
```

Secret in Vault: `redis_password` (16+ characters, required in HA).

```bash
ansible-playbook playbooks/redis_install.yml -e redis_mode=ha -e @secrets.yml --ask-vault-pass \
  -e '{"redis_allowed_cidrs":["10.0.1.0/24"]}'
```

Check:

```bash
redis-cli -a "$REDIS_PASSWORD" -h 10.0.0.31 info replication
redis-cli -p 26379 -a "$REDIS_PASSWORD" sentinel master <master-name>   # name = redis_master_name
```

## Important to understand

- After the first run **Sentinel decides who is master**. A later playbook run does **not** reset the topology: `replicaof` is only written on the first configuration and `sentinel.conf` is only rendered if it has no `ANSIBLE-MANAGED` marker.
- To force the Sentinel config to be rewritten: `-e redis_sentinel_rewrite=true`.
- Use `redis_maxmemory_policy: allkeys-lru` (or `allkeys-lfu`) when Redis is a **cache**; keep `noeviction` when it is a **database**.

## Most used variables

| Variable | Default | Meaning |
|---|---|---|
| `redis_install_source` | `official` | `official` or `distro` |
| `redis_version` | latest | Version pin, e.g. `"7.4"` |
| `redis_password` | empty | Password (Vault) |
| `redis_allowed_cidrs` | `[]` | Client networks |
| `redis_maxmemory_percent` | `60` | % of RAM for data |
| `redis_maxmemory_policy` | `noeviction` | Eviction policy |
| `redis_appendonly` | `true` | AOF persistence |

Full list: [reference/redis-variables.md](reference/redis-variables.md).

## Tags and rollback

Tags: `packages`, `os_tuning`, `firewall`, `configure`, `sentinel`, `service`, `rollback`.

```bash
ansible-playbook playbooks/redis_install.yml --tags rollback -e redis_mode=ha
```

Stops Redis and Sentinel and removes this role's config and tuning. Data files and packages stay.
