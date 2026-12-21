# Variable reference: ClickHouse (single or HA)

Generated from `roles/clickhouse/defaults/main.yml` by `tools/gen_var_docs.py`. Do not edit by hand.
Override any variable with `-e name=value`, `-e @vars.yml` or in `group_vars/`.


## Mode and version

| Variable | Default | Description |
|---|---|---|
| `clickhouse_mode` | `single` | single / ha   (asked by the playbook) |
| `clickhouse_channel` | `lts` | lts / stable |
| `clickhouse_version` | `""` | optional glob pin, e.g. "24.8" (empty = latest in channel) |

## Paths / network

| Variable | Default | Description |
|---|---|---|
| `clickhouse_data_dir` | `/var/lib/clickhouse` |  |
| `clickhouse_keeper_dir` | `/var/lib/clickhouse-keeper` |  |
| `clickhouse_address` | `"{{ ansible_default_ipv4.address }}"` | address other nodes use to reach this host |
| `clickhouse_listen_host` | `"{{ '127.0.0.1' if clickhouse_mode == 'single' else '0.0.0.0' }}"` |  |
| `clickhouse_tcp_port` | `9000` |  |
| `clickhouse_http_port` | `8123` |  |
| `clickhouse_interserver_port` | `9009` |  |
| `clickhouse_keeper_port` | `9181` |  |
| `clickhouse_keeper_raft_port` | `9234` |  |
| `clickhouse_prometheus_enable` | `true` |  |
| `clickhouse_prometheus_port` | `9363` |  |
| `clickhouse_timezone` | `UTC` |  |
| `clickhouse_allowed_cidrs` | `[]` | CIDRs allowed to reach client ports (native/http/prometheus). Cluster nodes are added automatically. |

## Users (secrets from Vault / extra-vars, never in git)

| Variable | Default | Description |
|---|---|---|
| `clickhouse_admin_user` | `admin` |  |
| `clickhouse_admin_password` | `""` | plaintext, hashed with sha256 before it is written |
| `clickhouse_admin_password_sha256` | `""` | or give the hex hash directly |
| `clickhouse_admin_networks` | `"{{ ['127.0.0.1', '::1'] + clickhouse_allowed_cidrs }}"` |  |

## HA

| Variable | Default | Description |
|---|---|---|
| `clickhouse_cluster_name` | `main` |  |
| `clickhouse_replicas_per_shard` | `0` | 0 = all data nodes are replicas of ONE shard |
| `clickhouse_interserver_user` | `interserver` |  |
| `clickhouse_interserver_password` | `""` | required in ha |
| `clickhouse_cluster_secret` | `""` | required in ha (cluster <secret>) |

## Server settings (memory values auto-sized from RAM unless set)

| Variable | Default | Description |
|---|---|---|
| `clickhouse_max_server_memory_ratio` | `0.8` |  |
| `clickhouse_max_connections` | `4096` |  |
| `clickhouse_max_concurrent_queries` | `100` |  |
| `clickhouse_mark_cache_bytes` | `0` | 0 = min(5GiB, 5% RAM) |
| `clickhouse_background_pool_size` | `0` | 0 = clamp(vcpus, 16, 64) |
| `clickhouse_max_table_size_to_drop` | `53687091200` | 50GB, protects against accidental DROP |
| `clickhouse_max_partition_size_to_drop` | `53687091200` |  |
| `clickhouse_compression_method` | `lz4` | lz4 / zstd |
| `clickhouse_profile_max_memory_usage` | `0` | per-query, 0 = 50% RAM |
| `clickhouse_profile_overrides` | `{}` | any default-profile setting, e.g. {max_execution_time: 600} |
| `clickhouse_log_level` | `information` | Logging |
| `clickhouse_log_size` | `1000M` |  |
| `clickhouse_log_count` | `10` |  |
| `clickhouse_system_log_ttl_days` | `30` |  |
| `clickhouse_system_logs` | `[query_log, part_log, trace_log, text_log, metric_log, asynchronous_metric_log, session_log, processors_profile_log]` |  |
| `clickhouse_system_logs_disabled` | `[query_thread_log, opentelemetry_span_log]` |  |

## OS tuning

| Variable | Default | Description |
|---|---|---|
| `clickhouse_tune_sysctl` | `true` |  |
| `clickhouse_tune_thp` | `true` |  |
| `clickhouse_thp_mode` | `madvise` | madvise / never |
| `clickhouse_nofile` | `262144` |  |
| `clickhouse_tune_io_scheduler` | `true` |  |
| `clickhouse_manage_chrony` | `true` | time sync is mandatory for replication/Keeper |
| `clickhouse_manage_firewall` | `true` |  |
| `clickhouse_allow_restart` | `true` |  |
