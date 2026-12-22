# MariaDB (tək server və ya Galera klasteri)

Playbook: `playbooks/mariadb_install.yml` · Rol: `roles/mariadb` · Inventory qrupu: `[mariadb]`

## Rejimlər (playbook başlayanda soruşulur)

| Rejim | `[mariadb]`-də host sayı | Nəticə |
|---|---|---|
| `single` | 1 | Bir MariaDB server, defolt olaraq `127.0.0.1`-də dinləyir |
| `ha` | 3, 5, 7 ... (tək say) | **Galera Cluster**: hər node yazı qəbul edir, data sinxron kopyalanır, node əlavə etmək üçün `mariabackup` istifadə olunur |

Sualı keçmək üçün `-e mariadb_mode=single` və ya `-e mariadb_mode=ha`.

## Nə əldə edirsiniz

- Rəsmi repozitoriyadan MariaDB, defolt seriya `11.4` (`mariadb_version`; 10.11 və 11.8 də olar).
- Ayarlar `90`-`95` fayllarına bölünür (`server`, `innodb`, `logging`, `binlog`, `performance`, `galera`), üstəgəl `96-ansible-sst.cnf` (SST parolu, yalnız root/mysql oxuya bilər) və `99-ansible-overrides.cnf` (sizin ayarlarınız).
- `innodb_buffer_pool_size` və redo log RAM-a görə hesablanır, slow-query log logrotate ilə.
- Sərtləşdirmə: anonim istifadəçilər silinir, parollu `admin` hesabı, `root` socket girişini saxlayır, `local_infile` söndürülür. SQL stdin ilə verilir, buna görə parol proses siyahısında görünmür.
- OS tuning (sysctl, THP, I/O scheduler, limitlər), firewall (3306 və Galera portları 4567, 4568, 4444 yalnız node-lar arasında), fərdi data qovluğu üçün SELinux/AppArmor.

## Sürətli başlanğıc: single

```bash
cat > secrets.yml <<'EOT'
mariadb_admin_password: "uzun-tesadufi-parol"
EOT
ansible-vault encrypt secrets.yml

ansible-playbook playbooks/mariadb_install.yml --check --diff -e mariadb_mode=single -e @secrets.yml --ask-vault-pass
ansible-playbook playbooks/mariadb_install.yml -e mariadb_mode=single -e @secrets.yml --ask-vault-pass
```

Yalnız lokal dinləyən tək server üçün parol məcburi deyil; server şəbəkə ünvanında dinləyən kimi məcburi olur.

## Sürətli başlanğıc: Galera (3 node)

Inventory:

```ini
[mariadb]
md-01 ansible_host=10.0.0.41
md-02 ansible_host=10.0.0.42
md-03 ansible_host=10.0.0.43
```

Vault-da parollar (hər biri ən azı 16 simvol): `mariadb_admin_password`, `mariadb_sst_password`.

```bash
ansible-playbook playbooks/mariadb_install.yml -e mariadb_mode=ha -e @secrets.yml --ask-vault-pass \
  -e '{"mariadb_allowed_cidrs":["10.0.1.0/24"]}'
```

Nə baş verir: bütün node-lar quraşdırılır və konfiqurasiya olunur, **ilk host (əlifba sırası ilə) klasteri bootstrap edir**, digərləri bir-bir qoşulur və playbook hər node-un `wsrep_cluster_size = 3`, `Synced`, `wsrep_ready = ON` olduğunu yoxlayır.

Əllə yoxlama:

```bash
mariadb -uadmin -p -h127.0.0.1 -e "SHOW STATUS LIKE 'wsrep_cluster_size'"
```

## Gündəlik əməliyyatlar

- **Parametr dəyişmək**: `-e '{"mariadb_params_override":{"max_connections":500}}'` və yenidən işlədin. Galera rejimində node-lar **bir-bir restart olunur** və növbəti node yalnız əvvəlkisi yenidən `Synced` olanda başlayır.
- **Node əlavə etmək**: inventory-yə əlavə edin və yenidən işlədin. Klaster ölçüsü tək say qalmalıdır.
- **Fərdi data qovluğu** (`-e mariadb_data_dir=/data/mariadb`): yalnız **təzə** quraşdırmada işləyir. `/var/lib/mysql`-dəki mövcud data toxunulmaz qalır, köçürülmür və silinmir.
- **Bütün node-lar dayanıbsa** (tam outage), ən yeni dataya malik node-u `galera_new_cluster` ilə başladın; playbook bunu sizin yerinizə təxmin etmir.

## Ən çox istifadə olunan dəyişənlər

| Dəyişən | Defolt | Mənası |
|---|---|---|
| `mariadb_version` | `11.4` | Release seriyası |
| `mariadb_data_dir` | `/var/lib/mysql` | Data qovluğu (yalnız təzə quraşdırma) |
| `mariadb_bind_address` | single: `127.0.0.1` / ha: `0.0.0.0` | Dinləmə ünvanı |
| `mariadb_allowed_cidrs` | `[]` | 3306 portu üçün client şəbəkələri |
| `mariadb_admin_password` | boş | Admin hesabının parolu (Vault) |
| `mariadb_sst_password` | boş | Galera SST hesabının parolu (Vault) |
| `mariadb_innodb_bp_percent` | `60` | Buffer pool, RAM-ın faizi |
| `mariadb_remove_test_db` | `false` | Varsa `test` bazasını sil (data silir, qəsdən söndürülüb) |
| `mariadb_params_override` | `{}` | İstənilən `[mysqld]` ayarı |

Tam siyahı: [reference/mariadb-variables.md](../reference/mariadb-variables.md).

## Tag-lar və rollback

Tag-lar: `packages`, `os_tuning`, `security`, `datadir`, `configure`, `service`, `rollback`.

```bash
ansible-playbook playbooks/mariadb_install.yml --tags rollback -e mariadb_mode=ha
```

MariaDB-ni dayandırır və rolun yazdığı faylları silir. Yalnız bir node üçün `--limit md-03` istifadə edin. Data və paketlər qalır.
