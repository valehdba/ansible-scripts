# Problemlərin həlli

| Mesaj / simptom | Mənası | Həlli |
|---|---|---|
| `UNREACHABLE ... Permission denied (publickey)` | SSH girişi alınmadı | `ansible_user`, açarınızı yoxlayın, əllə `ssh user@host` sınayın |
| `Missing sudo password` | İstifadəçiyə sudo parolu lazımdır | `--ask-become-pass` əlavə edin və ya parolsuz sudo verin |
| `couldn't resolve module/action 'ansible.posix...'` | Collection-lar yoxdur | `ansible-galaxy collection install -r requirements.yml` |
| `skipping: no hosts matched` | Inventory qrupu boşdur | `hosts.ini`-də host sətirlərinin qarşısındakı `#`-i silin |
| `Set ..._password ... (>= 16 chars)` | Tələb olunan parol yoxdur və ya qısadır | Vault faylına əlavə edin (playbook bələdçisinə baxın) |
| `... is not empty ... Refusing` | Data qovluğunda artıq fayl var | Boş qovluq istifadə edin; rol heç vaxt data silmir və ya götürmür |
| `Need >= ... hosts / an odd number` | Klaster ölçüsü səhvdir | Inventory-ni düzəldin (quorum üçün 3 və ya 5 node) |
| Klasterin yalnız bir node-unda xəta | Çox vaxt həmin node-da paket və ya şəbəkə problemi | Düzəldin və eyni əmri təkrar işlədin; bitmiş node-lar dəyişməz qalır |
| Rocky/RHEL-də `Depsolve Error ... curl` | `curl-minimal` ilə konflikt | `curl`-u açıq quraşdırmayın (rollarda artıq nəzərə alınıb) |
| Run "Install ... packages"-də ilişib kimi görünür | Yavaş mirror və ya repo metadata yüklənməsi | Bir neçə dəqiqə gözləyin; serverdə `dnf`/`apt` proseslərinə baxın |
| `No space left on device` | Baza fayl ayıranda (redo log, cache) disk dolub | Yer boşaldın və ya ölçüləri azaldın, müvafiq bələdçiyə baxın |

## Rolun nə etdiyini görmək

- Rolların yazdığı hər fayl `# Managed by Ansible` ilə başlayır. Tapmaq: `grep -rl "Managed by Ansible" /etc 2>/dev/null`.
- Rol konfiq faylını əvəz edəndə yanında vaxt möhürlü ehtiyat nüsxə saxlayır (`ad.<pid>.<tarix>~`).
- Uğursuz task-ın tam çıxışı üçün `-vvv` ilə təkrar işlədin.

## Test maşınında sıfırdan başlamaq

1. `ansible-playbook playbooks/<ad>_install.yml --tags rollback` konfiqi silir və servisləri dayandırır.
2. Data qovluqları qəsdən qalır. Yalnız əmin olanda **özünüz** silin, məsələn atılacaq test serverində `rm -rf /pgdata/16/data`.
