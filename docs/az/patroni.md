# Patroni klasteri (PostgreSQL yüksək əlçatanlıq, n node)

Playbook: `playbooks/patroni_install.yml` · Rol: `roles/patroni` · Qruplar: `[patroni]` (baza node-ları), `[etcd]` (istəyə görə)

## Nə qurur

```mermaid
flowchart LR
  App[Tətbiq] -->|5000 primary / 5001 replikalar| HA[Hər node-da HAProxy]
  HA --> N1[(node 1 Patroni + PostgreSQL)]
  HA --> N2[(node 2 Patroni + PostgreSQL)]
  HA --> N3[(node 3 Patroni + PostgreSQL)]
  N1 <--> E[(etcd klasteri)]
  N2 <--> E
  N3 <--> E
```

- **PostgreSQL** (PGDG, versiya 14 və ya yuxarı). Bir node *lider*dir (oxu/yaz), digərləri *replika*dır (streaming replikasiya).
- **Patroni** hər node-da PostgreSQL-i idarə edir və kimin lider olacağını təyin edir. Lider çöksə, replika avtomatik lider olur. Köhnə lider replika kimi qayıdır (`pg_rewind`).
- **etcd** ("DCS") kimin lider olduğunu saxlayır. Defolt: etcd Patroni ilə eyni node-larda işləyir. Ayrı hostlar üçün onları `[etcd]`-yə yazın.
- **HAProxy** (istəyə görə, hər baza node-unda): **5000** portu həmişə cari primary-yə, **5001** portu replikalara yönəldir. Tətbiq kimin lider olduğunu bilməli deyil.

## Tələblər

- `[patroni]`-də 2 və ya daha çox host (**3 tövsiyə olunur**). etcd üçün say **tək** olmalıdır: 1 (yalnız test), 3, 5 və ya 7.
- **Bütün node-larda eyni OS və versiya.** Replikalar data fayllarını kopyalayır, ona görə glibc/locale eyni olmalıdır.
- Hər biri ən azı 16 simvol olan dörd parol (Vault): `patroni_superuser_password`, `patroni_replication_password`, `patroni_rewind_password`, `patroni_restapi_password`.
- Node-lar bir-birinə bu portlarla çata bilməlidir: 5432 (PostgreSQL), 8008 (Patroni API), 2379/2380 (etcd). Rol bunları firewall-da yalnız klaster node-ları üçün açır.

## Sürətli başlanğıc

Inventory:

```ini
[patroni]
pg-01 ansible_host=10.0.0.51
pg-02 ansible_host=10.0.0.52
pg-03 ansible_host=10.0.0.53

[etcd]
# boş saxlayın: etcd yuxarıdakı üç node-da işləyəcək
```

```bash
ansible-vault create secrets.yml     # dörd parol
ansible-playbook playbooks/patroni_install.yml --check --diff -e @secrets.yml --ask-vault-pass
ansible-playbook playbooks/patroni_install.yml -e @secrets.yml --ask-vault-pass \
  -e patroni_pg_version=16 -e '{"patroni_allowed_cidrs":["10.0.1.0/24"]}'
```

Hadisələrin ardıcıllığı: bütün node-larda paketlər və tuning → etcd bütün üzvlərdə başlayır və yoxlanır → Patroni **ilk hostda (əlifba sırası ilə)** başlayıb klasteri yaradır (`initdb`) → digər node-lar **bir-bir** başlayır və liderdən `pg_basebackup` ilə klon alır → HAProxy başlayır → playbook tam bir lider olana və bütün üzvlər `running`/`streaming` olana qədər gözləyir.

## Klasteri yoxlamaq

İstənilən baza node-unda:

```bash
patronictl list                      # rolun quraşdırdığı wrapper
```

```text
| Member | Host       | Role    | State     | TL | Lag |
| pg-01  | 10.0.0.51  | Leader  | running   |  1 |     |
| pg-02  | 10.0.0.52  | Replica | streaming |  1 |   0 |
| pg-03  | 10.0.0.53  | Replica | streaming |  1 |   0 |
```

HAProxy vasitəsilə qoşulmaq:

```bash
psql -h 10.0.0.51 -p 5000 -U postgres      # həmişə primary
psql -h 10.0.0.51 -p 5001 -U postgres      # replika (yalnız oxu)
```

## Gündəlik əməliyyatlar (PostgreSQL üçün systemctl yox, `patronictl` istifadə edin)

| Tapşırıq | Əmr |
|---|---|
| Planlı lider dəyişməsi | `patronictl switchover` (lideri və namizədi soruşur) |
| Node-da PostgreSQL restart | `patronictl restart pgcluster pg-02` |
| DCS-dəki konfiqə bax / dəyiş | `patronictl show-config`, `patronictl edit-config` |
| Xarab replikanı yenidən qur | `patronictl reinit pgcluster pg-03` |
| Texniki iş üçün avtomatik failover-i dayandır | `patronictl pause` / `patronictl resume` |

**Vacib:** `bootstrap.dcs` ayarları (PostgreSQL parametrləri, `ttl`, `synchronous_mode`, ...) **yalnız bir dəfə**, klaster yaradılanda istifadə olunur. Sonra onları playbook-u yenidən işlətməklə yox, `patronictl edit-config` ilə dəyişin. Playbook-u təkrar işlətmək yenə də təhlükəsizdir: Patroni, etcd və HAProxy fayllarını/paketlərini yeniləyir, fərq yoxdursa `changed=0` göstərir.

## Ən çox istifadə olunan dəyişənlər

| Dəyişən | Defolt | Mənası |
|---|---|---|
| `patroni_cluster_name` | `pgcluster` | Klaster (scope) adı |
| `patroni_pg_version` | `16` | PostgreSQL major versiyası (14+) |
| `patroni_pg_data_dir` | `/pgdata/<ver>/data` | Data qovluğu (ilk run-da boş olmalıdır) |
| `patroni_allowed_cidrs` | `[]` | Client şəbəkələri (PostgreSQL + HAProxy portları) |
| `patroni_pg_params_override` | `{}` | Bootstrap zamanı saxlanan PostgreSQL parametrləri |
| `patroni_synchronous_mode` | `false` | `true` = failover-də data itkisi yoxdur (yazı replikanı gözləyir) |
| `patroni_haproxy_enable` | `true` | HAProxy quraşdır (5000/5001) |
| `patroni_ttl` / `patroni_loop_wait` | `30` / `10` | Failover vaxtları (saniyə) |
| `patroni_etcd_version` | `3.5.17` | etcd release (checksum yoxlanır) |
| `patroni_version` | ən son | Patroni versiyası (pip) |

Tam siyahı: [reference/patroni-variables.md](../reference/patroni-variables.md).

## Tag-lar və rollback

Tag-lar: `packages`, `os_tuning`, `security`, `etcd`, `patroni`, `haproxy`, `service`, `rollback`.

```bash
ansible-playbook playbooks/patroni_install.yml --tags rollback
ansible-playbook playbooks/patroni_install.yml --tags rollback --limit pg-03     # yalnız bir node
```

Patroni, HAProxy və etcd-ni dayandırır, konfiq və tuning fayllarını silir. **PostgreSQL datası, etcd datası, paketlər və loglar qalır.** Klaster vəziyyəti hələ etcd-də saxlanır; sonra eyni adla yeni klaster yaradacaqsınızsa, köhnə vəziyyəti əvvəlcə qəsdən silin (`patronictl remove pgcluster`).

## Təhlükəsizlik davranışı

- Data qovluğu boş olmayan və Patroni-nin hələ idarə etmədiyi node-da Patroni-ni başlatmaqdan rol imtina edir. Heç nə dəyişmir.
- PostgreSQL heç vaxt distro servisi ilə başlamır; onu Patroni idarə edir. Debian/Ubuntu-da avtomatik `main` klaster söndürülür.
- etcd TLS və parolsuz işləyir. etcd portlarını yalnız klaster node-ları üçün əlçatan saxlayın (firewall tapşırıqları bunu edir) və özəl şəbəkədən istifadə etməyi düşünün.
