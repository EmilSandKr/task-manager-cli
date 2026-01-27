import json
from dataclasses import asdict, dataclass
from datetime import date, datetime
from pathlib import Path
from typing import List, Optional

DATA_FILE = Path("tasks.json")


@dataclass
class Task:
    id: int
    title: str
    is_done: bool = False
    # Stored as ISO string "YYYY-MM-DD" or None
    due_date: Optional[str] = None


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
            # Existing JSON without due_date will still work
            self.tasks = [Task(**item) for item in data.get("tasks", [])]
            max_id = max((t.id for t in self.tasks), default=0)
            self._next_id = max_id + 1
        except Exception as e:
            print(f"Warning: could not load {DATA_FILE}. Starting fresh. ({e})")

    def save(self) -> None:
        data = {"tasks": [asdict(t) for t in self.tasks]}
        DATA_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")

    # ---------- App actions ----------
    def add_task(self, title: str, due_date_iso: Optional[str]) -> None:
        task = Task(id=self._next_id, title=title, due_date=due_date_iso)
        self.tasks.append(task)
        self._next_id += 1
        self.save()
        if due_date_iso:
            print(f"Added task #{task.id}: {task.title} (due {due_date_iso})")
        else:
            print(f"Added task #{task.id}: {task.title}")

    def list_tasks(self) -> None:
        if not self.tasks:
            print("No tasks yet.")
            return

        today = date.today()
        print("\nYour tasks:")
        for task in self.tasks:
            status = "[x]" if task.is_done else "[ ]"
            line = f"{status} {task.id}: {task.title}"

            if task.due_date:
                try:
                    due = datetime.strptime(task.due_date, "%Y-%m-%d").date()
                    overdue = (not task.is_done) and due < today
                    line += f" (due {task.due_date}"
                    if overdue:
                        line += " - OVERDUE"
                    line += ")"
                except ValueError:
                    # If the stored date is invalid for some reason
                    line += f" (due {task.due_date})"

            print(line)
        print()

    def complete_task(self, task_id: int) -> None:
        for task in self.tasks:
            if task.id == task_id:
                task.is_done = True
                self.save()
                print(f"Marked task #{task.id} as done.")
                return
        print(f"No task found with id {task_id}.")

    def delete_task(self, task_id: int) -> None:
        for i, task in enumerate(self.tasks):
            if task.id == task_id:
                del self.tasks[i]
                self.save()
                print(f"Deleted task #{task.id}.")
                return
        print(f"No task found with id {task_id}.")

    def edit_task(self, task_id: int, new_title: str) -> None:
        """For now we only edit the title; due dates can be edited later."""
        for task in self.tasks:
            if task.id == task_id:
                task.title = new_title
                self.save()
                print(f"Updated task #{task.id} to: {new_title}")
                return
        print(f"No task found with id {task_id}.")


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
            print("Invalid date format. Please use YYYY-MM-DD, e.g. 2026-01-19.")


def main() -> None:
    manager = TaskManager()

    while True:
        print("\n=== Task Manager ===")
        print("1. List tasks")
        print("2. Add task")
        print("3. Complete task")
        print("4. Delete task")
        print("5. Edit task title")
        print("6. Quit")

        choice = input("Choose an option (1-6): ").strip()

        if choice == "1":
            manager.list_tasks()
        elif choice == "2":
            title = input("Task title: ").strip()
            if title:
                due_date_iso = prompt_for_due_date()
                manager.add_task(title, due_date_iso)
            else:
                print("Title cannot be empty.")
        elif choice == "3":
            task_id_str = input("Task id to complete: ").strip()
            if task_id_str.isdigit():
                manager.complete_task(int(task_id_str))
            else:
                print("Please enter a valid number.")
        elif choice == "4":
            task_id_str = input("Task id to delete: ").strip()
            if task_id_str.isdigit():
                manager.delete_task(int(task_id_str))
            else:
                print("Please enter a valid number.")
        elif choice == "5":
            task_id_str = input("Task id to edit: ").strip()
            if task_id_str.isdigit():
                new_title = input("New title: ").strip()
                if new_title:
                    manager.edit_task(int(task_id_str), new_title)
                else:
                    print("Title cannot be empty.")
            else:
                print("Please enter a valid number.")
        elif choice == "6":
            print("Goodbye!")
            break
        else:
            print("Invalid choice. Please pick 1-6.")


if __name__ == "__main__":
    main()
