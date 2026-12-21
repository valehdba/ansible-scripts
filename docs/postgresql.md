# PostgreSQL (single server)

Playbook: `playbooks/postgresql_install.yml` · Role: `roles/postgresql` · Inventory group: `[postgresql]`

## What you get

- PostgreSQL 14 or newer from the official PGDG repository, on RHEL family or Debian/Ubuntu.
- Data in the directory you choose (`pg_data_dir`), checksums on, locale set.
- Memory settings **calculated from the server's RAM** (shared_buffers, effective_cache_size, work_mem, ...), huge pages reserved.
- Every group of settings in its own file `conf.d/NN-ansible-<group>.conf`. `postgresql.conf` is not rewritten; only one `include_dir 'conf.d'` line is added.
- Safe `pg_hba.conf` (only `scram-sha-256`; `trust` is refused).
- Logging and monitoring: `pg_stat_statements`, `pg_prewarm`, `pg_cron` (versions always match the installed PostgreSQL) and `pg_top`.
- OS tuning: sysctl, limits, THP off, I/O scheduler, firewall (firewalld/ufw), SELinux labels.
- Extras: `postgres` user `.bash_profile` variables, bin directory in `PATH` (`/etc/profile.d`), shell aliases, log rotation, a nightly `pg_dumpall --globals` backup script, optional hostname and `/etc/hosts`.
- An **emergency ballast file** `yer_dolanda_bu_fayli.sil` (1 GB) next to the data directory. If the disk becomes full, delete it to get breathing room.

## Quick start

```bash
# 1. dry run
ansible-playbook playbooks/postgresql_install.yml --check --diff -e pg_version=16 -e pg_data_dir=/pgdata/16/data

# 2. install (allow your application network to connect)
ansible-playbook playbooks/postgresql_install.yml \
  -e pg_version=16 -e pg_data_dir=/pgdata/16/data \
  -e '{"pg_allowed_cidrs":["10.0.0.0/24"],"pg_listen_addresses":"*"}'
```

Notes:
- Use a **subdirectory** of the mount point for `pg_data_dir` (`/pgdata/16/data`, not `/pgdata`), because a mount point contains `lost+found` and `initdb` refuses it.
- The role never sets a password. Create the application roles yourself (Vault) afterwards: `sudo -u postgres psql`.

## Most used variables

| Variable | Default | Meaning |
|---|---|---|
| `pg_version` | `16` | Major version, 14 or newer |
| `pg_data_dir` | `/pgdata/<ver>/data` | Data directory |
| `pg_port` | `5432` | Port |
| `pg_listen_addresses` | `localhost` | Use `*` or an address to accept remote clients |
| `pg_allowed_cidrs` | `[]` | Networks that may connect (opens `pg_hba` and the firewall) |
| `pg_params_override` | `{}` | Any `postgresql.conf` parameter, written to `conf.d/99-ansible-overrides.conf` |
| `pg_extensions` | `[pg_stat_statements, pg_prewarm]` | Extensions created in the databases of `pg_extension_databases` |
| `pg_manage_hostname` | `false` | Set hostname/domain/`/etc/hosts` (`pg_hostname`, `pg_domain`, `pg_hosts_entries`) |
| `pg_alias_users` | `[root]` | Users that get the shell aliases |
| `pg_ballast_enable` / `pg_ballast_size_mb` | `true` / `1024` | Emergency ballast file |
| `pg_tune_sysctl`, `pg_hugepages_enable`, `pg_manage_firewall`, `pg_manage_selinux` | `true` | Switch a tuning area off |

Everything else: [reference/postgresql-variables.md](reference/postgresql-variables.md).

### Changing a PostgreSQL parameter

Never edit `postgresql.conf`. Use the override variable and run again:

```bash
ansible-playbook playbooks/postgresql_install.yml -e pg_version=16 -e pg_data_dir=/pgdata/16/data \
  -e '{"pg_params_override":{"max_connections":300,"work_mem":"32MB"}}' --tags configure,service
```

For a one-off manual change on the server use the alias `pgedit`: it edits `conf.d/98-manual.conf`, which the role never overwrites.

## After the install

```bash
sudo -u postgres psql -c "select version()"
sudo -u postgres psql -c "select name, setting from pg_settings where name in ('shared_buffers','data_checksums')"
ls /pgdata/16/data/../           # conf files live in the normal config directory, see: SHOW config_file
```

Aliases (new login shell): `s`/`se`/`sec`/`sql`, `dbsize`, `killsess`, `pgreload`, `pgedit`, ... Show them all with `alias`.

## Tags

`hostname`, `env`, `aliases`, `os_tuning`, `security`, `initdb`, `configure`, `service`, `ops`, `rollback`.
Example: only re-apply configuration: `--tags configure,service`.

## Rollback

```bash
ansible-playbook playbooks/postgresql_install.yml --tags rollback
```

Stops PostgreSQL and removes the files the role created (`conf.d` drop-ins, sysctl, limits, aliases block, udev rule, cron/backup script, THP unit). **The data directory, the ballast file and the packages stay.**

## Safety behaviour

- `initdb` runs only if the data directory is empty; it never touches or upgrades a cluster of another major version.
- The ballast file is created only if at least three times its size is free.
- All config changes restart PostgreSQL only if needed (`pg_allow_restart: true`).
