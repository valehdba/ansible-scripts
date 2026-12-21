# MariaDB (single server or Galera cluster)

Playbook: `playbooks/mariadb_install.yml` · Role: `roles/mariadb` · Inventory group: `[mariadb]`

## Modes (asked when you start the playbook)

| Mode | Hosts in `[mariadb]` | Result |
|---|---|---|
| `single` | 1 | One MariaDB server, listens on `127.0.0.1` by default |
| `ha` | 3, 5, 7 ... (odd) | **Galera Cluster**: every node accepts writes, data is copied synchronously, `mariabackup` is used to add nodes |

Skip the question with `-e mariadb_mode=single` or `-e mariadb_mode=ha`.

## What you get

- MariaDB from the official repository, series `11.4` by default (`mariadb_version`; 10.11 and 11.8 also fine).
- Settings split into files `90`-`95` (`server`, `innodb`, `logging`, `binlog`, `performance`, `galera`) plus `96-ansible-sst.cnf` (SST password, readable only by root/mysql) and `99-ansible-overrides.cnf` (yours).
- `innodb_buffer_pool_size` and redo log sized from RAM, slow-query log with logrotate.
- Hardening: anonymous users removed, `admin` account with password, `root` keeps socket login, `local_infile` off. SQL is fed on stdin so no password shows in the process list.
- OS tuning (sysctl, THP, I/O scheduler, limits), firewall (3306 and Galera ports 4567, 4568, 4444 only between nodes), SELinux/AppArmor handling for a custom data directory.

## Quick start: single

```bash
cat > secrets.yml <<'EOT'
mariadb_admin_password: "change-me-long-random-password"
EOT
ansible-vault encrypt secrets.yml

ansible-playbook playbooks/mariadb_install.yml --check --diff -e mariadb_mode=single -e @secrets.yml --ask-vault-pass
ansible-playbook playbooks/mariadb_install.yml -e mariadb_mode=single -e @secrets.yml --ask-vault-pass
```

For a single local-only server the password is optional; it is required as soon as the server listens on a network address.

## Quick start: Galera (3 nodes)

Inventory:

```ini
[mariadb]
md-01 ansible_host=10.0.0.41
md-02 ansible_host=10.0.0.42
md-03 ansible_host=10.0.0.43
```

Secrets (Vault, at least 16 characters each): `mariadb_admin_password`, `mariadb_sst_password`.

```bash
ansible-playbook playbooks/mariadb_install.yml -e mariadb_mode=ha -e @secrets.yml --ask-vault-pass \
  -e '{"mariadb_allowed_cidrs":["10.0.1.0/24"]}'
```

What happens: all nodes are installed and configured, the **first host (alphabetical) bootstraps** the cluster, the others join one at a time, and the play checks that every node reports `wsrep_cluster_size = 3`, `Synced`, `wsrep_ready = ON`.

Check by hand:

```bash
mariadb -uadmin -p -h127.0.0.1 -e "SHOW STATUS LIKE 'wsrep_cluster_size'"
```

## Day-2 operations

- **Change a parameter**: `-e '{"mariadb_params_override":{"max_connections":500}}'` and run again. In Galera mode the nodes are **restarted one at a time** and the next node starts only when the previous one is `Synced` again.
- **Add a node**: add it to the inventory and run again. Cluster size must remain odd.
- **Custom data directory** (`-e mariadb_data_dir=/data/mariadb`): works on a **fresh** install only. Existing data in `/var/lib/mysql` is left untouched, never migrated or deleted.
- **If every node was stopped** (full outage) start the node with the most recent data using `galera_new_cluster`; the playbook does not guess this for you.

## Most used variables

| Variable | Default | Meaning |
|---|---|---|
| `mariadb_version` | `11.4` | Release series |
| `mariadb_data_dir` | `/var/lib/mysql` | Data directory (fresh install only) |
| `mariadb_bind_address` | `127.0.0.1` single / `0.0.0.0` ha | Listen address |
| `mariadb_allowed_cidrs` | `[]` | Client networks for port 3306 |
| `mariadb_admin_password` | empty | Admin account password (Vault) |
| `mariadb_sst_password` | empty | Galera SST account password (Vault) |
| `mariadb_innodb_bp_percent` | `60` | Buffer pool as % of RAM |
| `mariadb_remove_test_db` | `false` | Drop database `test` if present (deletes data, off on purpose) |
| `mariadb_params_override` | `{}` | Any `[mysqld]` setting |

Full list: [reference/mariadb-variables.md](reference/mariadb-variables.md).

## Tags and rollback

Tags: `packages`, `os_tuning`, `security`, `datadir`, `configure`, `service`, `rollback`.

```bash
ansible-playbook playbooks/mariadb_install.yml --tags rollback -e mariadb_mode=ha
```

Stops MariaDB and removes the files this role wrote. Use `--limit md-03` to roll back one node only. Data and packages stay.
