# ClickHouse (single server or replicated cluster)

Playbook: `playbooks/clickhouse_install.yml` · Role: `roles/clickhouse` · Groups: `[clickhouse]` (data nodes), `[clickhouse_keeper]` (HA only)

## Modes (asked when you start the playbook)

| Mode | Inventory | Result |
|---|---|---|
| `single` | 1 host in `[clickhouse]` | One server on `127.0.0.1` |
| `ha` | 2+ hosts in `[clickhouse]` (replicas), 3 or 5 in `[clickhouse_keeper]` | Replicated cluster. **ClickHouse Keeper** (ZooKeeper replacement) coordinates replication |

Skip the question with `-e clickhouse_mode=single|ha`.

Keeper hosts that are also data nodes run Keeper **embedded** in `clickhouse-server` (the standalone Keeper package conflicts with the server package). Keeper-only hosts get a standalone Keeper.

## What you get

- ClickHouse from `packages.clickhouse.com`, channel `lts` (default) or `stable`.
- Settings as drop-ins under `config.d` and `users.d` (network, paths, logging, performance, cluster, keeper). The packaged files stay unchanged.
- `admin` user with a password (hashed with sha256 before writing); the built-in `default` user is limited to localhost.
- System log tables with a time-to-live, optional Prometheus endpoint on `9363`.
- OS tuning (limits, THP off, sysctl), firewall.

## Quick start: single

```bash
cat > secrets.yml <<'EOT'
clickhouse_admin_password: "change-me-long-random-password"
EOT
ansible-vault encrypt secrets.yml
ansible-playbook playbooks/clickhouse_install.yml -e clickhouse_mode=single -e @secrets.yml --ask-vault-pass
clickhouse-client --user admin --password   # on the server
```

## Quick start: HA (3 nodes, Keeper on the same hosts)

```ini
[clickhouse]
ch-01 ansible_host=10.0.0.21
ch-02 ansible_host=10.0.0.22
ch-03 ansible_host=10.0.0.23

[clickhouse_keeper]
ch-01
ch-02
ch-03
```

Secrets in Vault: `clickhouse_admin_password`, `clickhouse_interserver_password`, `clickhouse_cluster_secret`.

```bash
ansible-playbook playbooks/clickhouse_install.yml -e clickhouse_mode=ha -e @secrets.yml --ask-vault-pass \
  -e '{"clickhouse_allowed_cidrs":["10.0.1.0/24"]}'
```

Try replication:

```sql
-- on ch-01
CREATE TABLE default.t ON CLUSTER main (id UInt32, v String)
ENGINE = ReplicatedMergeTree ORDER BY id;
INSERT INTO default.t VALUES (1, 'hello');
-- on ch-02
SELECT * FROM default.t;
```

The cluster name is `main` (`clickhouse_cluster_name`). Check Keeper: `echo mntr | nc ch-01 9181`.

## Most used variables

| Variable | Default | Meaning |
|---|---|---|
| `clickhouse_channel` / `clickhouse_version` | `lts` / latest | Release channel and optional pin (`"24.8"`) |
| `clickhouse_data_dir` | `/var/lib/clickhouse` | Data directory |
| `clickhouse_allowed_cidrs` | `[]` | Client networks |
| `clickhouse_admin_password` | empty | Admin password (Vault) |
| `clickhouse_cluster_name` | `main` | Name used in `ON CLUSTER` |
| `clickhouse_prometheus_enable` | `true` | Metrics on port 9363 |

Full list: [reference/clickhouse-variables.md](reference/clickhouse-variables.md).

## Tags and rollback

Tags: `packages`, `os_tuning`, `firewall`, `keeper`, `configure`, `service`, `rollback`.

```bash
ansible-playbook playbooks/clickhouse_install.yml --tags rollback -e clickhouse_mode=ha
```

Stops the services and removes this role's config and tuning. Data, Keeper logs and packages stay.
