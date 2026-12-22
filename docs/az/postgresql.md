# PostgreSQL (tək server)

Playbook: `playbooks/postgresql_install.yml` · Rol: `roles/postgresql` · Inventory qrupu: `[postgresql]`

## Nə əldə edirsiniz

- Rəsmi PGDG repozitoriyasından PostgreSQL 14 və ya yuxarı, RHEL ailəsi və ya Debian/Ubuntu üzərində.
- Seçdiyiniz qovluqda (`pg_data_dir`) data, checksum aktiv, locale təyin olunmuş.
- **Serverin RAM-ına görə hesablanan** yaddaş parametrləri (shared_buffers, effective_cache_size, work_mem, ...), huge pages ayrılır.
- Hər parametr qrupu öz faylında: `conf.d/NN-ansible-<qrup>.conf`. `postgresql.conf` yenidən yazılmır; yalnız bir `include_dir 'conf.d'` sətri əlavə olunur.
- Təhlükəsiz `pg_hba.conf` (yalnız `scram-sha-256`; `trust` qəbul edilmir).
- Logging və monitorinq: `pg_stat_statements`, `pg_prewarm`, `pg_cron` (versiyaları həmişə quraşdırılmış PostgreSQL ilə uyğun) və `pg_top`.
- OS tuning: sysctl, limitlər, THP söndürülür, I/O scheduler, firewall (firewalld/ufw), SELinux label-ları.
- Əlavələr: `postgres` istifadəçisinin `.bash_profile` dəyişənləri, bin qovluğu `PATH`-da (`/etc/profile.d`), shell alias-ları, log rotasiya, gecə `pg_dumpall --globals` ehtiyat skripti, istəyə görə hostname və `/etc/hosts`.
- Data qovluğunun yanında **təcili ballast fayl** `yer_dolanda_bu_fayli.sil` (1 GB). Disk dolarsa onu silib nəfəs almaq üçün yer qazanırsınız.

## Sürətli başlanğıc

```bash
# 1. dry-run
ansible-playbook playbooks/postgresql_install.yml --check --diff -e pg_version=16 -e pg_data_dir=/pgdata/16/data

# 2. quraşdırma (tətbiq şəbəkənizə qoşulmağa icazə verin)
ansible-playbook playbooks/postgresql_install.yml \
  -e pg_version=16 -e pg_data_dir=/pgdata/16/data \
  -e '{"pg_allowed_cidrs":["10.0.0.0/24"],"pg_listen_addresses":"*"}'
```

Qeydlər:
- `pg_data_dir` üçün mount nöqtəsinin **alt qovluğunu** istifadə edin (`/pgdata/16/data`, `/pgdata` yox). Mount nöqtəsində `lost+found` olur və `initdb` onu qəbul etmir.
- Rol heç vaxt parol qoymur. Tətbiq rollarını sonra özünüz yaradın (Vault): `sudo -u postgres psql`.

## Ən çox istifadə olunan dəyişənlər

| Dəyişən | Defolt | Mənası |
|---|---|---|
| `pg_version` | `16` | Major versiya, 14 və ya yuxarı |
| `pg_data_dir` | `/pgdata/<ver>/data` | Data qovluğu |
| `pg_port` | `5432` | Port |
| `pg_listen_addresses` | `localhost` | Uzaq client-lər üçün `*` və ya ünvan yazın |
| `pg_allowed_cidrs` | `[]` | Qoşula bilən şəbəkələr (`pg_hba` və firewall-u açır) |
| `pg_params_override` | `{}` | İstənilən `postgresql.conf` parametri, `conf.d/99-ansible-overrides.conf`-a yazılır |
| `pg_extensions` | `[pg_stat_statements, pg_prewarm]` | `pg_extension_databases` bazalarında yaradılan extension-lar |
| `pg_manage_hostname` | `false` | Hostname/domain/`/etc/hosts` təyin et (`pg_hostname`, `pg_domain`, `pg_hosts_entries`) |
| `pg_alias_users` | `[root]` | Alias alan istifadəçilər |
| `pg_ballast_enable` / `pg_ballast_size_mb` | `true` / `1024` | Təcili ballast fayl |
| `pg_tune_sysctl`, `pg_hugepages_enable`, `pg_manage_firewall`, `pg_manage_selinux` | `true` | Bir tuning sahəsini söndür |

Qalanı: [reference/postgresql-variables.md](../reference/postgresql-variables.md).

### PostgreSQL parametrini dəyişmək

`postgresql.conf`-u heç vaxt əllə redaktə etməyin. override dəyişənindən istifadə edib yenidən işlədin:

```bash
ansible-playbook playbooks/postgresql_install.yml -e pg_version=16 -e pg_data_dir=/pgdata/16/data \
  -e '{"pg_params_override":{"max_connections":300,"work_mem":"32MB"}}' --tags configure,service
```

Serverdə birdəfəlik əl dəyişikliyi üçün `pgedit` alias-ından istifadə edin: o, rolun heç vaxt üzərinə yazmadığı `conf.d/98-manual.conf` faylını açır.

## Quraşdırmadan sonra

```bash
sudo -u postgres psql -c "select version()"
sudo -u postgres psql -c "select name, setting from pg_settings where name in ('shared_buffers','data_checksums')"
```

Alias-lar (yeni login shell-də): `s`/`se`/`sec`/`sql`, `dbsize`, `killsess`, `pgreload`, `pgedit`, ... Hamısı üçün `alias` yazın.

## Tag-lar

`hostname`, `env`, `aliases`, `os_tuning`, `security`, `initdb`, `configure`, `service`, `ops`, `rollback`.
Nümunə, yalnız konfiqi yenidən tətbiq et: `--tags configure,service`.

## Rollback

```bash
ansible-playbook playbooks/postgresql_install.yml --tags rollback
```

PostgreSQL-i dayandırır və rolun yaratdığı faylları silir (`conf.d` drop-in-ləri, sysctl, limitlər, alias bloku, udev qaydası, cron/ehtiyat skripti, THP unit). **Data qovluğu, ballast fayl və paketlər qalır.**

## Təhlükəsizlik davranışı

- `initdb` yalnız data qovluğu boş olanda işləyir; başqa major versiyalı klasterə toxunmur və onu yüksəltmir.
- Ballast fayl yalnız ölçüsünün ən azı üç qatı boş yer olanda yaradılır.
- Konfiq dəyişiklikləri PostgreSQL-i yalnız lazım olanda restart edir (`pg_allow_restart: true`).
