# Variable reference: pgBackRest backups (standalone or Patroni)

Generated from `roles/pgbackrest/defaults/main.yml` by `tools/gen_var_docs.py`. Do not edit by hand.
Override any variable with `-e name=value`, `-e @vars.yml` or in `group_vars/`.


## Mode and PostgreSQL

| Variable | Default | Description |
|---|---|---|
| `pgbackrest_mode` | `standalone` | standalone / patroni |
| `pgbackrest_pg_version` | `16` | >= 14 |
| `pgbackrest_pg_data_dir` | `"/pgdata/{{ pgbackrest_pg_version }}/data"` |  |
| `pgbackrest_pg_port` | `5432` |  |
| `pgbackrest_pg_socket_path` | `/var/run/postgresql` | unix_socket_directories of the cluster |
| `pgbackrest_stanza` | `main` | patroni mode: use the cluster name (e.g. pgcluster) |
| `pgbackrest_allow_restart` | `true` | archive_mode needs a restart the first time (standalone: restart, patroni: rolling restart) |

## Repository

| Variable | Default | Description |
|---|---|---|
| `pgbackrest_repo_type` | `posix` | posix / s3 |
| `pgbackrest_repo_path` | `/var/lib/pgbackrest` | posix: backup directory; s3: path inside the bucket (e.g. /pgbackrest) |
| `pgbackrest_repo_shared` | `false` | posix + patroni: set true ONLY if every node mounts the same shared path (NFS, ...) |
| `pgbackrest_s3_bucket` | `""` |  |
| `pgbackrest_s3_endpoint` | `""` | e.g. s3.eu-central-1.amazonaws.com or minio.example.com:9000 |
| `pgbackrest_s3_region` | `""` |  |
| `pgbackrest_s3_uri_style` | `host` | host (AWS) / path (MinIO, most S3-compatible stores) |
| `pgbackrest_s3_verify_tls` | `true` |  |

## Secrets (Vault / extra-vars, never in git)

| Variable | Default | Description |
|---|---|---|
| `pgbackrest_cipher_pass` | `""` | repository encryption (aes-256-cbc); >= 16 chars; LOSE IT = LOSE THE BACKUPS |
| `pgbackrest_s3_key` | `""` |  |
| `pgbackrest_s3_key_secret` | `""` |  |

## Retention

| Variable | Default | Description |
|---|---|---|
| `pgbackrest_retention_full` | `2` | number of full backups to keep (WAL older than the oldest full is expired) |
| `pgbackrest_retention_diff` | `6` | differential backups to keep |

## Performance

| Variable | Default | Description |
|---|---|---|
| `pgbackrest_compress_type` | `zst` | zst / lz4 / gz / bz2 / none |
| `pgbackrest_compress_level` | `3` |  |
| `pgbackrest_process_max` | `0` | 0 = computed: half of the CPUs, 1..4 |
| `pgbackrest_archive_async` | `true` | push/get WAL in the background (spool dir below) |
| `pgbackrest_spool_path` | `/var/spool/pgbackrest` |  |
| `pgbackrest_archive_push_queue_max` | `""` | e.g. 16GiB. Empty = off. When the repo is unreachable, WAL queued above this size is DROPPED |

## Schedule (cron, runs on every node but only a primary actually backs up)

| Variable | Default | Description |
|---|---|---|
| `pgbackrest_schedule_enable` | `true` |  |
| `pgbackrest_full_dow` | `"0"` | day of week of the weekly FULL backup (0 = Sunday) |
| `pgbackrest_backup_hour` | `"1"` |  |
| `pgbackrest_backup_minute` | `"30"` | other days: differential backup at the same time |
| `pgbackrest_initial_backup` | `true` | run one full backup right after the stanza is created |
| `pgbackrest_initial_backup_timeout` | `3600` |  |

## Logging

| Variable | Default | Description |
|---|---|---|
| `pgbackrest_log_path` | `/var/log/pgbackrest` |  |
| `pgbackrest_log_level_file` | `info` |  |
| `pgbackrest_logrotate_days` | `14` |  |
