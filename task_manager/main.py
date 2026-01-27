import json
import csv
from dataclasses import asdict, dataclass
from datetime import date, datetime
from pathlib import Path
from typing import List, Optional

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt
from rich import box
from rich.markup import escape  # to safely show user text in Rich

DATA_FILE = Path("tasks.json")
console = Console()


@dataclass
class Task:
    id: int
    title: str
    is_done: bool = False
    # Stored as ISO string "YYYY-MM-DD" or None
    due_date: Optional[str] = None
    # "low", "medium", or "high"
    priority: str = "medium"
    # Free-text notes from the user
    notes: Optional[str] = None
    # Category / tag (e.g. Work, Personal, School)
    category: Optional[str] = None


class TaskManager:
    def __init__(self) -> None:
        self.tasks: List[Task] = []
        self._next_id: int = 1
        self.load()

    # ---------- Persistence ----------
    def load(self) -> None:
        if not DATA_FILE.exists():
            return

        try:
            data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            # Old JSON files may not have notes/category – dataclass defaults handle that
            self.tasks = [Task(**item) for item in data.get("tasks", [])]
            max_id = max((t.id for t in self.tasks), default=0)
            self._next_id = max_id + 1
        except Exception as e:
            console.print(
                f"[yellow]Warning:[/] could not load {DATA_FILE}. "
                f"Starting fresh. ({e})"
            )

    def save(self) -> None:
        data = {"tasks": [asdict(t) for t in self.tasks]}
        DATA_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")

    # ---------- Internal helpers ----------
    def _find_task(self, task_id: int) -> Optional[Task]:
        for task in self.tasks:
            if task.id == task_id:
                return task
        return None

    # ---------- Summary ----------
    def get_summary(self) -> dict:
        today = date.today()
        total = len(self.tasks)
        completed = sum(1 for t in self.tasks if t.is_done)
        active = total - completed

        overdue = 0
        due_today = 0
        for t in self.tasks:
            if not t.due_date or t.is_done:
                continue
            try:
                d = datetime.strptime(t.due_date, "%Y-%m-%d").date()
            except ValueError:
                continue
            if d < today:
                overdue += 1
            elif d == today:
                due_today += 1

        return {
            "total": total,
            "completed": completed,
            "active": active,
            "overdue": overdue,
            "due_today": due_today,
        }

    # ---------- App actions ----------
    def add_task(
        self,
        title: str,
        due_date_iso: Optional[str],
        priority: str,
        notes: Optional[str],
        category: Optional[str],
    ) -> None:
        task = Task(
            id=self._next_id,
            title=title,
            due_date=due_date_iso,
            priority=priority,
            notes=notes or None,
            category=category or None,
        )
        self.tasks.append(task)
        self._next_id += 1
        self.save()

        priority_label = priority.capitalize()
        parts = [
            f"[green]✔ Added task #{task.id}[/]: [bold]{task.title}[/]",
            f"(Priority: [bold]{priority_label}[/]",
        ]
        if due_date_iso:
            parts.append(f"due {due_date_iso}")
        if category:
            parts.append(f"category {category}")
        parts.append(")")
        console.print(" ".join(parts))

    def list_tasks(
        self,
        tasks: Optional[List[Task]] = None,
        title: str = "Your Tasks",
    ) -> None:
        """
        Render tasks in a table. If `tasks` is None, show all tasks.
        """
        if tasks is None:
            tasks = self.tasks

        if not tasks:
            console.print("[cyan]No tasks to show for this view.[/cyan]")
            return

        today = date.today()
        priority_order = {"high": 0, "medium": 1, "low": 2}

        sorted_tasks = sorted(
            tasks,
            key=lambda t: (priority_order.get(t.priority, 1), t.id)
        )

        table = Table(
            title=title,
            box=box.ROUNDED,
            show_lines=True,
        )
        table.add_column("ID", style="bold white", justify="center")
        table.add_column("Title", style="bold")
        table.add_column("Status", style="cyan", justify="center")
        table.add_column("Priority", style="magenta", justify="center")
        table.add_column("Due", style="yellow", justify="center")
        table.add_column("Category", style="cyan", justify="center")
        table.add_column("Notes / Flags", style="red")

        for task in sorted_tasks:
            # Status with emoji
            if task.is_done:
                status_text = "[green]✅ Done[/green]"
            else:
                status_text = "[yellow]⏳ Active[/yellow]"

            # Priority with emoji
            if task.priority == "high":
                priority_text = "[bold red]🔥 HIGH[/bold red]"
            elif task.priority == "low":
                priority_text = "[blue]🟦 LOW[/blue]"
            else:
                priority_text = "[yellow]⚡ MEDIUM[/yellow]"

            # Due / flags (overdue / today)
            due_text = ""
            flags: List[str] = []
            if task.due_date:
                due_text = task.due_date
                try:
                    due = datetime.strptime(task.due_date, "%Y-%m-%d").date()
                    if not task.is_done:
                        if due < today:
                            flags.append("[bold red]⚠ OVERDUE[/bold red]")
                        elif due == today:
                            flags.append("[bold magenta]📅 Today[/bold magenta]")
                except ValueError:
                    flags.append("[red]Invalid date[/red]")

            # Category
            category_text = ""
            if task.category:
                category_text = f"[cyan]{escape(task.category)}[/cyan]"

            # User notes
            note_text = ""
            if task.notes:
                safe = escape(task.notes)
                note_text = f"[white]{safe}[/white]"

            # Combine flags + notes
            if flags and note_text:
                notes_cell = " | ".join(flags + [note_text])
            elif flags:
                notes_cell = " | ".join(flags)
            else:
                notes_cell = note_text

            table.add_row(
                str(task.id),
                task.title,
                status_text,
                priority_text,
                due_text,
                category_text,
                notes_cell,
            )

        console.print()
        console.print(table)
        console.print()

    def complete_task(self, task_id: int) -> None:
        task = self._find_task(task_id)
        if task is None:
            console.print(f"[red]No task found with id {task_id}.[/red]")
            return

        task.is_done = True
        self.save()
        console.print(f"[green]✔ Marked task #{task.id} as done.[/green]")

    def delete_task(self, task_id: int) -> None:
        for i, task in enumerate(self.tasks):
            if task.id == task_id:
                del self.tasks[i]
                self.save()
                console.print(f"[green]✔ Deleted task #{task.id}.[/green]")
                return
        console.print(f"[red]No task found with id {task_id}.[/red]")

    def update_title(self, task_id: int, new_title: str) -> None:
        task = self._find_task(task_id)
        if task is None:
            console.print(f"[red]No task found with id {task_id}.[/red]")
            return

        task.title = new_title
        self.save()
        console.print(
            f"[green]✔ Updated title of task #{task.id} to:[/] [bold]{new_title}[/bold]"
        )

    def update_due_date(self, task_id: int, new_due_date: Optional[str]) -> None:
        task = self._find_task(task_id)
        if task is None:
            console.print(f"[red]No task found with id {task_id}.[/red]")
            return

        task.due_date = new_due_date
        self.save()
        if new_due_date is None:
            console.print(f"[green]✔ Cleared due date for task #{task.id}.[/green]")
        else:
            console.print(
                f"[green]✔ Updated due date for task #{task.id} to:[/] [yellow]{new_due_date}[/yellow]"
            )

    def update_priority(self, task_id: int, new_priority: str) -> None:
        task = self._find_task(task_id)
        if task is None:
            console.print(f"[red]No task found with id {task_id}.[/red]")
            return

        task.priority = new_priority
        self.save()
        label = new_priority.capitalize()
        console.print(
            f"[green]✔ Updated priority for task #{task.id} to:[/] [bold]{label}[/bold]"
        )

    def update_notes(self, task_id: int, new_notes: Optional[str]) -> None:
        task = self._find_task(task_id)
        if task is None:
            console.print(f"[red]No task found with id {task_id}.[/red]")
            return

        task.notes = new_notes or None
        self.save()
        if task.notes:
            console.print(
                f"[green]✔ Updated notes for task #{task.id}.[/green]"
            )
        else:
            console.print(
                f"[yellow]Notes cleared for task #{task.id}.[/yellow]"
            )

    def update_category(self, task_id: int, new_category: Optional[str]) -> None:
        task = self._find_task(task_id)
        if task is None:
            console.print(f"[red]No task found with id {task_id}.[/red]")
            return

        task.category = new_category or None
        self.save()
        if task.category:
            console.print(
                f"[green]✔ Updated category for task #{task.id} to:[/] "
                f"[cyan]{escape(task.category)}[/cyan]"
            )
        else:
            console.print(
                f"[yellow]Category cleared for task #{task.id}.[/yellow]"
            )


# ---------- Helper functions ----------

def prompt_for_due_date() -> Optional[str]:
    """
    Ask the user for a due date in YYYY-MM-DD format.
    Returns an ISO string or None if left blank.
    """
    while True:
        raw = Prompt.ask(
            "Due date ([bold]YYYY-MM-DD[/], leave blank for none)",
            default="",
            show_default=False,
        ).strip()
        if raw == "":
            return None
        try:
            parsed = datetime.strptime(raw, "%Y-%m-%d").date()
            return parsed.isoformat()
        except ValueError:
            console.print(
                "[red]Invalid date format.[/] Use [bold]YYYY-MM-DD[/], e.g. 2026-01-19."
            )


def prompt_for_priority() -> str:
    """
    Ask the user for a priority: low, medium, or high.
    Returns one of: 'low', 'medium', 'high'.
    """
    while True:
        console.print(
            "Priority: [blue]1) 🟦 Low[/blue]  "
            "[yellow]2) ⚡ Medium[/yellow]  "
            "[red]3) 🔥 High[/red]"
        )
        choice = Prompt.ask(
            "Choose priority (1-3, default 2)",
            default="2",
        ).strip()
        if choice == "" or choice == "2":
            return "medium"
        elif choice == "1":
            return "low"
        elif choice == "3":
            return "high"
        else:
            console.print("[red]Invalid choice.[/] Please enter 1, 2, or 3.")


def prompt_for_priority_edit(current: str) -> Optional[str]:
    """
    Edit priority. Returns:
    - 'low' / 'medium' / 'high' to change
    - None to keep current
    """
    current_label = current.capitalize()
    console.print(f"Current priority: [bold]{current_label}[/bold]")
    console.print(
        "New priority: [blue]1) 🟦 Low[/blue]  "
        "[yellow]2) ⚡ Medium[/yellow]  "
        "[red]3) 🔥 High[/red]"
    )
    choice = Prompt.ask(
        "Choose new priority (1-3, or Enter to keep)",
        default="",
        show_default=False,
    ).strip()
    if choice == "":
        return None
    elif choice == "1":
        return "low"
    elif choice == "2":
        return "medium"
    elif choice == "3":
        return "high"
    else:
        console.print("[red]Invalid choice. Keeping current priority.[/red]")
        return None


def show_filter_menu(manager: TaskManager) -> None:
    """
    Display filter options and show a filtered task view.
    """
    console.print()
    console.print(Panel.fit("Filter tasks", border_style="magenta"))

    console.print("[bold white]1.[/] All tasks")
    console.print("[bold white]2.[/] Active only (⏳)")
    console.print("[bold white]3.[/] Completed only (✅)")
    console.print("[bold white]4.[/] Overdue (⚠)")
    console.print("[bold white]5.[/] Due today (📅)")
    console.print("[bold white]6.[/] High priority only (🔥)")
    console.print("[bold white]7.[/] By category (tag)")
    console.print("[bold white]8.[/] Back")

    choice = Prompt.ask(
        "\nChoose a filter (1-8)",
        default="8",
    ).strip()

    today = date.today()
    tasks = manager.tasks

    if choice == "1":
        manager.list_tasks()

    elif choice == "2":
        filtered = [t for t in tasks if not t.is_done]
        manager.list_tasks(filtered, title="Active Tasks")

    elif choice == "3":
        filtered = [t for t in tasks if t.is_done]
        manager.list_tasks(filtered, title="Completed Tasks")

    elif choice == "4":
        filtered: List[Task] = []
        for t in tasks:
            if t.is_done or not t.due_date:
                continue
            try:
                d = datetime.strptime(t.due_date, "%Y-%m-%d").date()
                if d < today:
                    filtered.append(t)
            except ValueError:
                continue
        manager.list_tasks(filtered, title="Overdue Tasks")

    elif choice == "5":
        filtered = []
        for t in tasks:
            if t.is_done or not t.due_date:
                continue
            try:
                d = datetime.strptime(t.due_date, "%Y-%m-%d").date()
                if d == today:
                    filtered.append(t)
            except ValueError:
                continue
        manager.list_tasks(filtered, title="Tasks Due Today")

    elif choice == "6":
        filtered = [t for t in tasks if t.priority == "high"]
        manager.list_tasks(filtered, title="High Priority Tasks (🔥)")

    elif choice == "7":
        raw = Prompt.ask(
            "Category name to filter by (case-insensitive, blank to cancel)",
            default="",
            show_default=False,
        ).strip()
        if not raw:
            console.print("[yellow]Category filter cancelled.[/yellow]")
            return
        lowered = raw.lower()
        filtered = [
            t for t in tasks
            if (t.category or "").lower() == lowered
        ]
        manager.list_tasks(
            filtered,
            title=f"Tasks in category: {escape(raw)}",
        )

    elif choice == "8":
        console.print("[yellow]Filter cancelled.[/yellow]")

    else:
        console.print("[red]Invalid filter choice.[/red]")


def search_tasks(tasks: List[Task], query: str) -> List[Task]:
    """
    Return tasks whose title, notes, or category contain the query
    (case-insensitive). If query is a pure integer, also match id.
    """
    query = query.strip()
    if not query:
        return []

    lowered = query.lower()
    matches: List[Task] = []

    id_query: Optional[int] = None
    if query.isdigit():
        id_query = int(query)

    for task in tasks:
        in_title = lowered in task.title.lower()
        in_notes = lowered in (task.notes or "").lower()
        in_category = lowered in (task.category or "").lower()
        id_match = id_query is not None and task.id == id_query

        if in_title or in_notes or in_category or id_match:
            matches.append(task)

    return matches


def show_search_menu(manager: TaskManager) -> None:
    """
    Prompt for a search query and show matching tasks.
    """
    console.print()
    console.print(Panel.fit("🔎 Search Tasks", border_style="cyan"))

    query = Prompt.ask(
        "Enter search text (in title/notes/category or task ID, blank to cancel)",
        default="",
        show_default=False,
    ).strip()

    if not query:
        console.print("[yellow]Search cancelled.[/yellow]")
        return

    results = search_tasks(manager.tasks, query)

    if not results:
        console.print(
            f"[yellow]No tasks found matching[/yellow] [bold]{escape(query)}[/bold]."
        )
        return

    title = f"Search results for: {escape(query)} ({len(results)} task(s))"
    manager.list_tasks(results, title=title)


# ---------- Export / Import ----------

def export_to_json(manager: TaskManager) -> None:
    if not manager.tasks:
        console.print("[yellow]No tasks to export.[/yellow]")
        return

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"tasks_export_{stamp}.json"
    path = Path(filename)
    data = {"tasks": [asdict(t) for t in manager.tasks]}
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    console.print(f"[green]✔ Exported tasks to JSON:[/] [bold]{filename}[/bold]")


def export_to_csv(manager: TaskManager) -> None:
    if not manager.tasks:
        console.print("[yellow]No tasks to export.[/yellow]")
        return

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"tasks_export_{stamp}.csv"
    path = Path(filename)

    fieldnames = [
        "id",
        "title",
        "is_done",
        "due_date",
        "priority",
        "category",
        "notes",
    ]

    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for t in manager.tasks:
            writer.writerow(
                {
                    "id": t.id,
                    "title": t.title,
                    "is_done": t.is_done,
                    "due_date": t.due_date or "",
                    "priority": t.priority,
                    "category": t.category or "",
                    "notes": t.notes or "",
                }
            )

    console.print(f"[green]✔ Exported tasks to CSV:[/] [bold]{filename}[/bold]")


def export_to_text(manager: TaskManager) -> None:
    if not manager.tasks:
        console.print("[yellow]No tasks to export.[/yellow]")
        return

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"tasks_export_{stamp}.txt"
    path = Path(filename)

    lines: List[str] = []
    summary = manager.get_summary()
    lines.append("Task Manager Export")
    lines.append("===================")
    lines.append(f"Total tasks: {summary['total']}")
    lines.append(f"Completed : {summary['completed']}")
    lines.append(f"Active    : {summary['active']}")
    lines.append(f"Overdue   : {summary['overdue']}")
    lines.append(f"Due today : {summary['due_today']}")
    lines.append("")
    lines.append("Tasks:")
    lines.append("------")

    today = date.today()

    for t in manager.tasks:
        status = "Done" if t.is_done else "Active"
        due = t.due_date or "None"
        cat = t.category or "None"
        flags: List[str] = []
        if t.due_date and not t.is_done:
            try:
                d = datetime.strptime(t.due_date, "%Y-%m-%d").date()
                if d < today:
                    flags.append("OVERDUE")
                elif d == today:
                    flags.append("TODAY")
            except ValueError:
                flags.append("INVALID_DATE")

        flag_str = f" [{' | '.join(flags)}]" if flags else ""
        lines.append(
            f"- (#{t.id}) [{status}] [Priority: {t.priority}] "
            f"[Category: {cat}] [Due: {due}]{flag_str}"
        )
        if t.notes:
            lines.append(f"    Notes: {t.notes}")
        lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")
    console.print(f"[green]✔ Exported tasks to text file:[/] [bold]{filename}[/bold]")


def import_from_json(manager: TaskManager) -> None:
    console.print()
    console.print(
        "[bold]Import from JSON[/bold]\n"
        "[dim]File must contain {'tasks': [...]} in the same structure as exports.[/dim]"
    )

    default_name = "tasks_import.json"
    filename = Prompt.ask(
        f"Enter JSON filename (default: {default_name}, blank to cancel)",
        default="",
        show_default=False,
    ).strip()

    if filename == "":
        console.print("[yellow]Import cancelled.[/yellow]")
        return

    path = Path(filename)
    if not path.exists():
        console.print(f"[red]File not found:[/] {filename}")
        return

    try:
        data_text = path.read_text(encoding="utf-8")
        data = json.loads(data_text)
    except Exception as e:
        console.print(f"[red]Failed to read/parse JSON:[/] {e}")
        return

    # Support {"tasks": [...]} or just [...]
    raw_tasks = data.get("tasks") if isinstance(data, dict) else data
    if not isinstance(raw_tasks, list):
        console.print("[red]Invalid JSON format: expected a list of tasks.[/red]")
        return

    imported: List[Task] = []
    for item in raw_tasks:
        if not isinstance(item, dict):
            continue
        try:
            imported.append(Task(**item))
        except TypeError:
            # Skip tasks that don't match the Task fields
            continue

    if not imported:
        console.print("[yellow]No valid tasks found to import.[/yellow]")
        return

    # Reassign IDs to avoid collisions and append
    start_id = getattr(manager, "_next_id", 1)
    for i, t in enumerate(imported, start=start_id):
        t.id = i

    manager.tasks.extend(imported)
    manager._next_id = start_id + len(imported)
    manager.save()

    console.print(
        f"[green]✔ Imported {len(imported)} task(s) from[/green] [bold]{filename}[/bold]"
    )


def show_export_import_menu(manager: TaskManager) -> None:
    console.print()
    console.print(Panel.fit("Export / Import", border_style="blue"))

    console.print("[bold white]1.[/] Export to JSON (backup)")
    console.print("[bold white]2.[/] Export to CSV")
    console.print("[bold white]3.[/] Export to text file")
    console.print("[bold white]4.[/] Import from JSON (append)")
    console.print("[bold white]5.[/] Back")

    choice = Prompt.ask(
        "\nChoose an option (1-5)",
        default="5",
    ).strip()

    if choice == "1":
        export_to_json(manager)
    elif choice == "2":
        export_to_csv(manager)
    elif choice == "3":
        export_to_text(manager)
    elif choice == "4":
        import_from_json(manager)
    elif choice == "5":
        console.print("[yellow]Export/Import menu closed.[/yellow]")
    else:
        console.print("[red]Invalid choice.[/red]")


def main() -> None:
    manager = TaskManager()

    while True:
        console.print()

        # Summary dashboard
        summary = manager.get_summary()
        summary_text = (
            f"[bold white]📊 Summary[/bold white]\n"
            f"Total tasks: [cyan]{summary['total']}[/cyan]\n"
            f"Completed:  [green]✅ {summary['completed']}[/green]\n"
            f"Active:     [yellow]⏳ {summary['active']}[/yellow]\n"
            f"Overdue:    [red]⚠ {summary['overdue']}[/red]\n"
            f"Due today:  [magenta]📅 {summary['due_today']}[/magenta]"
        )
        console.print(
            Panel.fit(summary_text, border_style="green", title="Overview")
        )

        # Main menu panel
        console.print(
            Panel.fit(
                "[bold cyan]Task Manager[/bold cyan]\n"
                "[dim]A simple CLI to manage your tasks[/dim]",
                border_style="cyan",
            )
        )

        console.print("[bold white]1.[/] List tasks")
        console.print("[bold white]2.[/] Add task")
        console.print("[bold white]3.[/] Complete task")
        console.print("[bold white]4.[/] Delete task")
        console.print("[bold white]5.[/] Edit task")
        console.print("[bold white]6.[/] Filter tasks")
        console.print("[bold white]7.[/] Search tasks")
        console.print("[bold white]8.[/] Export / Import")
        console.print("[bold white]9.[/] Quit")

        choice = Prompt.ask(
            "\nChoose an option (1-9)",
            default="1",
        ).strip()

        if choice == "1":
            manager.list_tasks()

        elif choice == "2":
            title = Prompt.ask("Task title").strip()
            if title:
                due_date_iso = prompt_for_due_date()
                priority = prompt_for_priority()
                category_raw = Prompt.ask(
                    "Category (optional, e.g. Work, Personal, School)",
                    default="",
                    show_default=False,
                ).strip()
                category = category_raw or None
                notes_raw = Prompt.ask(
                    "Notes (optional, leave blank for none)",
                    default="",
                    show_default=False,
                ).strip()
                notes = notes_raw or None
                manager.add_task(title, due_date_iso, priority, notes, category)
            else:
                console.print("[red]Title cannot be empty.[/red]")

        elif choice == "3":
            task_id_str = Prompt.ask("Task id to complete").strip()
            if task_id_str.isdigit():
                manager.complete_task(int(task_id_str))
            else:
                console.print("[red]Please enter a valid number.[/red]")

        elif choice == "4":
            task_id_str = Prompt.ask("Task id to delete").strip()
            if task_id_str.isdigit():
                manager.delete_task(int(task_id_str))
            else:
                console.print("[red]Please enter a valid number.[/red]")

        elif choice == "5":
            task_id_str = Prompt.ask("Task id to edit").strip()
            if not task_id_str.isdigit():
                console.print("[red]Please enter a valid number.[/red]")
                continue

            task_id = int(task_id_str)
            task = manager._find_task(task_id)
            if task is None:
                console.print(f"[red]No task found with id {task_id}.[/red]")
                continue

            current_priority_label = task.priority.capitalize()
            console.print()
            console.print(
                Panel(
                    f"[bold]Editing task #{task.id}[/bold]\n"
                    f"[cyan]{task.title}[/cyan]\n\n"
                    f"Current due date: [yellow]{task.due_date or 'None'}[/yellow]\n"
                    f"Current priority: [magenta]{current_priority_label}[/magenta]\n"
                    f"Current category: [cyan]{escape(task.category) if task.category else 'None'}[/cyan]\n"
                    f"Current notes: [white]{escape(task.notes) if task.notes else 'None'}[/white]",
                    border_style="cyan",
                )
            )

            console.print("1. Title")
            console.print("2. Due date")
            console.print("3. Priority")
            console.print("4. Notes")
            console.print("5. Category")
            console.print("6. Cancel")

            sub = Prompt.ask("Choose an option (1-6)", default="6").strip()
            if sub == "1":
                new_title = Prompt.ask("New title (leave blank to cancel)").strip()
                if new_title:
                    manager.update_title(task_id, new_title)
                else:
                    console.print("[yellow]Title unchanged.[/yellow]")

            elif sub == "2":
                prompt = (
                    f"New due date (YYYY-MM-DD). "
                    f"Leave blank to keep current, '-' to clear "
                    f"(Current: {task.due_date or 'None'})"
                )
                raw = Prompt.ask(prompt, default="", show_default=False).strip()
                if raw == "":
                    console.print("[yellow]Due date unchanged.[/yellow]")
                elif raw == "-":
                    manager.update_due_date(task_id, None)
                else:
                    try:
                        parsed = datetime.strptime(raw, "%Y-%m-%d").date()
                        manager.update_due_date(task_id, parsed.isoformat())
                    except ValueError:
                        console.print(
                            "[red]Invalid date format. Due date unchanged.[/red]"
                        )

            elif sub == "3":
                new_priority = prompt_for_priority_edit(task.priority)
                if new_priority is None:
                    console.print("[yellow]Priority unchanged.[/yellow]")
                else:
                    manager.update_priority(task_id, new_priority)

            elif sub == "4":
                new_notes = Prompt.ask(
                    "New notes (leave blank to clear)",
                    default="",
                    show_default=False,
                ).strip()
                manager.update_notes(task_id, new_notes)

            elif sub == "5":
                new_category = Prompt.ask(
                    "New category (leave blank to clear)",
                    default="",
                    show_default=False,
                ).strip()
                manager.update_category(task_id, new_category)

            elif sub == "6":
                console.print("[yellow]Edit cancelled.[/yellow]")
            else:
                console.print("[red]Invalid choice. Edit cancelled.[/red]")

        elif choice == "6":
            show_filter_menu(manager)

        elif choice == "7":
            show_search_menu(manager)

        elif choice == "8":
            show_export_import_menu(manager)

        elif choice == "9":
            console.print("[cyan]Goodbye![/cyan]")
            break

        else:
            console.print("[red]Invalid choice. Please pick 1-9.[/red]")


if __name__ == "__main__":
    main()
