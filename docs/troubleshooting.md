# Troubleshooting

| Message / symptom | Meaning | Fix |
|---|---|---|
| `UNREACHABLE ... Permission denied (publickey)` | SSH login failed | Check `ansible_user`, your key, `ssh user@host` by hand |
| `Missing sudo password` | The user needs a sudo password | Add `--ask-become-pass` or allow passwordless sudo |
| `couldn't resolve module/action 'ansible.posix...'` | Collections are missing | `ansible-galaxy collection install -r requirements.yml` |
| `skipping: no hosts matched` | The inventory group is empty | Remove the `#` before the host lines in `hosts.ini` |
| `Set ..._password ... (>= 16 chars)` | A required secret is missing or short | Add it to your Vault file (see the playbook guide) |
| `... is not empty ... Refusing` | The data directory already has files | Use an empty directory; the role never deletes or takes over data |
| `Need >= ... hosts / an odd number` | Cluster size is wrong | Fix the inventory (3 or 5 nodes for quorum) |
| Failure on only one node of a cluster | Often a package or network problem on that node | Fix it, run the same command again; finished nodes stay unchanged |
| `Depsolve Error ... curl` on Rocky/RHEL | Conflict with `curl-minimal` | Do not install `curl` explicitly (already handled in the roles) |
| Run seems stuck at "Install ... packages" | Slow mirror or repository metadata download | Wait a few minutes; check `dnf`/`apt` processes on the server |
| `No space left on device` | Disk full while the database allocates files (redo log, cache) | Free space or lower the sizes, see each guide |

## Looking at what a role did

- Every file written by the roles starts with `# Managed by Ansible`. Find them: `grep -rl "Managed by Ansible" /etc 2>/dev/null`.
- When a role replaces a config file it keeps a timestamped backup next to it (`name.<pid>.<date>~`).
- Run again with `-vvv` for the full command output of a failed task.

## Starting over on a test machine

1. `ansible-playbook playbooks/<name>_install.yml --tags rollback` removes configuration and stops services.
2. Data directories remain on purpose. Delete them **yourself** only when you are sure, e.g. `rm -rf /pgdata/16/data` on a throwaway test server.
