#!/usr/bin/env python3
"""Generate docs/reference/<role>-variables.md from roles/<role>/defaults/main.yml.

Variables are listed in file order, grouped by the section comments of the defaults file.
The inline or preceding comment becomes the description.
Usage: python3 tools/gen_var_docs.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROLES = {
    "postgresql": "PostgreSQL (single instance)",
    "mariadb": "MariaDB (single or Galera)",
    "clickhouse": "ClickHouse (single or HA)",
    "redis": "Redis (single or Sentinel HA)",
    "patroni": "Patroni cluster (PostgreSQL + etcd + HAProxy)",
    "pgbackrest": "pgBackRest backups (standalone or Patroni)",
}
TOP = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*):\s*(.*?)\s*(?:#\s*(.*))?$")


def render(role: str, title: str) -> str:
    lines = (ROOT / "roles" / role / "defaults" / "main.yml").read_text().splitlines()
    out = [f"# Variable reference: {title}", "",
           f"Generated from `roles/{role}/defaults/main.yml` by `tools/gen_var_docs.py`. Do not edit by hand.",
           "Override any variable with `-e name=value`, `-e @vars.yml` or in `group_vars/`.", ""]
    section, pending, in_block = None, [], False
    table_open = False
    for raw in lines:
        if raw.startswith("# ----"):
            continue
        m_sec = re.match(r"^#\s+(.+)$", raw)
        if m_sec and raw.startswith("# ") and not raw.startswith("#  "):
            text = m_sec.group(1).strip()
            # a section title is a comment directly after a ruler line; other comments describe the next variable
            idx = lines.index(raw)
            if idx > 0 and lines[idx - 1].startswith("# ----") and idx + 1 < len(lines) and lines[idx + 1].startswith("# ----"):
                section = text
                out += ["", f"## {section}", "", "| Variable | Default | Description |", "|---|---|---|"]
                table_open = True
                pending = []
                continue
            pending.append(text)
            continue
        m = TOP.match(raw)
        if m and not raw.startswith((" ", "-", "#")) and m.group(1) not in ("---",):
            name, default, comment = m.group(1), m.group(2), m.group(3)
            if default in ("", ">-", "|", ">") or default is None:
                default = "(multi-line, see file)"
            if name.startswith(("pg_param_groups", "mariadb_param_groups", "pat_pg_params", "pg_params:")):
                default = "(dictionary, see file)"
            desc = " ".join(pending + ([comment] if comment else []))
            default = default.replace("|", "\\|")
            if not table_open:
                out += ["| Variable | Default | Description |", "|---|---|---|"]
                table_open = True
            out.append(f"| `{name}` | `{default}` | {desc.replace('|', '/')} |")
            pending = []
        elif raw.strip() == "":
            pending = []
    return "\n".join(out) + "\n"


for role, title in ROLES.items():
    path = ROOT / "docs" / "reference" / f"{role}-variables.md"
    path.write_text(render(role, title))
    print("wrote", path.relative_to(ROOT))
