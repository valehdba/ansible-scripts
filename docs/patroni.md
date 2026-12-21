# Patroni cluster (PostgreSQL high availability, n nodes)

Playbook: `playbooks/patroni_install.yml` · Role: `roles/patroni` · Groups: `[patroni]` (database nodes), `[etcd]` (optional)

## What it builds

```mermaid
flowchart LR
  App[Application] -->|5000 primary / 5001 replicas| HA[HAProxy on every node]
  HA --> N1[(node 1 Patroni + PostgreSQL)]
  HA --> N2[(node 2 Patroni + PostgreSQL)]
  HA --> N3[(node 3 Patroni + PostgreSQL)]
  N1 <--> E[(etcd cluster)]
  N2 <--> E
  N3 <--> E
```

- **PostgreSQL** (PGDG, version 14 or newer). One node is the *leader* (read/write), the others are *replicas* (streaming replication).
- **Patroni** runs PostgreSQL on every node and decides who is leader. If the leader fails, a replica is promoted automatically. The old leader returns as a replica (`pg_rewind`).
- **etcd** (the "DCS") stores who is leader. Default: etcd runs on the same nodes as Patroni. Put hosts in `[etcd]` to use separate ones.
- **HAProxy** (optional, on every database node): port **5000** always reaches the current primary, port **5001** load-balances the replicas. Applications do not need to know who is leader.

## Requirements

- 2 or more hosts in `[patroni]` (**3 recommended**). etcd needs an **odd** number: 1 (test only), 3, 5 or 7.
- **Same OS and version on all nodes.** Replicas copy the data files, so glibc/locale must be identical.
- Four secrets, each at least 16 characters (Vault): `patroni_superuser_password`, `patroni_replication_password`, `patroni_rewind_password`, `patroni_restapi_password`.
- Nodes must reach each other on: 5432 (PostgreSQL), 8008 (Patroni API), 2379/2380 (etcd). The role opens these in the firewall only for the cluster nodes.

## Quick start

Inventory:

```ini
[patroni]
pg-01 ansible_host=10.0.0.51
pg-02 ansible_host=10.0.0.52
pg-03 ansible_host=10.0.0.53

[etcd]
# leave empty: etcd runs on the three nodes above
```

```bash
ansible-vault create secrets.yml     # the four passwords
ansible-playbook playbooks/patroni_install.yml --check --diff -e @secrets.yml --ask-vault-pass
ansible-playbook playbooks/patroni_install.yml -e @secrets.yml --ask-vault-pass \
  -e patroni_pg_version=16 -e '{"patroni_allowed_cidrs":["10.0.1.0/24"]}'
```

Order of events: packages and tuning on all nodes → etcd starts on all etcd members and is checked → Patroni starts on the **first host (alphabetical)** which creates the cluster (`initdb`) → the other nodes start **one at a time** and clone the leader with `pg_basebackup` → HAProxy starts → the play waits until there is exactly one leader and all members are `running`/`streaming`.

## Check the cluster

On any database node:

```bash
patronictl list                      # wrapper installed by the role
```

```text
| Member | Host       | Role    | State     | TL | Lag |
| pg-01  | 10.0.0.51  | Leader  | running   |  1 |     |
| pg-02  | 10.0.0.52  | Replica | streaming |  1 |   0 |
| pg-03  | 10.0.0.53  | Replica | streaming |  1 |   0 |
```

Connect through HAProxy:

```bash
psql -h 10.0.0.51 -p 5000 -U postgres      # always the primary
psql -h 10.0.0.51 -p 5001 -U postgres      # a replica (read only)
```

## Daily operations (use `patronictl`, not systemctl, for PostgreSQL)

| Task | Command |
|---|---|
| Planned leader change | `patronictl switchover` (asks leader and candidate) |
| Restart PostgreSQL on a node | `patronictl restart pgcluster pg-02` |
| Reload / see config in the DCS | `patronictl show-config`, `patronictl edit-config` |
| Reinitialise a broken replica | `patronictl reinit pgcluster pg-03` |
| Pause automatic failover (maintenance) | `patronictl pause` / `patronictl resume` |

**Important:** the `bootstrap.dcs` settings (PostgreSQL parameters, `ttl`, `synchronous_mode`, ...) are used **only once**, when the cluster is created. After that change them with `patronictl edit-config`, not by re-running the playbook. Re-running the playbook is still safe: it updates packages/config files of Patroni, etcd and HAProxy and reports `changed=0` when nothing differs.

## Most used variables

| Variable | Default | Meaning |
|---|---|---|
| `patroni_cluster_name` | `pgcluster` | Cluster (scope) name |
| `patroni_pg_version` | `16` | PostgreSQL major version (14+) |
| `patroni_pg_data_dir` | `/pgdata/<ver>/data` | Data directory (must be empty on first run) |
| `patroni_allowed_cidrs` | `[]` | Client networks (PostgreSQL + HAProxy ports) |
| `patroni_pg_params_override` | `{}` | PostgreSQL parameters stored at bootstrap |
| `patroni_synchronous_mode` | `false` | `true` = no data loss on failover (writes wait for a replica) |
| `patroni_haproxy_enable` | `true` | Install HAProxy (5000/5001) |
| `patroni_ttl` / `patroni_loop_wait` | `30` / `10` | Failover timing (seconds) |
| `patroni_etcd_version` | `3.5.17` | etcd release (checksum verified) |
| `patroni_version` | latest | Pin Patroni (pip) |

Full list: [reference/patroni-variables.md](reference/patroni-variables.md).

## Tags and rollback

Tags: `packages`, `os_tuning`, `security`, `etcd`, `patroni`, `haproxy`, `service`, `rollback`.

```bash
ansible-playbook playbooks/patroni_install.yml --tags rollback
ansible-playbook playbooks/patroni_install.yml --tags rollback --limit pg-03     # one node only
```

Stops Patroni, HAProxy and etcd and removes the config and tuning files. **PostgreSQL data, etcd data, packages and logs stay.** The cluster state is still stored in etcd; if you later create a new cluster with the same name, remove the old state deliberately first (`patronictl remove pgcluster`).

## Safety behaviour

- The role refuses to start Patroni on a node whose data directory is not empty and that Patroni does not manage yet. Nothing is changed.
- PostgreSQL is never started by the distro service; Patroni owns it. On Debian/Ubuntu the automatic `main` cluster is disabled.
- etcd runs without TLS or password. Keep the etcd ports reachable only from the cluster nodes (the firewall tasks do this) and consider a private network.
