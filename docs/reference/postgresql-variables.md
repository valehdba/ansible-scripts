# Variable reference: PostgreSQL (single instance)

Generated from `roles/postgresql/defaults/main.yml` by `tools/gen_var_docs.py`. Do not edit by hand.
Override any variable with `-e name=value`, `-e @vars.yml` or in `group_vars/`.


## Core

| Variable | Default | Description |
|---|---|---|
| `pg_version` | `16` | major version, >= 14 |
| `pg_package_version` | `""` | optional minor pin glob, e.g. "16.4" (empty = latest) |
| `pg_data_dir` | `"/pgdata/{{ pg_version }}/data"` | use a SUBDIRECTORY of the mount point (lost+found breaks initdb) |
| `pg_wal_dir` | `""` | optional separate WAL directory (initdb --waldir) |
| `pg_port` | `5432` |  |
| `pg_listen_addresses` | `"localhost"` |  |
| `pg_max_connections` | `200` |  |
| `pg_encoding` | `UTF8` | initdb |
| `pg_locale` | `en_US.UTF-8` |  |
| `pg_data_checksums` | `true` |  |

## Memory auto-sizing (MB). 0 / empty = computed from ansible_memtotal_mb

| Variable | Default | Description |
|---|---|---|
| `pg_shared_buffers_mb` | `0` | auto: 25% RAM |
| `pg_effective_cache_size_mb` | `0` | auto: 75% RAM |
| `pg_work_mem_mb` | `0` | auto: (RAM - shared_buffers) / (max_connections * 3), min 4 |
| `pg_maintenance_work_mem_mb` | `0` | auto: RAM / 16, max 2048 |
| `pg_params_override` | `{}` | Any postgresql.conf parameter; applied last so it wins over everything below. |
| `pg_log_dir` | `/var/log/postgresql` | Managed parameters. postgresql.conf is NOT edited; each group is written to its own file in conf.d/ as  NN-ansible-<group>.conf  (pg_params_override -> 99-ansible-overrides.conf). Group name -> {file_prefix, params}. Add/replace whole groups or keys freely. |
| `pg_shared_preload_libraries` | `[pg_stat_statements, pg_prewarm, pg_cron]` |  |
| `pg_param_groups` | `(dictionary, see file)` |  |
| `pg_timezone` | `UTC` |  |
| `pg_extensions` | `[pg_stat_statements, pg_prewarm]` | Extensions created with CREATE EXTENSION in each database listed in pg_extension_databases (template1 makes them available in every NEW database). pg_stat_statements needs the preload above. |
| `pg_extension_databases` | `[postgres, template1]` |  |
| `pg_cron_database` | `postgres` | pg_cron may be created in ONE database only (cron.database_name) |
| `pg_install_pg_top` | `true` | OS-level tool, best-effort (package availability differs per OS) |

## pg_hba.conf (scram-sha-256 only, 'trust' is rejected by an assertion)

| Variable | Default | Description |
|---|---|---|
| `pg_allowed_cidrs` | `[]` | e.g. ["10.0.0.0/24"]; each gets "host all all <cidr> scram-sha-256" |
| `pg_hba_extra` | `[]` | [{type: host, database: appdb, user: app, address: 10.1.0.5/32, method: scram-sha-256}] |

## OS tuning

| Variable | Default | Description |
|---|---|---|
| `pg_tune_sysctl` | `true` |  |
| `pg_vm_swappiness` | `1` |  |
| `pg_vm_overcommit_memory` | `2` | strict; set 0 on small / swapless hosts if you see allocation failures |
| `pg_vm_overcommit_ratio` | `80` |  |
| `pg_vm_dirty_background_bytes` | `67108864` | 64MB |
| `pg_vm_dirty_bytes` | `536870912` | 512MB |
| `pg_hugepages_enable` | `true` | disable THP + reserve vm.nr_hugepages (2MB pages, x86_64/aarch64 4k kernels) |
| `pg_hugepages_margin` | `1.10` | shared_buffers * margin / 2MB |
| `pg_tune_limits` | `true` |  |
| `pg_limit_nofile` | `65536` |  |
| `pg_limit_nproc` | `16384` |  |
| `pg_tune_io_scheduler` | `true` | udev: none for NVMe, mq-deadline for other SSD/virtio |

## Firewall / SELinux

| Variable | Default | Description |
|---|---|---|
| `pg_manage_firewall` | `true` | firewalld (RHEL) / ufw (Debian), only for pg_allowed_cidrs |
| `pg_manage_selinux` | `true` | label data dir + port when SELinux is enforcing/permissive |

## Operations

| Variable | Default | Description |
|---|---|---|
| `pg_allow_restart` | `true` | restart (not just reload) when managed config changes |
| `pg_logrotate_days` | `14` |  |
| `pg_backup_globals_enable` | `true` |  |
| `pg_backup_dir` | `/var/backups/postgresql` |  |
| `pg_backup_retention_days` | `7` | globals dumps older than this are removed by the cron script |
| `pg_backup_cron_hour` | `"2"` |  |
| `pg_backup_cron_minute` | `"15"` |  |

## Hostname / domain / /etc/hosts (opt-in)

| Variable | Default | Description |
|---|---|---|
| `pg_manage_hostname` | `false` |  |
| `pg_domain` | `""` | pg_hostname: pg-dev-01              # short name (required when pg_manage_hostname=true) e.g. postgresql.az |
| `pg_hostname_fqdn` | `"{{ pg_hostname ~ ('.' ~ pg_domain if pg_domain else '') }}"` |  |
| `pg_host_ip` | `"{{ ansible_default_ipv4.address }}"` |  |
| `pg_hosts_entries` | `[]` | [{ip: 10.0.0.12, names: [pg-dev-02.postgresql.az, pg-dev-02]}] |

## postgres user environment (~postgres/.bash_profile)

| Variable | Default | Description |
|---|---|---|
| `pg_manage_env` | `true` |  |
| `pg_manage_profile_path` | `true` | /etc/profile.d/postgresql-path.sh: bin dir in PATH for all login shells |
| `pg_env_extra` | `{}` | e.g. {PGDATABASE: postgres, PSQL_HISTORY: ~/.psql_history} |

## Shell aliases (written to ~/.bashrc of each user between marker lines)

| Variable | Default | Description |
|---|---|---|
| `pg_manage_aliases` | `true` |  |
| `pg_alias_users` | `[root]` | e.g. [root, postgres] |
| `pg_manual_conf_name` | `98-manual.conf` | target of the 'pgedit' alias; never overwritten by the role |
| `pg_ballast_enable` | `true` | Emergency ballast file: delete it to get breathing room when the disk is full (created on the data dir's filesystem, outside PGDATA; also next to pg_wal_dir if set) |
| `pg_ballast_size_mb` | `1024` |  |
| `pg_ballast_name` | `yer_dolanda_bu_fayli.sil` |  |
| `pg_ballast_path` | `"{{ pg_data_dir \| dirname }}/{{ pg_ballast_name }}"` |  |
