# Başlanğıc

## 1. Nə lazımdır

**Sizin kompüterdə ("control node")**: Linux və ya macOS, Ansible 2.15+ (ansible-core 2.18 ilə test edilib) və Git.
**Serverlərdə**: RHEL ailəsi 8/9 (Rocky, Alma, RHEL) və ya Debian/Ubuntu (Ubuntu 22.04 test edilib), SSH girişi və `sudo` edə bilən istifadəçi. Serverdə Python 3 olmalıdır (dəstəklənən sistemlərdə var).
Serverlərin vendor paket repozitoriyalarına çıxışı (internet və ya öz mirror-unuz) olmalıdır.

## 2. Yükləmə və hazırlıq

```bash
git clone https://github.com/valehdba/ansible-scripts.git
cd ansible-scripts
ansible-galaxy collection install -r requirements.yml   # ansible.posix + community.general
```

## 3. Serverləri Ansible-a tanıdın (inventory)

`inventories/dev/hosts.ini` faylını redaktə edin. Hər playbook-un öz qrupu var. Lazım olan sətirlərin qarşısındakı `#` işarəsini silin:

```ini
[postgresql]
pg-dev-01 ansible_host=10.0.0.11 ansible_user=ansible
```

- İlk söz host adıdır (istənilən etiket), `ansible_host` real IP ünvanıdır.
- `ansible_user` SSH istifadəçisidir. Parolsuz `sudo` lazımdır (və ya hər əmrə `--ask-become-pass` əlavə edin).
- Production üçün kopya yaradın, məsələn `inventories/prod/hosts.ini`, və hər əmrə `-i inventories/prod/hosts.ini` əlavə edin.

Bağlantını yoxlayın:

```bash
ansible -m ping postgresql          # "postgresql" əvəzinə öz qrupunuzu yazın
```

Hər hostdan `pong` görməlisiniz. Görmürsünüzsə [Problemlərin həlli](troubleshooting.md) bölməsinə baxın.

## 4. Parolları Ansible Vault-da saxlayın

Parollar üçün bir şifrəli fayl yaradın (Patroni nümunəsi):

```bash
ansible-vault create secrets.yml
```

Açılan redaktorda dəyişənləri yazın:

```yaml
patroni_superuser_password: "uzun-tesadufi-parol-1"
patroni_replication_password: "uzun-tesadufi-parol-2"
patroni_rewind_password: "uzun-tesadufi-parol-3"
patroni_restapi_password: "uzun-tesadufi-parol-4"
```

İstifadə: `-e @secrets.yml --ask-vault-pass`. Parollar **ən azı 16 simvol** olmalıdır. Hər playbook üçün tələb olunan adlar öz bələdçisindədir. Açıq mətn parolu heç vaxt commit etməyin.

Təsadüfi parol üçün: `openssl rand -base64 24`.

## 5. Normal iş axını (bütün playbook-lar üçün eynidir)

```text
  1. Inventory-ni redaktə et    -> hansı serverlər
  2. Dry-run (--check --diff)   -> nə dəyişəcək?
  3. Real run                   -> quraşdırma
  4. İstənilən dəyişiklikdən sonra təkrar run -> təhlükəsizdir, yalnız fərq tətbiq olunur
  5. Lazım olsa rollback        -> --tags rollback
```

Nümunə:

```bash
ansible-playbook playbooks/redis_install.yml --check --diff -e redis_mode=single
ansible-playbook playbooks/redis_install.yml -e redis_mode=single -e @secrets.yml --ask-vault-pass
```

Sonundakı "recap" hər server üçün bir sətir göstərir:
`ok` = yoxlandı, `changed` = nəsə dəyişdi, `failed=0` = hər şey işlədi. İkinci run-da məqsəd `changed=0`-dır.

## 6. Ayarları necə dəyişmək olar

Rolları redaktə etmirsiniz. Dəyişənləri `-e` ilə verirsiniz:

```bash
-e pg_version=16                                   # bir dəyər
-e @my_vars.yml                                    # fayldan çox dəyər
-e '{"pg_allowed_cidrs":["10.0.0.0/24"]}'          # siyahı və ya dictionary (JSON)
```

Hər dəyişən, defoltu və mənası [reference/](../reference/) qovluğundadır. Daimi quraşdırma üçün dəyərləri `inventories/dev/group_vars/<qrup>.yml` faylına yazın ki, hər dəfə yığmayasınız.

## 7. Faydalı açarlar

| Açar | Mənası |
|---|---|
| `--check --diff` | Dry-run, fayl fərqlərini göstər, heç nə dəyişmə |
| `--limit host1` | Yalnız bir hostda işlət (klaster playbook-ları işləyir, digər node-lardan yalnız məlumat oxunur) |
| `--tags a,b` | Yalnız müəyyən hissələri işlət, məsələn `--tags configure,service` |
| `--list-tags` | Playbook-un tag-larını göstər |
| `--skip-tags os_tuning` | Bir hissəni atla |
| `-v` / `-vvv` | Xəta zamanı daha ətraflı çıxış |
| `--ask-become-pass` | sudo parolunu soruş |

## 8. Rollar hər serverdə nə edir (ümumi dizayn)

- Vendorun rəsmi paket repozitoriyasını əlavə edir və istənilən versiyanı quraşdırır.
- Əməliyyat sistemini tuning edir (kernel parametrləri, limitlər, transparent huge pages, vaxt sinxronizasiyası, firewall, SELinux) ayrı kiçik fayllarla. Hər biri `*_tune_sysctl: false` kimi dəyişənlə söndürülə bilər.
- Verilənlər bazası konfiqurasiyasını **ayrı drop-in fayllar** kimi yazır; paketin konfiqi redaktə olunmur (bazanın tələb etdiyi yeganə include sətri istisnadır).
- Təhlükəli girişdə davam etmir (yanlış OS, az node, qısa parol, başqa bazası olan data qovluğu). Bu halda heç nə dəyişmir.
