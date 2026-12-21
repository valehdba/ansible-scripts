# Getting started

## 1. What you need

**On your computer (the "control node")**: Linux or macOS with Ansible 2.15 or newer (tested with ansible-core 2.18) and Git.
**On the servers**: RHEL family 8/9 (Rocky, Alma, RHEL) or Debian/Ubuntu (Ubuntu 22.04 tested), SSH access, and a user that can use `sudo`. Python 3 must exist on the server (it is on all supported systems).
The servers need internet access (or your own mirror) for the vendor package repositories.

## 2. Download and prepare

```bash
git clone https://github.com/valehdba/ansible-scripts.git
cd ansible-scripts
ansible-galaxy collection install -r requirements.yml   # ansible.posix + community.general
```

## 3. Tell Ansible about your servers (inventory)

Edit `inventories/dev/hosts.ini`. Every playbook has its own group. Remove the `#` in front of the lines you need:

```ini
[postgresql]
pg-dev-01 ansible_host=10.0.0.11 ansible_user=ansible
```

- The first word is the host name (any label), `ansible_host` is the real IP address.
- `ansible_user` is the SSH user. It needs passwordless `sudo` (or add `--ask-become-pass` to every command).
- For production make a copy, for example `inventories/prod/hosts.ini`, and add `-i inventories/prod/hosts.ini` to every command.

Test the connection:

```bash
ansible -m ping postgresql          # replace "postgresql" with the group you use
```

You should see `pong` from every host. If not, see [Troubleshooting](troubleshooting.md).

## 4. Keep passwords in Ansible Vault

Create one encrypted file for your passwords (example for Patroni):

```bash
ansible-vault create secrets.yml
```

Type the variables inside the editor that opens, for example:

```yaml
patroni_superuser_password: "use-a-long-random-password-1"
patroni_replication_password: "use-a-long-random-password-2"
patroni_rewind_password: "use-a-long-random-password-3"
patroni_restapi_password: "use-a-long-random-password-4"
```

Use it in a run with `-e @secrets.yml --ask-vault-pass`. Passwords must be **at least 16 characters**. The required names for every playbook are in its own guide. `secrets.yml` is ignored by git; never commit a plain-text password.

Quick way to make a random password: `openssl rand -base64 24`.

## 5. The normal workflow (same for every playbook)

```text
  1. Edit the inventory       -> which servers
  2. Dry run (--check --diff) -> what would change?
  3. Real run                 -> install
  4. Re-run after any change  -> safe, only the difference is applied
  5. Rollback if needed       -> --tags rollback
```

Example:

```bash
ansible-playbook playbooks/redis_install.yml --check --diff -e redis_mode=single
ansible-playbook playbooks/redis_install.yml -e redis_mode=single -e @secrets.yml --ask-vault-pass
```

The "recap" at the end shows one line per server:
`ok` = checked, `changed` = something was modified, `failed=0` = everything worked. On a second run `changed=0` is the goal.

## 6. How to change settings

You never edit the roles. You pass variables with `-e`:

```bash
-e pg_version=16                                   # one value
-e @my_vars.yml                                    # many values from a file
-e '{"pg_allowed_cidrs":["10.0.0.0/24"]}'          # a list or dictionary (JSON)
```

Every variable, its default and its meaning is in [reference/](reference/). For a permanent setup put your values in `inventories/dev/group_vars/<group>.yml` so you do not have to type them every time.

## 7. Useful switches

| Switch | Meaning |
|---|---|
| `--check --diff` | Dry run, show file differences, change nothing |
| `--limit host1` | Run only on one host (cluster playbooks still work, the other nodes are only read) |
| `--tags a,b` | Run only parts, for example `--tags configure,service` |
| `--list-tags` | Show the tags of a playbook |
| `--skip-tags os_tuning` | Skip a part |
| `-v` / `-vvv` | More detail when something fails |
| `--ask-become-pass` | Ask for the sudo password |

## 8. What the roles do on every server (common design)

- Add the vendor's official package repository and install the requested version.
- Tune the operating system (kernel settings, limits, transparent huge pages, time sync, firewall, SELinux) with small separate files. Each can be switched off with a variable such as `*_tune_sysctl: false`.
- Write the database configuration as **separate drop-in files**; the packaged config is not edited (one include line is the only exception where the database requires it).
- Refuse to continue on unsafe input (wrong OS, too few nodes, short password, a data directory that already holds a different database). Nothing is changed in that case.
