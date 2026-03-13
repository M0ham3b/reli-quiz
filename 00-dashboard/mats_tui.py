from __future__ import annotations

import argparse
import curses
import os
import subprocess
import sys
from dataclasses import dataclass, field

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from mats_parser import (
    STATUS_LABELS,
    generate_markdown,
    get_attention_items,
    get_cli_prompt,
    get_warnings,
    group_by_status,
    parse_work_items,
)


PRIMARY_BOARD_ORDER = ["ready", "in_progress", "review", "blocked", "done", "backlog"]
BOARD_TOP_ROW = ["ready", "in_progress", "review", "blocked"]
BOARD_SECOND_ROW = ["done", "backlog"]
AUTO_REFRESH_MS = 5000
NARROW_LAYOUT_MAX_WIDTH = 110
COLOR_DEFAULT = 1
COLOR_HIGH = 2
COLOR_MEDIUM = 3
COLOR_LOW = 4
COLOR_HIGHLIGHT = 5
COLOR_ATTENTION = 6
DETAIL_FIELDS = [
    ("ID", "id"),
    ("Title", "title"),
    ("Status", "status"),
    ("Priority", "priority"),
    ("Domain", "domain"),
    ("Model", "assigned_model"),
]


@dataclass
class BoardColumn:
    status: str
    label: str
    items: list[dict]
    x: int = 0
    y: int = 0
    width: int = 0


@dataclass
class DashboardState:
    project_root: str
    items: list[dict]
    attention_items: list[dict]
    grouped: dict[str, list[dict]]
    warnings: list[str]
    columns: list[BoardColumn]
    selected_column: int = 0
    selected_indices: dict[str, int] = field(default_factory=dict)
    selected_attention_index: int = 0
    focus_area: str = "board"
    mode: str = "board"
    detail_scroll: int = 0
    status_message: str = ""
    data_signature: tuple = field(default_factory=tuple)
    prompt_visible: bool = False
    prompt_text: str = ""

    def current_board_column(self) -> BoardColumn | None:
        if not self.columns:
            return None
        self.selected_column = max(0, min(self.selected_column, len(self.columns) - 1))
        return self.columns[self.selected_column]

    def current_board_item(self) -> dict | None:
        column = self.current_board_column()
        if column is None or not column.items:
            return None
        current_index = self.selected_indices.get(column.status, 0)
        current_index = max(0, min(current_index, len(column.items) - 1))
        self.selected_indices[column.status] = current_index
        return column.items[current_index]

    def current_attention_item(self) -> dict | None:
        if not self.attention_items:
            return None
        self.selected_attention_index = max(
            0, min(self.selected_attention_index, len(self.attention_items) - 1)
        )
        return self.attention_items[self.selected_attention_index]

    def current_item(self) -> dict | None:
        if self.focus_area == "attention":
            return self.current_attention_item()
        return self.current_board_item()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="MATS Dashboard TUI")
    parser.add_argument(
        "--root",
        default=os.path.abspath(os.path.join(os.path.dirname(__file__), "..")),
        help="Path to the project root",
    )
    return parser.parse_args()


def shorten_title(text: str, limit: int = 20) -> str:
    text = (text or "").strip()
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 3)].rstrip() + "..."


def shorten_model(text: str, limit: int = 12) -> str:
    text = (text or "").strip()
    if not text:
        return "Unassigned"
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 3)].rstrip() + "..."


def priority_color(priority: str) -> int:
    if priority == "high":
        return COLOR_HIGH
    if priority == "medium":
        return COLOR_MEDIUM
    if priority == "low":
        return COLOR_LOW
    return COLOR_DEFAULT


def attention_color(item: dict) -> int:
    reason = item.get("attention_reason", "").lower()
    if "in review seit" in reason:
        return COLOR_MEDIUM
    return COLOR_ATTENTION


def clamp_selected_indices(state: DashboardState) -> None:
    for column in state.columns:
        if not column.items:
            state.selected_indices[column.status] = 0
            continue
        current_index = state.selected_indices.get(column.status, 0)
        state.selected_indices[column.status] = max(0, min(current_index, len(column.items) - 1))


def build_columns(grouped: dict[str, list[dict]]) -> list[BoardColumn]:
    columns: list[BoardColumn] = []
    seen: set[str] = set()

    for status in PRIMARY_BOARD_ORDER:
        columns.append(BoardColumn(status=status, label=STATUS_LABELS[status], items=grouped.get(status, [])))
        seen.add(status)

    for status, items in grouped.items():
        if status in seen:
            continue
        if items:
            columns.append(BoardColumn(status=status, label=STATUS_LABELS.get(status, status.title()), items=items))

    return columns


def build_data_signature(items: list[dict], attention_items: list[dict], warnings: list[str]) -> tuple:
    item_signature = tuple(
        (
            item.get("id", ""),
            item.get("status", ""),
            item.get("priority", ""),
            item.get("updated", ""),
            item.get("title", ""),
        )
        for item in items
    )
    attention_signature = tuple(
        (item.get("id", ""), item.get("attention_reason", "")) for item in attention_items
    )
    return (item_signature, attention_signature, tuple(warnings))


def load_state(project_root: str) -> DashboardState:
    work_items_path = os.path.join(project_root, "03-work-items")
    items = parse_work_items(work_items_path)
    grouped = group_by_status(items)
    attention_items = get_attention_items(items)
    warnings = get_warnings(items)
    columns = build_columns(grouped)
    selected_indices = {column.status: 0 for column in columns}
    return DashboardState(
        project_root=project_root,
        items=items,
        attention_items=attention_items,
        grouped=grouped,
        warnings=warnings,
        columns=columns,
        selected_indices=selected_indices,
        status_message="Ready",
        data_signature=build_data_signature(items, attention_items, warnings),
    )


def refresh_state(state: DashboardState) -> bool:
    updated = load_state(state.project_root)
    previous_selection = state.current_board_column().status if state.current_board_column() else None
    previous_indices = dict(state.selected_indices)
    previous_attention_index = state.selected_attention_index
    previous_signature = state.data_signature
    state.items = updated.items
    state.attention_items = updated.attention_items
    state.grouped = updated.grouped
    state.warnings = updated.warnings
    state.columns = updated.columns
    state.selected_indices = updated.selected_indices
    state.selected_attention_index = previous_attention_index
    state.data_signature = updated.data_signature
    for status, index in previous_indices.items():
        if status in state.selected_indices:
            state.selected_indices[status] = index
    if previous_selection:
        for idx, column in enumerate(state.columns):
            if column.status == previous_selection:
                state.selected_column = idx
                break
    clamp_selected_indices(state)
    if state.focus_area == "attention" and not state.attention_items:
        state.focus_area = "board"
    return state.data_signature != previous_signature


def init_colors() -> None:
    if not curses.has_colors():
        return
    curses.start_color()
    try:
        curses.use_default_colors()
    except curses.error:
        pass
    curses.init_pair(COLOR_DEFAULT, -1, -1)
    curses.init_pair(COLOR_HIGH, curses.COLOR_RED, -1)
    curses.init_pair(COLOR_MEDIUM, curses.COLOR_YELLOW, -1)
    curses.init_pair(COLOR_LOW, curses.COLOR_GREEN, -1)
    curses.init_pair(COLOR_HIGHLIGHT, curses.COLOR_CYAN, -1)
    curses.init_pair(COLOR_ATTENTION, curses.COLOR_RED, -1)


def safe_addstr(stdscr, y: int, x: int, text: str, attr: int = 0) -> None:
    max_y, max_x = stdscr.getmaxyx()
    if y < 0 or y >= max_y or x >= max_x:
        return
    clipped = text[: max(0, max_x - x)]
    if not clipped:
        return
    try:
        stdscr.addstr(y, x, clipped, attr)
    except curses.error:
        pass


def draw_status_bar(stdscr, state: DashboardState) -> None:
    max_y, max_x = stdscr.getmaxyx()
    warning_suffix = f" | warnings: {len(state.warnings)}" if state.warnings else ""
    message = f"{state.status_message}{warning_suffix}"
    safe_addstr(stdscr, max_y - 1, 0, " " * max_x, curses.A_REVERSE)
    safe_addstr(stdscr, max_y - 1, 0, message[: max_x - 1], curses.A_REVERSE)


def chunk_columns(columns: list[BoardColumn], max_x: int) -> list[list[BoardColumn]]:
    if max_x <= NARROW_LAYOUT_MAX_WIDTH:
        return chunk_columns_narrow(columns)
    return chunk_columns_wide(columns)


def chunk_columns_wide(columns: list[BoardColumn]) -> list[list[BoardColumn]]:
    rows: list[list[BoardColumn]] = []
    row1 = [column for column in columns if column.status in BOARD_TOP_ROW]
    row2 = [column for column in columns if column.status in BOARD_SECOND_ROW]
    extras = [column for column in columns if column.status not in BOARD_TOP_ROW + BOARD_SECOND_ROW]
    if row1:
        rows.append(row1)
    if row2:
        rows.append(row2)
    while extras:
        rows.append(extras[:4])
        extras = extras[4:]
    return rows


def chunk_columns_narrow(columns: list[BoardColumn]) -> list[list[BoardColumn]]:
    column_by_status = {column.status: column for column in columns}
    rows: list[list[BoardColumn]] = []
    narrow_order = [
        ["ready", "review"],
        ["in_progress", "blocked"],
        ["done"],
        ["dropped"],
        ["backlog"],
    ]

    used_statuses: set[str] = set()
    for status_row in narrow_order:
        row = [column_by_status[status] for status in status_row if status in column_by_status]
        if row:
            rows.append(row)
            used_statuses.update(column.status for column in row)

    extras = [column for column in columns if column.status not in used_statuses]
    while extras:
        rows.append(extras[:2])
        extras = extras[2:]
    return rows


def attention_section_height(attention_items: list[dict]) -> int:
    if not attention_items:
        return 3
    return 2 + len(attention_items)


def layout_columns(stdscr, columns: list[BoardColumn], start_y: int) -> list[list[BoardColumn]]:
    max_y, max_x = stdscr.getmaxyx()
    y = start_y
    rows = chunk_columns(columns, max_x)
    for column in columns:
        column.x = 0
        column.y = 0
        column.width = 0
    for row in rows:
        if not row:
            continue
        width = max(18, max_x // max(1, len(row)))
        row_height = 2 + max(1, max((len(column.items) for column in row), default=1))
        for index, column in enumerate(row):
            column.x = index * width
            column.y = y
            column.width = width
        y += row_height + 1
        if y >= max_y - 2:
            break
    return rows


def draw_attention(stdscr, state: DashboardState, top_y: int) -> int:
    max_y, max_x = stdscr.getmaxyx()
    header_attr = curses.A_BOLD | (
        curses.color_pair(COLOR_HIGHLIGHT) if state.focus_area == "attention" else 0
    )
    safe_addstr(stdscr, top_y, 0, f"Needs Attention ({len(state.attention_items)})", header_attr)
    safe_addstr(stdscr, top_y + 1, 0, "-" * min(max_x - 1, 24), curses.A_DIM)
    item_y = top_y + 2

    if not state.attention_items:
        safe_addstr(stdscr, item_y, 0, "(none)", curses.A_DIM)
        return item_y + 2

    state.selected_attention_index = max(
        0, min(state.selected_attention_index, len(state.attention_items) - 1)
    )
    for index, item in enumerate(state.attention_items):
        if item_y >= max_y - 2:
            break
        marker = ">" if state.focus_area == "attention" and index == state.selected_attention_index else " "
        line = (
            f"{marker} {item.get('id', 'WI-XXX')} {shorten_title(item.get('title', ''), 18)}"
            f" - {item.get('attention_reason', '')}"
        )
        attr = curses.color_pair(attention_color(item))
        if state.focus_area == "attention" and index == state.selected_attention_index:
            attr |= curses.A_BOLD
        safe_addstr(stdscr, item_y, 0, line[: max_x - 1], attr)
        item_y += 1

    return item_y + 1


def draw_column(stdscr, column: BoardColumn, is_selected: bool, selected_index: int) -> None:
    if column.width <= 1:
        return
    max_y, _ = stdscr.getmaxyx()
    header = f"{column.label} ({len(column.items)})"
    header_attr = curses.A_BOLD | (curses.color_pair(COLOR_HIGHLIGHT) if is_selected else 0)
    safe_addstr(stdscr, column.y, column.x, header[: column.width - 1], header_attr)
    safe_addstr(stdscr, column.y + 1, column.x, "-" * max(3, min(column.width - 1, len(header))), curses.A_DIM)

    item_y = column.y + 2
    if not column.items:
        safe_addstr(stdscr, item_y, column.x, "(empty)", curses.A_DIM)
        return

    for index, item in enumerate(column.items):
        if item_y >= max_y - 1:
            break
        marker = ">" if is_selected and index == selected_index else " "
        line = (
            f"{marker} {item['id']} {shorten_title(item.get('title', ''), 16)} "
            f"[{item.get('priority', '?')}/{shorten_model(item.get('assigned_model', ''), 8)}]"
        )
        item_attr = curses.color_pair(priority_color(item.get("priority", "")))
        if is_selected and index == selected_index:
            item_attr |= curses.A_BOLD
        safe_addstr(stdscr, item_y, column.x, line[: column.width - 1], item_attr)
        item_y += 1


def draw_board(stdscr, state: DashboardState) -> None:
    stdscr.erase()
    title = "MATS Dashboard"
    controls = "[q] Quit  [r] Refresh  [Enter] Detail  [p] Copy Prompt  [m] Markdown  [a] Attention"
    safe_addstr(stdscr, 0, 0, title, curses.A_BOLD)
    max_y, max_x = stdscr.getmaxyx()
    safe_addstr(stdscr, 0, max(0, max_x - len(controls) - 1), controls)

    board_top = draw_attention(stdscr, state, 2)
    layout_columns(stdscr, state.columns, board_top)
    clamp_selected_indices(state)
    selected_column = state.current_board_column()
    selected_status = selected_column.status if selected_column else None

    for column in state.columns:
        draw_column(
            stdscr,
            column,
            column.status == selected_status,
            state.selected_indices.get(column.status, 0),
        )

    draw_status_bar(stdscr, state)
    stdscr.refresh()


def build_detail_lines(state: DashboardState, item: dict) -> list[str]:
    lines = [f"{item.get('id', '')}: {item.get('title', '')}", ""]
    for label, key in DETAIL_FIELDS:
        value = item.get(key, "") or "-"
        lines.append(f"{label}: {value}")
    dependencies = ", ".join(item.get("dependencies", [])) or "-"
    lines.append(f"Dependencies: {dependencies}")
    if item.get("attention_reason"):
        lines.append(f"Attention: {item.get('attention_reason')}")
    lines.append("")
    lines.append("Goal")
    lines.append("-" * 4)
    lines.append(item.get("goal", "") or "-")
    lines.append("")
    lines.append("Acceptance Criteria")
    lines.append("-" * 19)
    criteria = item.get("acceptance_criteria", [])
    if criteria:
        lines.extend(criteria)
    else:
        lines.append("-")
    if state.prompt_visible and state.prompt_text:
        lines.append("")
        lines.append("CLI Prompt")
        lines.append("-" * 10)
        lines.extend(state.prompt_text.splitlines())
    return lines


def draw_scrollbar(stdscr, top: int, height: int, total_lines: int, scroll: int) -> None:
    max_y, max_x = stdscr.getmaxyx()
    if total_lines <= height or height < 2:
        return
    bar_x = max_x - 1
    thumb_height = max(1, height * height // total_lines)
    max_scroll = max(1, total_lines - height)
    thumb_offset = (height - thumb_height) * scroll // max_scroll
    for offset in range(height):
        char = "#" if thumb_offset <= offset < thumb_offset + thumb_height else "|"
        safe_addstr(stdscr, top + offset, bar_x, char, curses.A_DIM)


def draw_detail(stdscr, state: DashboardState) -> None:
    stdscr.erase()
    item = state.current_item()
    if item is None:
        state.status_message = "No item selected"
        state.mode = "board"
        draw_board(stdscr, state)
        return

    safe_addstr(stdscr, 0, 0, "[Esc/q] Back  [r] Refresh  [p] Copy Prompt", curses.A_BOLD)
    lines = build_detail_lines(state, item)
    max_y, max_x = stdscr.getmaxyx()
    top = 2
    height = max(1, max_y - top - 1)
    max_scroll = max(0, len(lines) - height)
    state.detail_scroll = max(0, min(state.detail_scroll, max_scroll))
    visible_lines = lines[state.detail_scroll : state.detail_scroll + height]

    for idx, line in enumerate(visible_lines):
        safe_addstr(stdscr, top + idx, 0, line[: max_x - 2])

    draw_scrollbar(stdscr, top, height, len(lines), state.detail_scroll)
    draw_status_bar(stdscr, state)
    stdscr.refresh()


def move_vertical(state: DashboardState, delta: int) -> None:
    if state.focus_area == "attention":
        if not state.attention_items:
            return
        state.selected_attention_index = max(
            0, min(state.selected_attention_index + delta, len(state.attention_items) - 1)
        )
        return
    column = state.current_board_column()
    if column is None or not column.items:
        return
    current_index = state.selected_indices.get(column.status, 0)
    state.selected_indices[column.status] = max(0, min(current_index + delta, len(column.items) - 1))


def move_horizontal(state: DashboardState, delta: int) -> None:
    if state.focus_area == "attention":
        if delta != 0 and state.columns:
            state.focus_area = "board"
        return
    if not state.columns:
        return
    state.selected_column = max(0, min(state.selected_column + delta, len(state.columns) - 1))
    clamp_selected_indices(state)


def copy_prompt(state: DashboardState) -> None:
    item = state.current_item()
    if item is None:
        state.status_message = "No item in selected column"
        return
    prompt = get_cli_prompt(item, state.project_root)
    state.prompt_text = prompt
    try:
        subprocess.run(["pbcopy"], input=prompt, text=True, check=True)
    except (FileNotFoundError, subprocess.CalledProcessError) as exc:
        state.prompt_visible = True
        state.mode = "detail"
        state.detail_scroll = 0
        state.status_message = f"pbcopy unavailable ({exc.__class__.__name__}); prompt shown in detail view"
        return
    state.prompt_visible = False
    state.status_message = f"Prompt fuer {item.get('id', 'item')} kopiert"


def regenerate_markdown(state: DashboardState) -> None:
    output_path = os.path.join(state.project_root, "00-dashboard", "dashboard.md")
    refresh_state(state)
    generate_markdown(state.items, output_path)
    state.status_message = "dashboard.md generiert"


def refresh_view(state: DashboardState, *, manual: bool = False) -> None:
    changed = refresh_state(state)
    if manual:
        state.status_message = "Ansicht aktualisiert"
    elif changed:
        state.status_message = "Automatisch aktualisiert"


def handle_board_input(state: DashboardState, key: int) -> bool:
    if key == -1:
        refresh_view(state)
        return True
    if key in (ord("q"),):
        return False
    if key in (curses.KEY_RIGHT, ord("l")):
        move_horizontal(state, 1)
    elif key in (curses.KEY_LEFT, ord("h")):
        move_horizontal(state, -1)
    elif key in (curses.KEY_DOWN, ord("j")):
        move_vertical(state, 1)
    elif key in (curses.KEY_UP, ord("k")):
        move_vertical(state, -1)
    elif key in (10, 13, curses.KEY_ENTER):
        if state.current_item() is not None:
            state.mode = "detail"
            state.detail_scroll = 0
            state.prompt_visible = False
            state.status_message = f"Detail fuer {state.current_item().get('id', 'item')}"
        else:
            state.status_message = "No item in selected column"
    elif key == ord("a"):
        if state.attention_items:
            state.focus_area = "attention"
            state.status_message = "Needs Attention fokussiert"
        else:
            state.status_message = "Keine Attention-Items"
    elif key == ord("p"):
        copy_prompt(state)
    elif key == ord("m"):
        regenerate_markdown(state)
    elif key == ord("r"):
        refresh_view(state, manual=True)
    elif key == curses.KEY_RESIZE:
        state.status_message = "Resize erkannt"
    return True


def handle_detail_input(state: DashboardState, key: int) -> bool:
    if key == -1:
        refresh_view(state)
        return True
    if key in (27, ord("q")):
        state.mode = "board"
        state.detail_scroll = 0
        return True
    if key in (curses.KEY_DOWN, ord("j")):
        state.detail_scroll += 1
    elif key in (curses.KEY_UP, ord("k")):
        state.detail_scroll -= 1
    elif key == ord("p"):
        copy_prompt(state)
    elif key == ord("m"):
        regenerate_markdown(state)
    elif key == ord("r"):
        refresh_view(state, manual=True)
    elif key == curses.KEY_RESIZE:
        state.status_message = "Resize erkannt"
    return True


def dashboard_main(stdscr, project_root: str) -> int:
    try:
        curses.curs_set(0)
    except curses.error:
        pass
    stdscr.keypad(True)
    stdscr.timeout(AUTO_REFRESH_MS)
    init_colors()
    state = load_state(project_root)

    while True:
        if state.mode == "detail":
            draw_detail(stdscr, state)
        else:
            draw_board(stdscr, state)

        key = stdscr.getch()
        if state.mode == "detail":
            keep_running = handle_detail_input(state, key)
        else:
            keep_running = handle_board_input(state, key)
        if not keep_running:
            return 0


def main() -> int:
    args = parse_args()
    project_root = os.path.abspath(args.root)
    if not os.path.isdir(os.path.join(project_root, "03-work-items")):
        print(f"Project root missing 03-work-items/: {project_root}", file=sys.stderr)
        return 1
    return curses.wrapper(dashboard_main, project_root)


if __name__ == "__main__":
    raise SystemExit(main())
