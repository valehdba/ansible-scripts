# ansible-scripts

Ansible playbooks and roles for database servers: PostgreSQL, Patroni (PostgreSQL HA), MariaDB/Galera, Redis/Sentinel, ClickHouse.
**Detailed step-by-step guides: [docs/](docs/README.md)** (start with [Getting started](docs/getting-started.md)). **Azərbaycan dilində: [docs/az/](docs/az/README.md).**

## PostgreSQL install (`roles/postgresql`)

Targets RHEL family (8/9) and Debian/Ubuntu, PG >= 14, PGDG repositories.

```bash
ansible-galaxy collection install -r requirements.yml

# dry run
ansible-playbook playbooks/postgresql_install.yml --check --diff \
  -e pg_version=16 -e pg_data_dir=/pgdata/16/data

# install
ansible-playbook playbooks/postgresql_install.yml \
  -e pg_version=16 -e pg_data_dir=/pgdata/16/data \
  -e '{"pg_allowed_cidrs":["10.0.0.0/24"],"pg_listen_addresses":"*"}'

# rollback (stops service, removes tuning files; data dir untouched)
ansible-playbook playbooks/postgresql_install.yml --tags rollback
```

All variables are documented in `roles/postgresql/defaults/main.yml`.
Override any parameter with `pg_params_override` (written to `conf.d/99-ansible-overrides.conf`); defaults live in `pg_param_groups` (one `conf.d/NN-ansible-<group>.conf` each). `postgresql.conf` is not edited, except one `include_dir` line.
Hostname (opt-in): `-e pg_manage_hostname=true -e pg_hostname=pg-dev-01 -e pg_domain=postgresql.az`; extra peers via `pg_hosts_entries`.
Tags: `hostname`, `env`, `aliases`, `os_tuning`, `security`, `initdb`, `configure`, `service`, `ops`, `rollback`.

Notes
- The role refuses to run `initdb` in a non-empty directory and never upgrades a cluster of another major version.
- No passwords are set or stored; set the `postgres` password / app roles separately (Vault or env).

## ClickHouse install (`roles/clickhouse`)

Single instance or HA (replicated cluster + ClickHouse Keeper), RHEL family and Debian/Ubuntu, official
`packages.clickhouse.com` repository (`lts` or `stable`).

Inventory: `[clickhouse]` data nodes, `[clickhouse_keeper]` Keeper nodes (HA only, 3 or 5, may overlap).

```bash
# the playbook asks for the mode; skip the prompt with -e
ansible-playbook playbooks/clickhouse_install.yml --check --diff -e clickhouse_mode=single
ansible-playbook playbooks/clickhouse_install.yml -e clickhouse_mode=ha \
  -e @secrets.yml        # Ansible Vault file: clickhouse_admin_password, clickhouse_interserver_password, clickhouse_cluster_secret
ansible-playbook playbooks/clickhouse_install.yml --tags rollback -e clickhouse_mode=single   # data untouched
```

Configuration is written only to `config.d/` and `users.d/` drop-ins (`10-network`, `20-paths`, `30-logging`,
`40-performance`, `50-cluster`, `10-users`); packaged `config.xml`/`users.xml` are not edited.
Variables: `roles/clickhouse/defaults/main.yml`. Tags: `packages`, `os_tuning`, `firewall`, `keeper`, `configure`, `service`, `rollback`.

## Redis install (`roles/redis`)

Single instance or HA (master/replicas + Sentinel), RHEL family and Debian/Ubuntu, official `packages.redis.io`
repository (or distro packages with `redis_install_source=distro`).

Inventory: `[redis]` data nodes (first host = initial master), `[redis_sentinel]` Sentinel nodes (HA only, 3 or 5, may overlap).

```bash
ansible-playbook playbooks/redis_install.yml --check --diff -e redis_mode=single
ansible-playbook playbooks/redis_install.yml -e redis_mode=ha -e @secrets.yml   # Vault: redis_password
ansible-playbook playbooks/redis_install.yml --tags rollback -e redis_mode=single  # data untouched
```

Settings go to `/etc/redis/redis-managed.conf` (one `include` line is appended to the packaged `redis.conf`).
Sentinel owns `sentinel.conf` and the replication topology after the first run. Variables: `roles/redis/defaults/main.yml`.
Tags: `packages`, `os_tuning`, `firewall`, `configure`, `sentinel`, `service`, `rollback`.

## MariaDB install (`roles/mariadb`)

Single instance or HA (**Galera Cluster**, 3+ odd nodes), RHEL family and Debian/Ubuntu, official MariaDB repositories.
Inventory: `[mariadb]` (first host in sorted order bootstraps the cluster).

```bash
ansible-playbook playbooks/mariadb_install.yml --check --diff -e mariadb_mode=single
ansible-playbook playbooks/mariadb_install.yml -e mariadb_mode=ha -e @secrets.yml   # Vault: mariadb_admin_password, mariadb_sst_password
ansible-playbook playbooks/mariadb_install.yml --tags rollback -e mariadb_mode=single   # data untouched
```

Settings are written only to `NN-ansible-<group>.cnf` drop-ins (packaged config is untouched); overrides go to `99-ansible-overrides.cnf`.
Variables: `roles/mariadb/defaults/main.yml`. Tags: `packages`, `os_tuning`, `security`, `datadir`, `configure`, `service`, `rollback`.

## Patroni cluster (`roles/patroni`)

n-node PostgreSQL high availability: PostgreSQL (PGDG) + Patroni + etcd (DCS) + optional HAProxy (5000 = primary, 5001 = replicas).
RHEL family and Debian/Ubuntu. Inventory: `[patroni]` (2+, 3 recommended), optional `[etcd]` (odd; empty = etcd on the Patroni nodes).

```bash
ansible-playbook playbooks/patroni_install.yml --check --diff -e @secrets.yml
ansible-playbook playbooks/patroni_install.yml -e @secrets.yml   # Vault: patroni_superuser_password, patroni_replication_password, patroni_rewind_password, patroni_restapi_password
ansible-playbook playbooks/patroni_install.yml --tags rollback   # data untouched
```

Use the same OS release on all nodes (physical replication needs identical glibc). Variables: `roles/patroni/defaults/main.yml`.
Tags: `packages`, `os_tuning`, `security`, `etcd`, `patroni`, `haproxy`, `service`, `rollback`.

## pgBackRest backups (`roles/pgbackrest`)

Backups + continuous WAL archiving for PostgreSQL (standalone or all nodes of a Patroni cluster). Repository: local/shared directory or S3. Encryption, retention, cron schedule (weekly full, daily differential; only a primary backs up). See [docs/pgbackrest.md](docs/pgbackrest.md).

```bash
ansible-playbook playbooks/pgbackrest_install.yml -e pgbackrest_pg_version=16 -e @secrets.yml   # Vault: pgbackrest_cipher_pass
ansible-playbook playbooks/pgbackrest_install.yml --tags rollback -e pgbackrest_pg_version=16    # repository untouched
```
