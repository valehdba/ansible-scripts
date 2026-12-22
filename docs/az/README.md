# Sənədlər (Azərbaycan dilində)

Bu repozitoriyadakı hər playbook üçün sadə dildə bələdçilər. İngiliscə versiya: [../README.md](../README.md).

| Başlayın | Nə üçündür |
|---|---|
| [Başlanğıc](getting-started.md) | Bir dəfəlik hazırlıq: Ansible, inventory, SSH, parollar, işləmə qaydası. **Əvvəlcə bunu oxuyun.** |
| [PostgreSQL (tək server)](postgresql.md) | Tuning, `conf.d`, extension-lar və alias-larla bir PostgreSQL server. |
| [pgBackRest ehtiyat nüsxələri](pgbackrest.md) | PostgreSQL / Patroni üçün backup, WAL arxivi və point-in-time recovery. |
| [Patroni klasteri](patroni.md) | n node-lu PostgreSQL yüksək əlçatanlıq (Patroni + etcd + HAProxy). |
| [MariaDB](mariadb.md) | Tək MariaDB və ya 3+ node-lu Galera klasteri. |
| [Redis](redis.md) | Tək Redis və ya replikasiya + Sentinel failover. |
| [ClickHouse](clickhouse.md) | Tək ClickHouse və ya Keeper ilə replikasiyalı klaster. |
| [Problemlərin həlli](troubleshooting.md) | Tez-tez rast gəlinən xətalar. |
| [Dəyişənlər cədvəli](../reference/) | Bütün rolların bütün dəyişənləri (ingiliscə, avtomatik yaradılır). |

## Mənə hansı playbook lazımdır?

| İstəyirəm... | İstifadə edin |
|---|---|
| Tək PostgreSQL server | `playbooks/postgresql_install.yml` |
| PostgreSQL üçün backup və point-in-time recovery | `playbooks/pgbackrest_install.yml` |
| Server çöksə avtomatik keçid edən PostgreSQL | `playbooks/patroni_install.yml` |
| MariaDB, tək və ya Galera | `playbooks/mariadb_install.yml` |
| Redis, tək və ya Sentinel ilə | `playbooks/redis_install.yml` |
| ClickHouse, tək və ya replikasiyalı | `playbooks/clickhouse_install.yml` |

## Bütün playbook-lara aid qaydalar

1. **Əvvəlcə dry-run.** `--check --diff` əlavə edin: nəyin dəyişəcəyini göstərir, heç nə dəyişmir.
2. **Təkrar işə salmaq təhlükəsizdir.** İkinci dəfə işə salanda heç nə dəyişmir. Dəyişəni dəyişdikdən sonra yenidən işə salın.
3. **Data heç vaxt silinmir.** Nə quraşdırma, nə təkrar run, nə də rollback silir.
4. **Parollar git-də olmur.** Parollar Ansible Vault faylından və ya `-e` ilə verilir. Lazımi parol yoxdursa playbook aydın mesajla dayanır.
5. **Rollback var.** `--tags rollback` servisləri dayandırır və bu repozitoriyanın yazdığı konfiqi silir. Data, paketlər və loglar qalır.
6. **Paketin öz konfiq faylları dəyişdirilmir.** Rollar öz kiçik faylını (drop-in) əlavə edir; beləliklə paket yeniləmələri təmiz qalır və nəyi dəyişdiyimiz aydın görünür.
7. **Bir klasterin bütün node-larında eyni OS istifadə edin** (eyni distributiv və versiya). Bu, xüsusilə PostgreSQL/Patroni replikasiyası üçün vacibdir.
