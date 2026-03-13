from __future__ import annotations

import csv
import datetime as dt
import os
import re
import sys
from collections import OrderedDict
from typing import Iterable


WORK_ITEM_PATTERN = re.compile(r"^WI-\d+\.md$")
STATUS_ORDER = [
    "ready",
    "in_progress",
    "review",
    "blocked",
    "backlog",
    "done",
    "dropped",
]
STATUS_LABELS = {
    "ready": "Ready",
    "in_progress": "In Progress",
    "review": "Review",
    "blocked": "Blocked",
    "backlog": "Backlog",
    "done": "Done",
    "dropped": "Dropped",
    "unknown": "Unknown",
}
PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}
DASHBOARD_REQUIRED_FIELDS = ("id", "title", "status", "priority")
REQUIRED_FRONTMATTER_FIELDS = (
    "id",
    "title",
    "status",
    "priority",
    "domain",
    "assigned_model",
    "dependencies",
    "created",
    "updated",
    "tags",
)
STANDARD_PROMPT_TEMPLATE = (
    "Lies das Work Item unter {work_item_path} vollstaendig und bearbeite es. "
    "Nutze ausschliesslich das Work Item selbst als massgebliche Aufgabenbeschreibung. "
    "Halte dich strikt an Goal, Context, Constraints, Deliverable und Acceptance Criteria. "
    "Wenn Kontext fehlt oder etwas kollidiert, stoppe und liste die Luecken statt zu raten. "
    "Gib dein Ergebnis in 4 Bloecken aus: 1. Kurzfassung 2. Artefakte/Aenderungen "
    "3. Offene Punkte/Risiken 4. Vorschlag fuer den Run-Eintrag."
)


class ParsedWorkItems(list):
    def __init__(
        self,
        items: Iterable[dict] | None = None,
        *,
        ignored_files: list[str] | None = None,
        scan_warnings: list[str] | None = None,
    ) -> None:
        super().__init__(items or [])
        self.ignored_files = ignored_files or []
        self.scan_warnings = scan_warnings or []


def _parse_scalar(value: str):
    value = value.strip()
    if not value:
        return ""
    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        if not inner:
            return []
        return [_parse_scalar(cell) for cell in next(csv.reader([inner], skipinitialspace=True))]
    if (value.startswith('"') and value.endswith('"')) or (
        value.startswith("'") and value.endswith("'")
    ):
        return value[1:-1]
    lowered = value.lower()
    if lowered == "true":
        return True
    if lowered == "false":
        return False
    if re.fullmatch(r"-?\d+", value):
        return int(value)
    return value


def _parse_frontmatter_block(frontmatter_text: str) -> tuple[dict, list[str]]:
    data: dict = {}
    warnings: list[str] = []
    current_key: str | None = None

    for line_number, raw_line in enumerate(frontmatter_text.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped:
            continue

        list_match = re.match(r"^\s*-\s+(.*)$", raw_line)
        if list_match:
            if current_key is None:
                warnings.append(
                    f"Malformed frontmatter line {line_number}: list item without a key."
                )
                continue
            if data.get(current_key, "") == "":
                data[current_key] = []
            if not isinstance(data[current_key], list):
                warnings.append(
                    f"Malformed frontmatter line {line_number}: mixed scalar/list values for '{current_key}'."
                )
                current_key = None
                continue
            data[current_key].append(_parse_scalar(list_match.group(1)))
            continue

        key_match = re.match(r"^([A-Za-z0-9_]+):(.*)$", stripped)
        if not key_match:
            warnings.append(f"Malformed frontmatter line {line_number}: {stripped}")
            current_key = None
            continue

        key = key_match.group(1)
        value = key_match.group(2).strip()
        if value:
            data[key] = _parse_scalar(value)
            current_key = None
        else:
            data[key] = ""
            current_key = key

    return data, warnings


def _split_frontmatter(text: str) -> tuple[dict, str, list[str]]:
    warnings: list[str] = []
    if not text.startswith("---"):
        warnings.append("Missing YAML frontmatter opening marker.")
        return {}, text, warnings

    lines = text.splitlines()
    closing_index = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            closing_index = index
            break

    if closing_index is None:
        warnings.append("Missing YAML frontmatter closing marker.")
        return {}, text, warnings

    frontmatter_text = "\n".join(lines[1:closing_index])
    body = "\n".join(lines[closing_index + 1 :])
    frontmatter, parse_warnings = _parse_frontmatter_block(frontmatter_text)
    warnings.extend(parse_warnings)
    return frontmatter, body, warnings


def _extract_section(body: str, heading: str) -> str:
    lines = body.splitlines()
    in_section = False
    collected: list[str] = []

    for line in lines:
        stripped = line.strip()
        if stripped == heading:
            in_section = True
            continue
        if in_section and re.match(r"^##\s+", stripped):
            break
        if in_section:
            collected.append(line)

    return "\n".join(collected).strip()


def _extract_goal(body: str) -> str:
    section = _extract_section(body, "## Goal")
    if not section:
        return ""

    paragraph_lines: list[str] = []
    for line in section.splitlines():
        stripped = line.strip()
        if not stripped or stripped == "---":
            if paragraph_lines:
                break
            continue
        paragraph_lines.append(stripped)

    return " ".join(paragraph_lines)


def _extract_acceptance_criteria(body: str) -> list[str]:
    section = _extract_section(body, "## Acceptance Criteria")
    if not section:
        return []
    return [line.strip() for line in section.splitlines() if line.strip() and line.strip() != "---"]


def _normalize_dependencies(value) -> list[str]:
    if isinstance(value, list):
        return [str(entry).strip() for entry in value if str(entry).strip()]
    if value is None:
        return []
    text = str(value).strip()
    if not text:
        return []
    return [text]


def _normalize_item(raw_item: dict, file_path: str, body: str, file_warnings: list[str]) -> dict:
    file_name = os.path.basename(file_path)
    item = {
        "id": str(raw_item.get("id") or os.path.splitext(file_name)[0]).strip(),
        "title": str(raw_item.get("title") or "").strip(),
        "status": str(raw_item.get("status") or "").strip().lower(),
        "priority": str(raw_item.get("priority") or "").strip().lower(),
        "domain": str(raw_item.get("domain") or "").strip(),
        "assigned_model": str(raw_item.get("assigned_model") or "").strip(),
        "dependencies": _normalize_dependencies(raw_item.get("dependencies")),
        "created": str(raw_item.get("created") or "").strip(),
        "updated": str(raw_item.get("updated") or "").strip(),
        "tags": raw_item.get("tags") if isinstance(raw_item.get("tags"), list) else _normalize_dependencies(raw_item.get("tags")),
        "file_path": os.path.abspath(file_path),
        "goal": _extract_goal(body),
        "acceptance_criteria": _extract_acceptance_criteria(body),
    }

    missing_fields = [
        field
        for field in REQUIRED_FRONTMATTER_FIELDS
        if (field == "dependencies" and not isinstance(raw_item.get(field, ""), list) and str(raw_item.get(field, "")).strip() == "")
        or (field != "dependencies" and not str(raw_item.get(field, "")).strip())
    ]
    item["_missing_fields"] = missing_fields
    item["_warnings"] = file_warnings[:]
    return item


def _item_sort_key(item: dict) -> tuple:
    priority_rank = PRIORITY_ORDER.get(item.get("priority", ""), len(PRIORITY_ORDER))
    item_id = item.get("id", "")
    id_match = re.search(r"(\d+)$", item_id)
    numeric_id = int(id_match.group(1)) if id_match else sys.maxsize
    return (priority_rank, numeric_id, item_id, item.get("title", ""))


def _parse_iso_date(value: str) -> dt.date | None:
    text = str(value or "").strip()
    if not text:
        return None
    try:
        return dt.date.fromisoformat(text)
    except ValueError:
        return None


def _dependency_issues(item: dict, item_by_id: dict[str, dict]) -> list[str]:
    if item.get("status") not in {"ready", "in_progress"}:
        return []

    issues: list[str] = []
    for dependency in item.get("dependencies", []):
        dependency_item = item_by_id.get(dependency)
        if dependency_item is None:
            issues.append(f"{dependency} fehlt")
            continue
        dependency_status = dependency_item.get("status", "")
        if dependency_status != "done":
            issues.append(f"{dependency} ist {dependency_status or 'unbekannt'}")
    return issues


def parse_work_items(path: str) -> list[dict]:
    items: list[dict] = []
    ignored_files: list[str] = []
    scan_warnings: list[str] = []

    try:
        entries = sorted(os.listdir(path))
    except FileNotFoundError:
        return ParsedWorkItems([], ignored_files=[], scan_warnings=[f"Directory not found: {path}"])

    for entry in entries:
        entry_path = os.path.join(path, entry)
        if not os.path.isfile(entry_path):
            continue
        if WORK_ITEM_PATTERN.match(entry):
            try:
                with open(entry_path, "r", encoding="utf-8") as handle:
                    text = handle.read()
            except OSError as exc:
                scan_warnings.append(f"{entry}: could not be read ({exc}).")
                continue

            frontmatter, body, warnings = _split_frontmatter(text)
            item = _normalize_item(frontmatter, entry_path, body, [f"{entry}: {warning}" for warning in warnings])
            items.append(item)
            continue

        if entry.startswith("WI-") and entry.endswith(".md"):
            ignored_files.append(entry)

    items.sort(key=_item_sort_key)
    return ParsedWorkItems(items, ignored_files=ignored_files, scan_warnings=scan_warnings)


def group_by_status(items: list[dict]) -> dict[str, list[dict]]:
    groups: OrderedDict[str, list[dict]] = OrderedDict((status, []) for status in STATUS_ORDER)
    groups["unknown"] = []

    for item in items:
        status = item.get("status", "")
        if status in groups:
            groups[status].append(item)
        else:
            groups["unknown"].append(item)

    for status_items in groups.values():
        status_items.sort(key=_item_sort_key)

    return groups


def get_attention_items(items: list[dict]) -> list[dict]:
    attention_items: list[dict] = []
    item_by_id = {item.get("id", ""): item for item in items if item.get("id")}
    today = dt.date.today()

    for item in items:
        reasons: list[str] = []
        item_id = item.get("id") or os.path.splitext(os.path.basename(item.get("file_path", "")))[0]
        title = item.get("title") or "Untitled"
        status = item.get("status", "")
        missing_core_fields = [
            field for field in item.get("_missing_fields", []) if field in DASHBOARD_REQUIRED_FIELDS
        ]

        if status == "blocked":
            reasons.append("blocked")

        if status == "review":
            updated_date = _parse_iso_date(item.get("updated", ""))
            if updated_date is not None:
                review_age_days = (today - updated_date).days
                if review_age_days > 3:
                    reasons.append(f"in review seit {review_age_days} Tagen")

        if missing_core_fields:
            if len(missing_core_fields) == 1:
                reasons.append(f'Pflichtfeld "{missing_core_fields[0]}" fehlt')
            else:
                reasons.append(
                    "Pflichtfelder fehlen: " + ", ".join(f'"{field}"' for field in missing_core_fields)
                )

        if status and status not in STATUS_ORDER:
            reasons.append(f"unbekannter Status '{status}'")

        dependency_issues = _dependency_issues(item, item_by_id)
        if dependency_issues:
            reasons.append("Abhaengigkeiten nicht erfuellt: " + ", ".join(dependency_issues))

        if reasons:
            attention_item = dict(item)
            attention_item["attention_reason"] = "; ".join(reasons)
            attention_item["attention_label"] = f"{item_id} {title} - {attention_item['attention_reason']}"
            attention_items.append(attention_item)

    attention_items.sort(key=_item_sort_key)
    return attention_items


def _collect_warnings(items: list[dict]) -> list[str]:
    warnings: list[str] = []
    seen: set[str] = set()
    item_by_id = {item.get("id", ""): item for item in items if item.get("id")}

    for warning in getattr(items, "scan_warnings", []):
        if warning not in seen:
            warnings.append(warning)
            seen.add(warning)

    for item in items:
        item_id = item.get("id") or os.path.basename(item.get("file_path", ""))
        for warning in item.get("_warnings", []):
            if warning not in seen:
                warnings.append(warning)
                seen.add(warning)

        missing_fields = item.get("_missing_fields", [])
        if missing_fields:
            warning = f"{item_id}: fehlende Frontmatter-Pflichtfelder: {', '.join(missing_fields)}."
            if warning not in seen:
                warnings.append(warning)
                seen.add(warning)

        status = item.get("status", "")
        if status and status not in STATUS_ORDER:
            warning = f"{item_id}: unbekannter Status '{status}'."
            if warning not in seen:
                warnings.append(warning)
                seen.add(warning)

        dependency_issues = _dependency_issues(item, item_by_id)
        if dependency_issues:
            warning = f"{item_id}: Abhaengigkeiten nicht erfuellt: {', '.join(dependency_issues)}."
            if warning not in seen:
                warnings.append(warning)
                seen.add(warning)

    for ignored_file in getattr(items, "ignored_files", []):
        warning = f"Ignorierte Hilfsdatei: {ignored_file}."
        if warning not in seen:
            warnings.append(warning)
            seen.add(warning)

    return warnings


def get_warnings(items: list[dict]) -> list[str]:
    return _collect_warnings(items)


def _format_item_markdown(item: dict, output_path: str) -> str:
    item_id = item.get("id") or os.path.splitext(os.path.basename(item["file_path"]))[0]
    title = item.get("title") or "Untitled"
    priority = item.get("priority") or "unknown"
    assigned_model = item.get("assigned_model") or "Unassigned"
    relative_path = os.path.relpath(item["file_path"], start=os.path.dirname(output_path) or ".")
    return f"- [{item_id}]({relative_path}) {title} (Pri: {priority}) - *{assigned_model}*"


def generate_markdown(items: list[dict], output_path: str):
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    grouped = group_by_status(items)
    attention_items = get_attention_items(items)
    warnings = get_warnings(items)
    lines = ["# MATS Dashboard", ""]

    lines.append("## Needs Attention")
    if attention_items:
        for item in attention_items:
            lines.append(
                f"- {item.get('id', 'WI-XXX')} {item.get('title', 'Untitled')} - {item.get('attention_reason', '')}"
            )
    else:
        lines.append("- None")
    lines.append("")

    lines.append("## Status Counts")
    for status, status_items in grouped.items():
        if status == "unknown" and not status_items:
            continue
        lines.append(f"- {STATUS_LABELS[status]}: {len(status_items)}")
    lines.append("")

    if warnings:
        lines.append("## Warnings")
        for warning in warnings:
            lines.append(f"- {warning}")
        lines.append("")

    for status, status_items in grouped.items():
        if status == "unknown" and not status_items:
            continue
        lines.append(f"## {STATUS_LABELS[status]} ({len(status_items)})")
        if status_items:
            lines.extend(_format_item_markdown(item, output_path) for item in status_items)
        else:
            lines.append("- None")
        lines.append("")

    with open(output_path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines).rstrip() + "\n")


def get_cli_prompt(item: dict, project_root: str) -> str:
    work_item_path = item.get("file_path")
    if not work_item_path:
        item_id = item.get("id", "")
        if item_id:
            work_item_path = os.path.join(project_root, "03-work-items", f"{item_id}.md")
        else:
            work_item_path = os.path.join(project_root, "03-work-items", "WI-XXX.md")
    return STANDARD_PROMPT_TEMPLATE.format(work_item_path=os.path.abspath(work_item_path))


def main():
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    work_items_path = os.path.join(project_root, "03-work-items")
    output_path = os.path.join(project_root, "00-dashboard", "dashboard.md")

    items = parse_work_items(work_items_path)
    generate_markdown(items, output_path)

    print(f"Parsed work items: {len(items)}")
    print(f"Dashboard written to: {output_path}")
    attention_items = get_attention_items(items)
    print(f"Needs attention: {len(attention_items)}")
    print("Status counts:")
    for status, status_items in group_by_status(items).items():
        if status == "unknown" and not status_items:
            continue
        print(f"- {STATUS_LABELS[status]}: {len(status_items)}")

    warnings = get_warnings(items)
    if warnings:
        print("Warnings:")
        for warning in warnings:
            print(f"- {warning}")
    else:
        print("Warnings: none")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
