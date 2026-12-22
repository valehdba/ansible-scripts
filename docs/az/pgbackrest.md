# pgBackRest (PostgreSQL üçün backup)

Playbook: `playbooks/pgbackrest_install.yml` · Rol: `roles/pgbackrest` · Inventory qrupu: `[pgbackrest]`

## Nə əldə edirsiniz

- PGDG repozitoriyasından pgBackRest (`postgresql_install.yml` / `patroni_install.yml`-in artıq əlavə etdiyi repozitoriya).
- **Fasiləsiz WAL arxivi** (`archive_mode=on`, `archive_command`): yalnız backup anına yox, istənilən zaman nöqtəsinə bərpa edə bilərsiniz.
- Bir **stanza** (backup olunan klasterin adı), yaradılır və yoxlanılır (`pgbackrest check`), üstəgəl **ilk full backup**.
- `/etc/pgbackrest/pgbackrest.conf` (0640, sahibi `postgres`): zstd sıxma, paralel proseslər (CPU-nun yarısı, 1-dən 4-ə), asinxron WAL push, sürətli checkpoint, retention.
- **Cədvəl** (`/etc/cron.d/pgbackrest`): hər bazar full backup, digər günlər differential backup, saat 01:30. `/usr/local/bin/pgbackrest-scheduled` skripti hər node-da işləyir, amma **yalnız primary backup alır**; replikalar səssiz çıxır. Failover-dən sonra heç nəyi dəyişmək lazım deyil.
- `/var/log/pgbackrest` üçün log rotasiya.
- İstəyə görə repozitoriyanın **şifrələnməsi** (`aes-256-cbc`).

## Rejim seçin

| Rejim | Nə üçün | PostgreSQL parametrlərini kim təyin edir |
|---|---|---|
| `standalone` (defolt) | `postgresql_install.yml` ilə qurulmuş serverlər | `conf.d/97-ansible-pgbackrest.conf` drop-in faylı |
| `patroni` | `patroni_install.yml` klasterinin bütün node-ları | `patronictl edit-config` (etcd-də saxlanır, rolling restart) |

Və repozitoriya tipi:

| Repozitoriya | Nə üçün |
|---|---|
| `posix` (defolt) | Lokal qovluq `/var/lib/pgbackrest`. **Başqa diskdə/serverdə olsun (NFS, SAN). Data ilə eyni diskdəki backup backup deyil.** |
| `s3` | AWS S3 və ya S3 uyğun saxlayıcı (MinIO, Ceph, ...). Patroni üçün tövsiyə olunur. |

**Patroni-də bütün node-lar BİR repozitoriyadan istifadə etməlidir.** Əks halda failover-dən sonra yeni primary öz boş repozitoriyasına arxivləyəcək. Patroni rejimində sadə lokal qovluqla playbook davam etmir; bütün node-larda eyni paylaşılan yol qoşulubsa `-e pgbackrest_repo_shared=true` ilə təsdiq edin.

## Sürətli başlanğıc: tək server

Inventory:

```ini
[pgbackrest]
pg-dev-01
```

```bash
ansible-vault create secrets.yml      # pgbackrest_cipher_pass: "ən-azı-16-təsadüfi-simvol"
ansible-playbook playbooks/pgbackrest_install.yml --check --diff -e pgbackrest_pg_version=16 -e @secrets.yml --ask-vault-pass
ansible-playbook playbooks/pgbackrest_install.yml -e pgbackrest_pg_version=16 -e @secrets.yml --ask-vault-pass
```

PostgreSQL üçün `/pgdata/<versiya>/data`-dan fərqli data qovluğu işlətmisinizsə, `pgbackrest_pg_data_dir`-i ona uyğun verin.
**İlk run PostgreSQL-i bir dəfə restart edir**, çünki `archive_mode` `off`-dan `on`-a keçir. Restart-ı özünüz etmək üçün `-e pgbackrest_allow_restart=false` istifadə edin.

## Sürətli başlanğıc: S3 repozitoriyası

```yaml
# secrets.yml (Vault)
pgbackrest_cipher_pass: "ən-azı-16-təsadüfi-simvol"
pgbackrest_s3_key: "ACCESS_KEY"
pgbackrest_s3_key_secret: "SECRET_KEY"
```

```bash
ansible-playbook playbooks/pgbackrest_install.yml -e @secrets.yml --ask-vault-pass -e pgbackrest_pg_version=16 \
  -e pgbackrest_repo_type=s3 -e pgbackrest_repo_path=/pgbackrest \
  -e pgbackrest_s3_bucket=my-pg-backups -e pgbackrest_s3_endpoint=s3.eu-central-1.amazonaws.com \
  -e pgbackrest_s3_region=eu-central-1
```

MinIO və əksər digər saxlayıcılar üçün `-e pgbackrest_s3_uri_style=path` əlavə edin. Bucket əvvəlcədən mövcud olmalıdır.

## Sürətli başlanğıc: Patroni klasteri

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

Stanza kimi Patroni klaster adını (`patroni_cluster_name`) istifadə edin. Rol `archive_mode`/`archive_command`-ı klaster konfiqurasiyasında bir dəfə təyin edir, sonra lazım olan üzvləri restart edir (Patroni onları bir-bir restart edir).

## İşlədiyini yoxlamaq

```bash
sudo -u postgres pgbackrest --stanza=main info      # backup-lar, WAL aralığı, şifrələmə
sudo -u postgres pgbackrest --stanza=main check     # konfiqurasiya + arxivləmə
tail /var/log/pgbackrest/scheduled.log              # cron backup-larının nəticəsi
```

Əllə backup: `sudo -u postgres pgbackrest --stanza=main --type=full backup`.

## Bərpa (restore) həmişə əllə, qəsdən

Playbook heç vaxt restore etmir: restore data qovluğunun üzərinə yazır. Ən çox rast gəlinən hallar (əvvəlcə PostgreSQL-i dayandırın; Patroni-də node-da Patroni-ni dayandırın və `patronictl` ilə pause/reinit edin):

```bash
# 1. Ən son vəziyyət (son backup + bütün arxivlənmiş WAL)
sudo -u postgres pgbackrest --stanza=main --delta restore

# 2. Zaman nöqtəsinə
sudo -u postgres pgbackrest --stanza=main --delta --type=time "--target=2026-12-22 10:15:00+00" --target-action=promote restore

# 3. Başqa boş qovluğa (production-a toxunmadan backup-ı test et)
sudo -u postgres pgbackrest --stanza=main --pg1-path=/restoretest restore
```

Sonra PostgreSQL-i başladın. `--delta` artıq düzgün olan faylları saxlayır, böyük bazalarda xeyli sürətlidir.
**Backup-a düşməyənlər:** Debian/Ubuntu-da `postgresql.conf`, `pg_hba.conf` və `conf.d` drop-in-ləri data qovluğundan kənarda, `/etc/postgresql/<versiya>/main`-dədir. Yeni serverdə `postgresql_install.yml`-i yenidən işlədin (onları yaradır) və ya kopyalayın. RHEL-də onlar data qovluğundadır və backup olunur.
**Restore-u mütəmadi test edin.** Test olunmamış backup yalnız ümiddir. Rol ayrı qovluğa restore ilə, WAL replay daxil, test edilib.

## Ən çox istifadə olunan dəyişənlər

| Dəyişən | Defolt | Mənası |
|---|---|---|
| `pgbackrest_mode` | `standalone` | `standalone` və ya `patroni` |
| `pgbackrest_pg_version` | `16` | PostgreSQL major versiyası |
| `pgbackrest_pg_data_dir` | `/pgdata/<ver>/data` | Data qovluğu |
| `pgbackrest_stanza` | `main` | Stanza adı (Patroni: klaster adı) |
| `pgbackrest_repo_type` / `pgbackrest_repo_path` | `posix` / `/var/lib/pgbackrest` | Repozitoriya |
| `pgbackrest_cipher_pass` | boş | Şifrələmə parolu (Vault). **İtirsəniz backup-ları itirirsiniz.** |
| `pgbackrest_retention_full` / `_diff` | `2` / `6` | Saxlanan backup sayı; köhnələri və WAL-ları avtomatik silinir |
| `pgbackrest_full_dow`, `pgbackrest_backup_hour`, `pgbackrest_backup_minute` | `0`, `1`, `30` | Cədvəl |
| `pgbackrest_schedule_enable` | `true` | Cron cədvəlini qur |
| `pgbackrest_initial_backup` | `true` | Stanza yaradılandan sonra ilk full backup |
| `pgbackrest_archive_push_queue_max` | boş | Təhlükəsizlik klapanı, aşağıya baxın |
| `pgbackrest_allow_restart` | `true` | `archive_mode` üçün birdəfəlik restart-a icazə |

Tam siyahı: [reference/pgbackrest-variables.md](../reference/pgbackrest-variables.md).

**Disk təhlükəsizliyi:** repozitoriya əlçatmaz olsa, PostgreSQL arxivlənməmiş WAL-ı `pg_wal`-da saxlayır və disk dola bilər. `pg_stat_archiver`-i və repozitoriyanı izləyin. `pgbackrest_archive_push_queue_max` (məsələn `16GiB`) təyin etsəniz, pgBackRest bu ölçüdən artıq növbədəki WAL-ı atır və primary-ni qoruyur; əvəzində növbəti full backup-a qədər point-in-time recovery qırılır.

## Tag-lar və rollback

Tag-lar: `packages`, `configure`, `archiving`, `stanza`, `rollback`.

```bash
ansible-playbook playbooks/pgbackrest_install.yml --tags rollback -e pgbackrest_pg_version=16
```

Cron cədvəlini, skripti, log rotasiyanı, arxiv ayarlarını (standalone: drop-in + `archive_mode` yenidən `off` olsun deyə PostgreSQL restart; Patroni: klaster konfiqurasiyasından silinir, rolling restart) və `pgbackrest.conf`-u silir (nüsxəsi `pgbackrest.conf.removed-by-rollback` kimi qalır, içində parollar var, lazım olmayanda silin). **Bütün backup və WAL-ları olan repozitoriya, PostgreSQL datası və paket qalır.**
