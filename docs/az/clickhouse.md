# ClickHouse (tək server və ya replikasiyalı klaster)

Playbook: `playbooks/clickhouse_install.yml` · Rol: `roles/clickhouse` · Qruplar: `[clickhouse]` (data node-ları), `[clickhouse_keeper]` (yalnız HA)

## Rejimlər (playbook başlayanda soruşulur)

| Rejim | Inventory | Nəticə |
|---|---|---|
| `single` | `[clickhouse]`-də 1 host | `127.0.0.1`-də bir server |
| `ha` | `[clickhouse]`-də 2+ host (replikalar), `[clickhouse_keeper]`-də 3 və ya 5 | Replikasiyalı klaster. **ClickHouse Keeper** (ZooKeeper əvəzi) replikasiyanı koordinasiya edir |

Sualı keçmək üçün `-e clickhouse_mode=single|ha`.

Həm data node-u, həm Keeper olan hostlarda Keeper `clickhouse-server`-in **içində** (embedded) işləyir (ayrıca Keeper paketi server paketi ilə konflikt edir). Yalnız Keeper olan hostlarda ayrıca Keeper qurulur.

## Nə əldə edirsiniz

- `packages.clickhouse.com`-dan ClickHouse, kanal `lts` (defolt) və ya `stable`.
- Ayarlar `config.d` və `users.d` altında drop-in kimi (şəbəkə, yollar, logging, performans, klaster, keeper). Paketin faylları dəyişmir.
- Parollu `admin` istifadəçisi (yazılmazdan əvvəl sha256 ilə hash olunur); daxili `default` istifadəçi yalnız localhost-a məhdudlaşdırılır.
- Time-to-live ilə system log cədvəlləri, istəyə görə `9363` portunda Prometheus endpoint.
- OS tuning (limitlər, THP söndürülür, sysctl), firewall.

## Sürətli başlanğıc: single

```bash
cat > secrets.yml <<'EOT'
clickhouse_admin_password: "uzun-tesadufi-parol"
EOT
ansible-vault encrypt secrets.yml
ansible-playbook playbooks/clickhouse_install.yml -e clickhouse_mode=single -e @secrets.yml --ask-vault-pass
clickhouse-client --user admin --password   # serverdə
```

## Sürətli başlanğıc: HA (3 node, Keeper eyni hostlarda)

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

Vault-da parollar: `clickhouse_admin_password`, `clickhouse_interserver_password`, `clickhouse_cluster_secret`.

```bash
ansible-playbook playbooks/clickhouse_install.yml -e clickhouse_mode=ha -e @secrets.yml --ask-vault-pass \
  -e '{"clickhouse_allowed_cidrs":["10.0.1.0/24"]}'
```

Replikasiyanı sınayın:

```sql
-- ch-01-də
CREATE TABLE default.t ON CLUSTER main (id UInt32, v String)
ENGINE = ReplicatedMergeTree ORDER BY id;
INSERT INTO default.t VALUES (1, 'hello');
-- ch-02-də
SELECT * FROM default.t;
```

Klaster adı `main`-dir (`clickhouse_cluster_name`). Keeper yoxlaması: `echo mntr | nc ch-01 9181`.

## Ən çox istifadə olunan dəyişənlər

| Dəyişən | Defolt | Mənası |
|---|---|---|
| `clickhouse_channel` / `clickhouse_version` | `lts` / ən son | Release kanalı və istəyə görə versiya (`"24.8"`) |
| `clickhouse_data_dir` | `/var/lib/clickhouse` | Data qovluğu |
| `clickhouse_allowed_cidrs` | `[]` | Client şəbəkələri |
| `clickhouse_admin_password` | boş | Admin parolu (Vault) |
| `clickhouse_cluster_name` | `main` | `ON CLUSTER`-də istifadə olunan ad |
| `clickhouse_prometheus_enable` | `true` | 9363 portunda metrikalar |

Tam siyahı: [reference/clickhouse-variables.md](../reference/clickhouse-variables.md).

## Tag-lar və rollback

Tag-lar: `packages`, `os_tuning`, `firewall`, `keeper`, `configure`, `service`, `rollback`.

```bash
ansible-playbook playbooks/clickhouse_install.yml --tags rollback -e clickhouse_mode=ha
```

Servisləri dayandırır, rolun konfiqini və tuning-ini silir. Data, Keeper logları və paketlər qalır.
