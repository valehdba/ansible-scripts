# Documentation

Plain-language guides for every playbook in this repository. **Azərbaycan dilində: [az/README.md](az/README.md).**

| Start here | What it is for |
|---|---|
| [Getting started](getting-started.md) | One-time setup: Ansible, inventory, SSH, secrets, how a run works. **Read this first.** |
| [PostgreSQL (single)](postgresql.md) | One PostgreSQL server with tuning, `conf.d` drop-ins, extensions, aliases. |
| [pgBackRest backups](pgbackrest.md) | Backups, WAL archiving and point-in-time recovery for PostgreSQL / Patroni. |
| [Patroni cluster](patroni.md) | PostgreSQL high availability with n nodes (Patroni + etcd + HAProxy). |
| [MariaDB](mariadb.md) | One MariaDB server, or a 3+ node Galera cluster. |
| [Redis](redis.md) | One Redis server, or replication + Sentinel failover. |
| [ClickHouse](clickhouse.md) | One ClickHouse server, or a replicated cluster with Keeper. |
| [Troubleshooting](troubleshooting.md) | Common errors and how to fix them. |
| [Variable reference](reference/) | Every variable of every role (generated, run `python3 tools/gen_var_docs.py`). |

## Which playbook do I need?

| I want... | Use |
|---|---|
| One PostgreSQL server | `playbooks/postgresql_install.yml` |
| Backups and point-in-time recovery for PostgreSQL | `playbooks/pgbackrest_install.yml` |
| PostgreSQL that survives a server crash (automatic failover) | `playbooks/patroni_install.yml` |
| MariaDB, one server or Galera cluster | `playbooks/mariadb_install.yml` |
| Redis, one server or with Sentinel failover | `playbooks/redis_install.yml` |
| ClickHouse, one server or replicated | `playbooks/clickhouse_install.yml` |

## Rules that apply to every playbook

1. **Dry run first.** Add `--check --diff` to see what would change. Nothing is changed.
2. **Safe to run again.** Running a playbook twice changes nothing the second time. Re-run it after you edit a variable.
3. **Your data is never deleted.** Not by installing, not by re-running and not by rollback.
4. **No passwords in git.** Passwords come from an Ansible Vault file or `-e`. The playbook stops with a clear message if a required one is missing.
5. **Rollback exists.** `--tags rollback` stops the services and removes the config this repository wrote. Data, packages and logs stay.
6. **Never edit packaged config files.** The roles add small files of their own (drop-ins), so package upgrades stay clean and you can see exactly what we changed.
7. **Use the same OS on all nodes of one cluster** (same distribution and version). This matters most for PostgreSQL/Patroni replication.
