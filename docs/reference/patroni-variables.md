# Variable reference: Patroni cluster (PostgreSQL + etcd + HAProxy)

Generated from `roles/patroni/defaults/main.yml` by `tools/gen_var_docs.py`. Do not edit by hand.
Override any variable with `-e name=value`, `-e @vars.yml` or in `group_vars/`.


## Cluster

| Variable | Default | Description |
|---|---|---|
| `patroni_cluster_name` | `pgcluster` |  |
| `patroni_namespace` | `/service` |  |
| `patroni_version` | `""` | pip version of Patroni, empty = latest |
| `patroni_venv` | `/opt/patroni` |  |
| `patroni_address` | `"{{ ansible_default_ipv4.address }}"` |  |
| `patroni_allowed_cidrs` | `[]` | client CIDRs for PostgreSQL / HAProxy; cluster nodes are added automatically |

## PostgreSQL

| Variable | Default | Description |
|---|---|---|
| `patroni_pg_version` | `16` | >= 14 |
| `patroni_pg_data_dir` | `"/pgdata/{{ patroni_pg_version }}/data"` |  |
| `patroni_pg_port` | `5432` |  |
| `patroni_pg_encoding` | `UTF8` |  |
| `patroni_pg_locale` | `en_US.UTF-8` |  |
| `patroni_pg_max_connections` | `200` |  |
| `patroni_pg_params_override` | `{}` | any postgresql.conf parameter, stored in the DCS at bootstrap |
| `patroni_pg_log_dir` | `/var/log/postgresql` |  |

## Secrets (Vault / extra-vars, never in git). All must be >= 16 characters.

| Variable | Default | Description |
|---|---|---|
| `patroni_superuser_password` | `""` |  |
| `patroni_replication_password` | `""` |  |
| `patroni_rewind_password` | `""` |  |
| `patroni_restapi_password` | `""` |  |

## Patroni behaviour (stored in the DCS at bootstrap; change later with `patronictl edit-config`)

| Variable | Default | Description |
|---|---|---|
| `patroni_ttl` | `30` |  |
| `patroni_loop_wait` | `10` |  |
| `patroni_retry_timeout` | `10` |  |
| `patroni_maximum_lag_on_failover` | `1048576` | bytes; a replica further behind is not promoted |
| `patroni_synchronous_mode` | `false` | true = no data loss on failover, writes wait for a synchronous replica |
| `patroni_synchronous_node_count` | `1` |  |
| `patroni_rest_port` | `8008` |  |

## etcd (DCS)

| Variable | Default | Description |
|---|---|---|
| `patroni_etcd_version` | `"3.5.17"` |  |
| `patroni_etcd_client_port` | `2379` |  |
| `patroni_etcd_peer_port` | `2380` |  |
| `patroni_etcd_data_dir` | `/var/lib/etcd` |  |

## HAProxy (connection routing on every node: 5000 = primary, 5001 = replicas)

| Variable | Default | Description |
|---|---|---|
| `patroni_haproxy_enable` | `true` |  |
| `patroni_haproxy_primary_port` | `5000` |  |
| `patroni_haproxy_replica_port` | `5001` |  |

## OS tuning

| Variable | Default | Description |
|---|---|---|
| `patroni_tune_sysctl` | `true` |  |
| `patroni_tune_thp` | `true` |  |
| `patroni_nofile` | `65536` |  |
| `patroni_manage_chrony` | `true` |  |
| `patroni_manage_firewall` | `true` |  |
| `patroni_manage_selinux` | `true` |  |

## Default PostgreSQL parameters stored in the DCS at bootstrap (computed from RAM; wins: patroni_pg_params_override)

| Variable | Default | Description |
|---|---|---|
| `pat_pg_params` | `(dictionary, see file)` |  |
