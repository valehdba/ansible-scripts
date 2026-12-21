# Variable reference: MariaDB (single or Galera)

Generated from `roles/mariadb/defaults/main.yml` by `tools/gen_var_docs.py`. Do not edit by hand.
Override any variable with `-e name=value`, `-e @vars.yml` or in `group_vars/`.


## Mode and version

| Variable | Default | Description |
|---|---|---|
| `mariadb_mode` | `single` | single / ha (Galera Cluster) |
| `mariadb_version` | `"11.4"` | release series from the official repository (LTS: 10.11, 11.4, 11.8) |
| `mariadb_package_version` | `""` | optional exact pin, e.g. "11.4.5" (empty = latest in the series) |

## Paths / network

| Variable | Default | Description |
|---|---|---|
| `mariadb_data_dir` | `/var/lib/mysql` | custom dir is supported on a FRESH install only (no data migration) |
| `mariadb_port` | `3306` |  |
| `mariadb_address` | `"{{ ansible_default_ipv4.address }}"` |  |
| `mariadb_bind_address` | `"{{ '127.0.0.1' if mariadb_mode == 'single' else '0.0.0.0' }}"` |  |
| `mariadb_allowed_cidrs` | `[]` | client CIDRs for 3306 (Galera ports are opened for cluster nodes automatically) |

## Accounts (secrets from Vault / extra-vars, never in git)

| Variable | Default | Description |
|---|---|---|
| `mariadb_admin_user` | `admin` |  |
| `mariadb_admin_password` | `""` | required when bind address is not loopback / ha (>= 16 chars) |
| `mariadb_admin_hosts` | `[localhost, 127.0.0.1, "::1"]` | host patterns, e.g. "10.0.0.%" |
| `mariadb_root_password` | `""` | optional; root@localhost keeps unix_socket auth, a password is added as an alternative |
| `mariadb_remove_test_db` | `false` | drops database 'test' if it exists (data deletion: off by default, enable explicitly) |

## Galera (ha)

| Variable | Default | Description |
|---|---|---|
| `mariadb_cluster_name` | `galera` |  |
| `mariadb_sst_method` | `mariabackup` | mariabackup / rsync |
| `mariadb_sst_user` | `sst` |  |
| `mariadb_sst_password` | `""` | required in ha with mariabackup (>= 16 chars) |
| `mariadb_galera_gcache_size` | `1G` |  |
| `mariadb_galera_slave_threads` | `0` | 0 = min(vcpus, 8) |

## Server settings (memory values auto-sized from RAM unless set)

| Variable | Default | Description |
|---|---|---|
| `mariadb_innodb_bp_percent` | `60` | innodb_buffer_pool_size as % of RAM (dedicated host: up to 70) |
| `mariadb_innodb_bp_mb` | `0` | 0 = computed |
| `mariadb_innodb_log_file_mb` | `0` | 0 = bp/4 clamped to 512..4096 |
| `mariadb_innodb_io_capacity` | `2000` | SSD; use 200 for spinning disks |
| `mariadb_innodb_flush_log_at_trx_commit` | `1` |  |
| `mariadb_max_connections` | `500` |  |
| `mariadb_charset` | `utf8mb4` |  |
| `mariadb_collation` | `utf8mb4_unicode_ci` |  |
| `mariadb_sql_mode` | `"STRICT_TRANS_TABLES,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION"` |  |
| `mariadb_binlog_enable` | `true` |  |
| `mariadb_binlog_expire_days` | `7` |  |
| `mariadb_sync_binlog` | `1` |  |
| `mariadb_slow_query_time` | `1` |  |
| `mariadb_performance_schema` | `true` |  |
| `mariadb_log_retention_days` | `14` | logrotate for the slow query log |
| `mariadb_params_override` | `{}` | any [mysqld] option, written last: {max_allowed_packet: 128M} |

## OS tuning

| Variable | Default | Description |
|---|---|---|
| `mariadb_tune_sysctl` | `true` |  |
| `mariadb_tune_thp` | `true` |  |
| `mariadb_nofile` | `262144` |  |
| `mariadb_tune_io_scheduler` | `true` |  |
| `mariadb_manage_chrony` | `true` |  |
| `mariadb_manage_firewall` | `true` |  |
| `mariadb_manage_selinux` | `true` |  |
| `mariadb_apply_hardening` | `true` | drop anonymous users and remote root, create admin user |
| `mariadb_param_groups` | `(dictionary, see file)` | Managed parameters. Packaged config files are never edited; each group is written to its own drop-in  NN-ansible-<group>.cnf  (mariadb_params_override -> 99-ansible-overrides.cnf, loaded last). |
