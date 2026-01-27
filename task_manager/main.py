import json
from dataclasses import asdict, dataclass
from datetime import date, datetime
from pathlib import Path
from typing import List, Optional

from colorama import Fore, Style, init as colorama_init

DATA_FILE = Path("tasks.json")

# Initialize colorama for Windows terminals
colorama_init(autoreset=True)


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
            print(f"{Fore.YELLOW}Warning: could not load {DATA_FILE}. Starting fresh. ({e}){Style.RESET_ALL}")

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
        msg = f"Added task #{task.id}: {task.title} (Priority: {priority_label}"
        if due_date_iso:
            msg += f", due {due_date_iso}"
        msg += ")"
        print(Fore.GREEN + msg + Style.RESET_ALL)

    def list_tasks(self) -> None:
        if not self.tasks:
            print(Fore.CYAN + "No tasks yet." + Style.RESET_ALL)
            return

        today = date.today()
        priority_order = {"high": 0, "medium": 1, "low": 2}

        sorted_tasks = sorted(
            self.tasks,
            key=lambda t: (priority_order.get(t.priority, 1), t.id)
        )

        print(Fore.CYAN + "\nYour tasks:" + Style.RESET_ALL)
        for task in sorted_tasks:
            status = "[x]" if task.is_done else "[ ]"
            priority_label = task.priority.capitalize()

            # Colors
            status_color = Fore.GREEN if task.is_done else Fore.YELLOW
            if task.priority == "high":
                priority_color = Fore.RED
            elif task.priority == "low":
                priority_color = Fore.BLUE
            else:
                priority_color = Fore.YELLOW

            line = f"{status} {task.id}: {task.title} (Priority: {priority_label}"
            overdue_text = ""

            if task.due_date:
                try:
                    due = datetime.strptime(task.due_date, "%Y-%m-%d").date()
                    overdue = (not task.is_done) and due < today
                    line += f", due {task.due_date}"
                    if overdue:
                        overdue_text = " - OVERDUE"
                except ValueError:
                    line += f", due {task.due_date}"

            line += overdue_text + ")"

            if overdue_text:
                print(Fore.RED + status + " " + line[len(status) + 1:] + Style.RESET_ALL)
            else:
                print(
                    status_color + status + Style.RESET_ALL
                    + " "
                    + priority_color + line[len(status) + 1:] + Style.RESET_ALL
                )
        print()

    def complete_task(self, task_id: int) -> None:
        task = self._find_task(task_id)
        if task is None:
            print(Fore.RED + f"No task found with id {task_id}." + Style.RESET_ALL)
            return

        task.is_done = True
        self.save()
        print(Fore.GREEN + f"Marked task #{task.id} as done." + Style.RESET_ALL)

    def delete_task(self, task_id: int) -> None:
        for i, task in enumerate(self.tasks):
            if task.id == task_id:
                del self.tasks[i]
                self.save()
                print(Fore.GREEN + f"Deleted task #{task.id}." + Style.RESET_ALL)
                return
        print(Fore.RED + f"No task found with id {task_id}." + Style.RESET_ALL)

    # ---- New: editing fields ----
    def update_title(self, task_id: int, new_title: str) -> None:
        task = self._find_task(task_id)
        if task is None:
            print(Fore.RED + f"No task found with id {task_id}." + Style.RESET_ALL)
            return

        task.title = new_title
        self.save()
        print(Fore.GREEN + f"Updated title of task #{task.id} to: {new_title}" + Style.RESET_ALL)

    def update_due_date(self, task_id: int, new_due_date: Optional[str]) -> None:
        task = self._find_task(task_id)
        if task is None:
            print(Fore.RED + f"No task found with id {task_id}." + Style.RESET_ALL)
            return

        task.due_date = new_due_date
        self.save()
        if new_due_date is None:
            print(Fore.GREEN + f"Cleared due date for task #{task.id}." + Style.RESET_ALL)
        else:
            print(Fore.GREEN + f"Updated due date for task #{task.id} to: {new_due_date}" + Style.RESET_ALL)

    def update_priority(self, task_id: int, new_priority: str) -> None:
        task = self._find_task(task_id)
        if task is None:
            print(Fore.RED + f"No task found with id {task_id}." + Style.RESET_ALL)
            return

        task.priority = new_priority
        self.save()
        label = new_priority.capitalize()
        print(Fore.GREEN + f"Updated priority for task #{task.id} to: {label}" + Style.RESET_ALL)


# ---------- Helper functions ----------

def prompt_for_due_date() -> Optional[str]:
    """
    Ask the user for a due date in YYYY-MM-DD format.
    Returns an ISO string or None if left blank.
    """
    while True:
        raw = input("Due date (YYYY-MM-DD, leave blank for none): ").strip()
        if raw == "":
            return None
        try:
            parsed = datetime.strptime(raw, "%Y-%m-%d").date()
            return parsed.isoformat()
        except ValueError:
            print(Fore.RED + "Invalid date format. Use YYYY-MM-DD, e.g. 2026-01-19." + Style.RESET_ALL)


def prompt_for_priority() -> str:
    """
    Ask the user for a priority: low, medium, or high.
    Returns one of: 'low', 'medium', 'high'.
    """
    while True:
        print("Priority: 1) Low  2) Medium  3) High")
        choice = input("Choose priority (1-3, default 2): ").strip()
        if choice == "" or choice == "2":
            return "medium"
        elif choice == "1":
            return "low"
        elif choice == "3":
            return "high"
        else:
            print(Fore.RED + "Invalid choice. Please enter 1, 2, or 3 (or Enter for Medium)." + Style.RESET_ALL)


def prompt_for_priority_edit(current: str) -> Optional[str]:
    """
    Edit priority. Returns:
    - 'low' / 'medium' / 'high' to change
    - None to keep current
    """
    current_label = current.capitalize()
    print(f"Current priority: {current_label}")
    print("New priority: 1) Low  2) Medium  3) High  (Enter to keep current)")
    choice = input("Choose new priority (1-3, or Enter to keep): ").strip()
    if choice == "":
        return None
    elif choice == "1":
        return "low"
    elif choice == "2":
        return "medium"
    elif choice == "3":
        return "high"
    else:
        print(Fore.RED + "Invalid choice. Keeping current priority." + Style.RESET_ALL)
        return None


def main() -> None:
    manager = TaskManager()

    while True:
        print(Fore.CYAN + "\n=== Task Manager ===" + Style.RESET_ALL)
        print("1. List tasks")
        print("2. Add task")
        print("3. Complete task")
        print("4. Delete task")
        print("5. Edit task")
        print("6. Quit")

        choice = input("Choose an option (1-6): ").strip()

        if choice == "1":
            manager.list_tasks()

        elif choice == "2":
            title = input("Task title: ").strip()
            if title:
                due_date_iso = prompt_for_due_date()
                priority = prompt_for_priority()
                manager.add_task(title, due_date_iso, priority)
            else:
                print(Fore.RED + "Title cannot be empty." + Style.RESET_ALL)

        elif choice == "3":
            task_id_str = input("Task id to complete: ").strip()
            if task_id_str.isdigit():
                manager.complete_task(int(task_id_str))
            else:
                print(Fore.RED + "Please enter a valid number." + Style.RESET_ALL)

        elif choice == "4":
            task_id_str = input("Task id to delete: ").strip()
            if task_id_str.isdigit():
                manager.delete_task(int(task_id_str))
            else:
                print(Fore.RED + "Please enter a valid number." + Style.RESET_ALL)

        elif choice == "5":
            task_id_str = input("Task id to edit: ").strip()
            if not task_id_str.isdigit():
                print(Fore.RED + "Please enter a valid number." + Style.RESET_ALL)
                continue

            task_id = int(task_id_str)
            task = manager._find_task(task_id)
            if task is None:
                print(Fore.RED + f"No task found with id {task_id}." + Style.RESET_ALL)
                continue

            # Show current info
            current_priority_label = task.priority.capitalize()
            print(Fore.CYAN + f"\nEditing task #{task.id}: {task.title}" + Style.RESET_ALL)
            print(f"Current due date: {task.due_date or 'None'}")
            print(f"Current priority: {current_priority_label}")
            print("What do you want to edit?")
            print("1. Title")
            print("2. Due date")
            print("3. Priority")
            print("4. Cancel")

            sub = input("Choose an option (1-4): ").strip()
            if sub == "1":
                new_title = input("New title (leave blank to cancel): ").strip()
                if new_title:
                    manager.update_title(task_id, new_title)
                else:
                    print(Fore.YELLOW + "Title unchanged." + Style.RESET_ALL)

            elif sub == "2":
                prompt = (
                    f"New due date (YYYY-MM-DD). "
                    f"Leave blank to keep current, '-' to clear. "
                    f"(Current: {task.due_date or 'None'}): "
                )
                raw = input(prompt).strip()
                if raw == "":
                    print(Fore.YELLOW + "Due date unchanged." + Style.RESET_ALL)
                elif raw == "-":
                    manager.update_due_date(task_id, None)
                else:
                    try:
                        parsed = datetime.strptime(raw, "%Y-%m-%d").date()
                        manager.update_due_date(task_id, parsed.isoformat())
                    except ValueError:
                        print(Fore.RED + "Invalid date format. Due date unchanged." + Style.RESET_ALL)

            elif sub == "3":
                new_priority = prompt_for_priority_edit(task.priority)
                if new_priority is None:
                    print(Fore.YELLOW + "Priority unchanged." + Style.RESET_ALL)
                else:
                    manager.update_priority(task_id, new_priority)

            elif sub == "4":
                print(Fore.YELLOW + "Edit cancelled." + Style.RESET_ALL)
            else:
                print(Fore.RED + "Invalid choice. Edit cancelled." + Style.RESET_ALL)

        elif choice == "6":
            print(Fore.CYAN + "Goodbye!" + Style.RESET_ALL)
            break

        else:
            print(Fore.RED + "Invalid choice. Please pick 1-6." + Style.RESET_ALL)


if __name__ == "__main__":
    main()
