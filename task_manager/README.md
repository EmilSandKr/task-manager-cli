# 📝 Task Manager CLI  
A simple, clean, and fully featured **Command-Line Task Manager** written in Python.  
Supports due dates, priorities, colored output, and persistent storage.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Status](https://img.shields.io/badge/Status-Active-success)
![License](https://img.shields.io/badge/License-MIT-purple)
![Platform](https://img.shields.io/badge/Platform-Windows-green)

This project was built as a practical portfolio piece to demonstrate:

- Python fundamentals  
- File handling & persistence  
- Dataclasses  
- Clean code structure  
- CLI user experience  
- Color formatting  
- Version control workflow (Git + GitHub)

---

## 🚀 Features

### ✔ Add tasks with:
- Title  
- Optional due date (YYYY-MM-DD)  
- Priority (Low / Medium / High)

### ✔ View tasks:
- Automatically sorted by priority  
- Colored output using `colorama`  
- Overdue tasks highlighted in red  
- Completed tasks shown in green  

### ✔ Edit existing tasks:
- Change the title  
- Change or remove due date  
- Change priority  
- All through an interactive menu

### ✔ Manage tasks:
- Complete tasks  
- Delete tasks  
- Persistent storage in `tasks.json`

---  

## 🖥 CLI Screenshot


```
Your tasks:
[ ] 1: Complete and commit README file (Priority: High, due 2026-01-27)

=== Task Manager ===

1. List tasks
2. Add task
3. Complete task
4. Delete task
5. Edit task
6. Quit
    Choose an option (1-6): 5

Editing task #1: Complete and commit README file
Current due date: 2026-01-27
Current priority: Medium
What do you want to edit?

1. Title
2. Due date
3. Priority
4- Cancel
    Choose an option (1-4): 3

Current priority: Medium
New priority: 1) Low 2) Medium 3) High (Enter to keep current)
Choose new priority (1-3, or Enter to keep): 3
Updated priority for task #1 to: High
```