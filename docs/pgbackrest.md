# pgBackRest (backups for PostgreSQL)

Playbook: `playbooks/pgbackrest_install.yml` · Role: `roles/pgbackrest` · Inventory group: `[pgbackrest]`

## What you get

- pgBackRest installed from the PGDG repository (the repository that `postgresql_install.yml` / `patroni_install.yml` already added).
- **Continuous WAL archiving** (`archive_mode=on`, `archive_command`), so you can restore to any point in time, not only to the time of a backup.
- One **stanza** (the name of the backed-up cluster), created and verified (`pgbackrest check`), plus a **first full backup**.
- Settings in `/etc/pgbackrest/pgbackrest.conf` (mode 0640, owner `postgres`): zstd compression, parallel processes (half of the CPUs, 1 to 4), asynchronous WAL push, fast checkpoint, retention.
- **Schedule** (`/etc/cron.d/pgbackrest`): full backup every Sunday, differential backup on the other days, at 01:30. The script `/usr/local/bin/pgbackrest-scheduled` runs on every node but **only a primary backs up**; replicas exit silently. After a failover nothing needs to be changed.
- Log rotation for `/var/log/pgbackrest`.
- Optional **encryption** of the repository (`aes-256-cbc`).

## Choose a mode

| Mode | Use for | PostgreSQL parameters are set by |
|---|---|---|
| `standalone` (default) | Servers installed with `postgresql_install.yml` | A drop-in file `conf.d/97-ansible-pgbackrest.conf` |
| `patroni` | All nodes of one cluster from `patroni_install.yml` | `patronictl edit-config` (stored in etcd, rolling restart) |

And a repository type:

| Repository | Use for |
|---|---|
| `posix` (default) | A local directory `/var/lib/pgbackrest`. **Put it on another disk/server (NFS, SAN), a backup on the same disk as the data is not a backup.** |
| `s3` | AWS S3 or any S3-compatible store (MinIO, Ceph, ...). Recommended for Patroni. |

**Patroni needs ONE repository shared by all nodes.** Otherwise, after a failover the new primary would archive into its own empty repository. The playbook refuses to continue with a plain local directory in Patroni mode unless you confirm with `-e pgbackrest_repo_shared=true` (the same shared path is mounted on all nodes).

## Quick start: standalone server

Inventory:

```ini
[pgbackrest]
pg-dev-01
```

```bash
ansible-vault create secrets.yml      # pgbackrest_cipher_pass: "at-least-16-random-characters"
ansible-playbook playbooks/pgbackrest_install.yml --check --diff -e pgbackrest_pg_version=16 -e @secrets.yml --ask-vault-pass
ansible-playbook playbooks/pgbackrest_install.yml -e pgbackrest_pg_version=16 -e @secrets.yml --ask-vault-pass
```

Match `pgbackrest_pg_data_dir` with the data directory you used for PostgreSQL if it is not `/pgdata/<version>/data`.
**The first run restarts PostgreSQL once** because `archive_mode` changes from `off` to `on`. Use `-e pgbackrest_allow_restart=false` to do the restart yourself.

## Quick start: S3 repository

```yaml
# secrets.yml (Vault)
pgbackrest_cipher_pass: "at-least-16-random-characters"
pgbackrest_s3_key: "ACCESS_KEY"
pgbackrest_s3_key_secret: "SECRET_KEY"
```

```bash
ansible-playbook playbooks/pgbackrest_install.yml -e @secrets.yml --ask-vault-pass -e pgbackrest_pg_version=16 \
  -e pgbackrest_repo_type=s3 -e pgbackrest_repo_path=/pgbackrest \
  -e pgbackrest_s3_bucket=my-pg-backups -e pgbackrest_s3_endpoint=s3.eu-central-1.amazonaws.com \
  -e pgbackrest_s3_region=eu-central-1
```

For MinIO and most other stores add `-e pgbackrest_s3_uri_style=path`. The bucket must already exist.

## Quick start: Patroni cluster

```ini
[pgbackrest]
pg-01
pg-02
pg-03
```

```bash
ansible-playbook playbooks/pgbackrest_install.yml -e @secrets.yml --ask-vault-pass \
  -e pgbackrest_mode=patroni -e pgbackrest_stanza=pgcluster -e pgbackrest_pg_version=16 \
  -e pgbackrest_pg_data_dir=/pgdata/16/data -e pgbackrest_pg_socket_path=/run/postgresql \
  -e pgbackrest_repo_type=s3 -e pgbackrest_repo_path=/pgbackrest -e pgbackrest_s3_bucket=my-pg-backups ...
```

Use the Patroni cluster name (`patroni_cluster_name`) as the stanza. The role sets `archive_mode`/`archive_command` once in the cluster configuration and then restarts the members that need it (Patroni restarts them one by one).

## Check that it works

```bash
sudo -u postgres pgbackrest --stanza=main info      # backups, WAL range, encryption
sudo -u postgres pgbackrest --stanza=main check     # configuration + archiving
tail /var/log/pgbackrest/scheduled.log              # result of the cron backups
```

Run a backup by hand: `sudo -u postgres pgbackrest --stanza=main --type=full backup`.

## Restore (always by hand, on purpose)

The playbook never restores: a restore overwrites a data directory. Steps for the most common cases (stop PostgreSQL first; on Patroni, stop Patroni on the node and use `patronictl` to pause/reinit):

```bash
# 1. Latest state (latest backup + all archived WAL)
sudo -u postgres pgbackrest --stanza=main --delta restore

# 2. Point in time
sudo -u postgres pgbackrest --stanza=main --delta --type=time "--target=2026-12-22 10:15:00+00" --target-action=promote restore

# 3. Into another empty directory (test the backup without touching production)
sudo -u postgres pgbackrest --stanza=main --pg1-path=/restoretest restore
```

Then start PostgreSQL. `--delta` keeps files that are already correct, so it is much faster on big databases.
**Not in the backup:** on Debian/Ubuntu `postgresql.conf`, `pg_hba.conf` and the `conf.d` drop-ins live in `/etc/postgresql/<version>/main`, outside the data directory. Re-run `postgresql_install.yml` on the new server (it recreates them) or copy them. On RHEL they are inside the data directory and are backed up.
**Test your restore regularly.** An untested backup is only a hope. The role was tested with a restore into a separate directory, including WAL replay.

## Most used variables

| Variable | Default | Meaning |
|---|---|---|
| `pgbackrest_mode` | `standalone` | `standalone` or `patroni` |
| `pgbackrest_pg_version` | `16` | PostgreSQL major version |
| `pgbackrest_pg_data_dir` | `/pgdata/<ver>/data` | Data directory |
| `pgbackrest_stanza` | `main` | Stanza name (Patroni: cluster name) |
| `pgbackrest_repo_type` / `pgbackrest_repo_path` | `posix` / `/var/lib/pgbackrest` | Repository |
| `pgbackrest_cipher_pass` | empty | Encryption passphrase (Vault). **Lose it = lose the backups.** |
| `pgbackrest_retention_full` / `_diff` | `2` / `6` | Backups to keep; older ones and their WAL are expired automatically |
| `pgbackrest_full_dow`, `pgbackrest_backup_hour`, `pgbackrest_backup_minute` | `0`, `1`, `30` | Schedule |
| `pgbackrest_schedule_enable` | `true` | Install the cron schedule |
| `pgbackrest_initial_backup` | `true` | Take the first full backup after the stanza is created |
| `pgbackrest_archive_push_queue_max` | empty | Safety valve, see below |
| `pgbackrest_allow_restart` | `true` | Allow the one-time restart for `archive_mode` |

Full list: [reference/pgbackrest-variables.md](reference/pgbackrest-variables.md).

**Disk safety:** if the repository is unreachable, PostgreSQL keeps unarchived WAL in `pg_wal` and the disk can fill up. Monitor `pg_stat_archiver` and the repository. Setting `pgbackrest_archive_push_queue_max` (for example `16GiB`) makes pgBackRest drop queued WAL beyond that size to protect the primary; the price is that point-in-time recovery is broken until the next full backup.

## Tags and rollback

Tags: `packages`, `configure`, `archiving`, `stanza`, `rollback`.

```bash
ansible-playbook playbooks/pgbackrest_install.yml --tags rollback -e pgbackrest_pg_version=16
```

Removes the cron schedule, the script, log rotation, the archive settings (standalone: the drop-in plus a PostgreSQL restart so `archive_mode` returns to `off`; Patroni: removed from the cluster configuration, rolling restart) and `pgbackrest.conf` (a copy stays as `pgbackrest.conf.removed-by-rollback`, it contains secrets, delete it when you no longer need it). **The repository with all backups and WAL, the PostgreSQL data and the package stay.**
