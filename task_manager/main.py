import json
from dataclasses import asdict, dataclass
from datetime import date, datetime
from pathlib import Path
from typing import List, Optional

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt
from rich import box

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

    # ---------- App actions ----------
    def add_task(self, title: str, due_date_iso: Optional[str], priority: str) -> None:
        task = Task(id=self._next_id, title=title, due_date=due_date_iso, priority=priority)
        self.tasks.append(task)
        self._next_id += 1
        self.save()

        priority_label = priority.capitalize()
        if due_date_iso:
            console.print(
                f"[green]✔ Added task #{task.id}[/]: [bold]{task.title}[/] "
                f"(Priority: [bold]{priority_label}[/], due {due_date_iso})"
            )
        else:
            console.print(
                f"[green]✔ Added task #{task.id}[/]: [bold]{task.title}[/] "
                f"(Priority: [bold]{priority_label}[/])"
            )

    def list_tasks(self) -> None:
        if not self.tasks:
            console.print("[cyan]No tasks yet.[/cyan]")
            return

        today = date.today()
        priority_order = {"high": 0, "medium": 1, "low": 2}

        sorted_tasks = sorted(
            self.tasks,
            key=lambda t: (priority_order.get(t.priority, 1), t.id)
        )

        table = Table(
            title="Your Tasks",
            box=box.ROUNDED,
            show_lines=True,
        )
        table.add_column("ID", style="bold white", justify="center")
        table.add_column("Title", style="bold")
        table.add_column("Status", style="cyan", justify="center")
        table.add_column("Priority", style="magenta", justify="center")
        table.add_column("Due", style="yellow", justify="center")
        table.add_column("Notes", style="red")

        for task in sorted_tasks:
            # Status
            if task.is_done:
                status_text = "[green]✅ Done[/green]"
            else:
                status_text = "[yellow]⏳ Active[/yellow]"

            # Priority
            if task.priority == "high":
                priority_text = "[bold red]HIGH[/bold red]"
            elif task.priority == "low":
                priority_text = "[blue]LOW[/blue]"
            else:
                priority_text = "[yellow]MEDIUM[/yellow]"

            # Due / overdue
            due_text = ""
            notes_text = ""
            if task.due_date:
                due_text = task.due_date
                try:
                    due = datetime.strptime(task.due_date, "%Y-%m-%d").date()
                    overdue = (not task.is_done) and due < today
                    if overdue:
                        notes_text = "[bold red]OVERDUE[/bold red]"
                except ValueError:
                    notes_text = "[red]Invalid date[/red]"

            table.add_row(
                str(task.id),
                task.title,
                status_text,
                priority_text,
                due_text,
                notes_text,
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
        console.print("Priority: [blue]1) Low[/blue]  [yellow]2) Medium[/yellow]  [red]3) High[/red]")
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
    console.print("New priority: [blue]1) Low[/blue]  [yellow]2) Medium[/yellow]  [red]3) High[/red]")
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


def main() -> None:
    manager = TaskManager()

    while True:
        console.print()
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
        console.print("[bold white]6.[/] Quit")

        choice = Prompt.ask(
            "\nChoose an option (1-6)",
            default="1",
        ).strip()

        if choice == "1":
            manager.list_tasks()

        elif choice == "2":
            title = Prompt.ask("Task title").strip()
            if title:
                due_date_iso = prompt_for_due_date()
                priority = prompt_for_priority()
                manager.add_task(title, due_date_iso, priority)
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
                    f"Current priority: [magenta]{current_priority_label}[/magenta]",
                    border_style="cyan",
                )
            )

            console.print("1. Title")
            console.print("2. Due date")
            console.print("3. Priority")
            console.print("4. Cancel")

            sub = Prompt.ask("Choose an option (1-4)", default="4").strip()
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
                console.print("[yellow]Edit cancelled.[/yellow]")
            else:
                console.print("[red]Invalid choice. Edit cancelled.[/red]")

        elif choice == "6":
            console.print("[cyan]Goodbye![/cyan]")
            break

        else:
            console.print("[red]Invalid choice. Please pick 1-6.[/red]")


if __name__ == "__main__":
    main()
