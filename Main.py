import firebase_admin
from firebase_admin import credentials, firestore
from datetime import datetime, timedelta, timezone

cred = credentials.Certificate("Key.json")
firebase_admin.initialize_app(cred)

db = firestore.client()
print("Connected to Firestore!")

def main():
    #Reset tasks when the program is run.
    #Only needs to happen once per run because the program isn't expected to stay running all the time.
    reset_count = reset_expired()
    if reset_count:
        print(f"{reset_count} task(s) were reset after 7 days.")
    #Using a basic command line menu because database is the main focus and its simple and easy
    while True:
        print("\nTask Manager")
        print("\n1. Add task")
        print("2. View tasks")
        print("3. Edit task")
        print("4. Delete task")
        print("5. Mark done")
        print("0. Quit")

        choice = input("\nChoose: ")

        if choice == "1":
            title = input("New task: ").strip()
            if title:
                add_task(title)
                print("Task added!")
            else:
                print("Task can't be empty.")

        elif choice == "2":
            show_tasks()

        elif choice == "3":
            task = pick_task()
            if task:
                new_title = input(f"New title for '{task['title']}': ").strip()
                if new_title:
                    update_title(task["id"], new_title)
                    print("Task updated!")
                else:
                    print("Title can't be empty.")
    
        elif choice == "4":
            task = pick_task()
            if task:
                sure = input(f"Delete '{task['title']}' forever? (y/n): ").strip().lower()
                if sure == "y":
                    delete_task(task["id"])
                    print("Task deleted.")
                else:
                    print("Cancelled.")
    
        elif choice == "5":
            task = pick_task()
            if task:
                set_done(task["id"], not task["done"])
                if task["done"]:
                    print("Marked as not done.")
                else:
                    print("Marked as done!")
        
        elif choice == "0":
            print("Quit")
            break

        else:
            print("Please pick 0-5.")

#Very similar to SQL in which collection basically creates its own table.
def add_task(title):
    _, ref = db.collection("tasks").add({ 
        "title": title,
        "done": False,
        "created_at": firestore.SERVER_TIMESTAMP,
    })
    return ref.id

def get_tasks():
    docs = db.collection("tasks").order_by("created_at").stream()
    return [{"id": doc.id, **doc.to_dict()} for doc in docs]

def show_tasks():
    tasks = get_tasks()
    if not tasks:
        print("No tasks yet.")
        return tasks
    #Enumerate is a nice way to get a number for each task
    for number, task in enumerate(tasks, start=1):
        box = "[x]" if task["done"] else "[ ]"
        added = task["created_at"].astimezone().strftime("%b %d, %Y")
        print(f"{number}. {box} {task['title']}  (added {added})")
    return tasks

def pick_task():
    tasks = show_tasks()
    if not tasks:
        return None
    choice = input("Task number: ")
    if not choice.isdigit() or not 1 <= int(choice) <= len(tasks):
        print("Invalid number.")
        return None
    return tasks[int(choice) - 1]

def update_title(task_id, new_title):
    db.collection("tasks").document(task_id).update({"title": new_title})

def delete_task(task_id):
    db.collection("tasks").document(task_id).delete()

def set_done(task_id, done):
    #Make a done_at field so tasks can reset their done state every week
    db.collection("tasks").document(task_id).update({
        "done": done,
        "done_at": firestore.SERVER_TIMESTAMP if done else None,
    })

#Reset a task if it is done 7 days after it is marked as done
def reset_expired(days=7):
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    reset_count = 0

    for task in get_tasks():
        if not task["done"]:
            continue

        ref = db.collection("tasks").document(task["id"])
        done_at = task.get("done_at")

        if done_at is None:
            ref.update({"done_at": firestore.SERVER_TIMESTAMP})
        elif done_at < cutoff:
            ref.update({"done": False, "done_at": None})
            reset_count += 1

    return reset_count


if __name__ == "__main__":
    main()