# Variable reference: Redis (single or Sentinel HA)

Generated from `roles/redis/defaults/main.yml` by `tools/gen_var_docs.py`. Do not edit by hand.
Override any variable with `-e name=value`, `-e @vars.yml` or in `group_vars/`.


## Mode and version

| Variable | Default | Description |
|---|---|---|
| `redis_mode` | `single` | single / ha   (asked by the playbook) |
| `redis_install_source` | `official` | official (packages.redis.io) / distro (OS repositories) |
| `redis_version` | `""` | optional glob pin, e.g. "7.4" (empty = latest) |

## Network / paths

| Variable | Default | Description |
|---|---|---|
| `redis_data_dir` | `/var/lib/redis` |  |
| `redis_port` | `6379` |  |
| `redis_sentinel_port` | `26379` |  |
| `redis_address` | `"{{ ansible_default_ipv4.address }}"` | address other nodes/clients use |
| `redis_bind` | `"{{ '127.0.0.1 -::1' if redis_mode == 'single' else redis_address ~ ' 127.0.0.1' }}"` |  |
| `redis_allowed_cidrs` | `[]` | client CIDRs for 6379 (and 26379 in ha); cluster nodes are added automatically |

## Auth (secret from Vault / extra-vars)

| Variable | Default | Description |
|---|---|---|
| `redis_password` | `""` | requirepass + masterauth + sentinel auth-pass; >= 16 chars when exposed / ha |

## Memory / eviction

| Variable | Default | Description |
|---|---|---|
| `redis_maxmemory_percent` | `60` | of RAM; leaves headroom for fork copy-on-write (RDB/AOF rewrite) |
| `redis_maxmemory_mb` | `0` | 0 = computed from percent |
| `redis_maxmemory_policy` | `noeviction` | noeviction (database) / allkeys-lru / allkeys-lfu (cache) |
| `redis_maxclients` | `10000` |  |

## Persistence

| Variable | Default | Description |
|---|---|---|
| `redis_appendonly` | `true` |  |
| `redis_appendfsync` | `everysec` | always / everysec / no |
| `redis_rdb_save` | `"3600 1 300 100 60 10000"` |  |
| `redis_aof_rewrite_min_size` | `64mb` |  |

## Replication (ha)

| Variable | Default | Description |
|---|---|---|
| `redis_master_name` | `mymaster` |  |
| `redis_repl_backlog_size` | `256mb` |  |
| `redis_min_replicas_to_write` | `0` | 1 = master refuses writes without a replica (safer, but unavailable if replicas die) |
| `redis_min_replicas_max_lag` | `10` |  |
| `redis_sentinel_down_after_ms` | `5000` | Sentinel |
| `redis_sentinel_failover_timeout_ms` | `60000` |  |
| `redis_sentinel_parallel_syncs` | `1` |  |
| `redis_sentinel_rewrite` | `false` | true = re-render sentinel.conf even if already managed (Sentinel then re-discovers state) |

## Misc

| Variable | Default | Description |
|---|---|---|
| `redis_loglevel` | `notice` |  |
| `redis_slowlog_threshold_us` | `10000` |  |
| `redis_io_threads` | `1` | >1 enables threaded I/O (Redis 6+), e.g. 4 on >= 8 vCPU |
| `redis_extra_params` | `{}` | any redis.conf directive, e.g. {notify-keyspace-events: Ex}; written last, wins |

## OS tuning

| Variable | Default | Description |
|---|---|---|
| `redis_tune_sysctl` | `true` |  |
| `redis_tune_thp` | `true` |  |
| `redis_nofile` | `100000` |  |
| `redis_manage_chrony` | `true` |  |
| `redis_manage_firewall` | `true` |  |
| `redis_allow_restart` | `true` |  |
