# Redis (tək server və ya replikasiya + Sentinel)

Playbook: `playbooks/redis_install.yml` · Rol: `roles/redis` · Qruplar: `[redis]` (data node-ları), `[redis_sentinel]` (yalnız HA)

## Rejimlər (playbook başlayanda soruşulur)

| Rejim | Inventory | Nəticə |
|---|---|---|
| `single` | `[redis]`-də 1 host | `127.0.0.1`-də bir Redis |
| `ha` | `[redis]`-də 2+ host, `[redis_sentinel]`-də 3 və ya 5 (eyni hostlar ola bilər) | İlk host = master, digərləri = replika. **Sentinel** onları izləyir və master çöksə replikanı master edir |

Sualı keçmək üçün `-e redis_mode=single|ha`.

## Nə əldə edirsiniz

- `packages.redis.io`-dan Redis (OS paketi üçün `redis_install_source=distro`).
- Ayarlarınız `redis-managed.conf`-dadır və **bir** `include` sətri ilə qoşulur; paketin `redis.conf`-u yenidən yazılmır.
- RAM-a görə hesablanan yaddaş limiti (defolt 60%, fork copy-on-write üçün ehtiyat), eviction siyasəti, AOF + RDB persistence.
- OS tuning: `vm.overcommit_memory=1`, `somaxconn`, THP söndürülür, limitlər; 6379 və 26379 üçün firewall.
- HA-da hər yerdə parol (`requirepass`, `masterauth`, Sentinel `auth-pass`).

## Sürətli başlanğıc: single

```bash
ansible-playbook playbooks/redis_install.yml -e redis_mode=single
```

## Sürətli başlanğıc: HA (3 host)

Inventory:

```ini
[redis]
rd-01 ansible_host=10.0.0.31
rd-02 ansible_host=10.0.0.32
rd-03 ansible_host=10.0.0.33

[redis_sentinel]
rd-01
rd-02
rd-03
```

Vault-da parol: `redis_password` (16+ simvol, HA-da məcburi).

```bash
ansible-playbook playbooks/redis_install.yml -e redis_mode=ha -e @secrets.yml --ask-vault-pass \
  -e '{"redis_allowed_cidrs":["10.0.1.0/24"]}'
```

Yoxlama:

```bash
redis-cli -a "$REDIS_PASSWORD" -h 10.0.0.31 info replication
redis-cli -p 26379 -a "$REDIS_PASSWORD" sentinel master mymaster   # ad = redis_master_name
```

## Anlamaq vacibdir

- İlk run-dan sonra **master-i Sentinel təyin edir**. Sonrakı playbook run-ı topologiyanı sıfırlamır: `replicaof` yalnız ilk konfiqurasiyada yazılır, `sentinel.conf` isə yalnız `ANSIBLE-MANAGED` işarəsi yoxdursa yenidən yaradılır.
- Sentinel konfiqini məcburi yenidən yazmaq üçün: `-e redis_sentinel_rewrite=true`.
- Redis **cache** kimi işləyəndə `redis_maxmemory_policy: allkeys-lru` (və ya `allkeys-lfu`), **baza** kimi işləyəndə `noeviction` saxlayın.

## Ən çox istifadə olunan dəyişənlər

| Dəyişən | Defolt | Mənası |
|---|---|---|
| `redis_install_source` | `official` | `official` və ya `distro` |
| `redis_version` | ən son | Versiya, məsələn `"7.4"` |
| `redis_password` | boş | Parol (Vault) |
| `redis_allowed_cidrs` | `[]` | Client şəbəkələri |
| `redis_maxmemory_percent` | `60` | Data üçün RAM faizi |
| `redis_maxmemory_policy` | `noeviction` | Eviction siyasəti |
| `redis_appendonly` | `true` | AOF persistence |

Tam siyahı: [reference/redis-variables.md](../reference/redis-variables.md).

## Tag-lar və rollback

Tag-lar: `packages`, `os_tuning`, `firewall`, `configure`, `sentinel`, `service`, `rollback`.

```bash
ansible-playbook playbooks/redis_install.yml --tags rollback -e redis_mode=ha
```

Redis və Sentinel-i dayandırır, rolun konfiqini və tuning-ini silir. Data faylları və paketlər qalır.
