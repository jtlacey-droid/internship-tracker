"""Simple terminal interface for the internship tracker."""
from pathlib import Path
from tracker import Tracker, STATUSES


def show_applications(applications):
    if not applications:
        print("\nNo applications found.")
        return
    for app in applications:
        print(f"\n#{app['id']} | {app['company']} - {app['role']}")
        print(f"   {app['location']} | {app['status']} | Applied: {app['applied_on']}")
        if app["follow_up"]:
            print(f"   Follow up: {app['follow_up']}")


def choose_status():
    for number, status in enumerate(STATUSES, 1):
        print(f"{number}. {status}")
    choice = int(input("Choose status: "))
    if choice not in range(1, len(STATUSES) + 1):
        raise ValueError("Choose a number on the list.")
    return STATUSES[choice - 1]


def main():
    tracker = Tracker()
    while True:
        print("""
========================================
           INTERNSHIP TRACKER
========================================
1. Add an application
2. View all applications
3. Search applications
4. Update application status
5. View follow-ups due
6. Reschedule a follow-up
7. View statistics
8. Export to CSV
9. Delete an application
0. Exit
""")
        choice = input("Enter a choice: ").strip()
        try:
            if choice == "1":
                company = input("Company: ")
                role = input("Internship title: ")
                location = input("Location: ")
                applied_on = input("Date applied (YYYY-MM-DD, blank for today): ").strip()
                app_id = tracker.add(company, role, location, applied_on or None)
                print(f"Application #{app_id} added!")
            elif choice == "2":
                show_applications(tracker.list())
            elif choice == "3":
                search = input("Company, role or location (blank for all): ").strip()
                status = choose_status() if input("Filter by status? (y/n): ").lower() == "y" else ""
                show_applications(tracker.list(status, search))
            elif choice == "4":
                show_applications(tracker.list())
                app_id = int(input("Application ID: "))
                print("Updated." if tracker.update_status(app_id, choose_status()) else "Application not found.")
            elif choice == "5":
                show_applications(tracker.due())
            elif choice == "6":
                app_id = int(input("Application ID: "))
                follow_up = input("New follow-up date (YYYY-MM-DD): ").strip()
                print("Rescheduled." if tracker.reschedule(app_id, follow_up) else "No active application found.")
            elif choice == "7":
                stats = tracker.stats()
                print(f"\nTotal applications: {sum(stats.values())}")
                for status, count in stats.items():
                    print(f"{status}: {count}")
                print(f"Follow-ups due: {len(tracker.due())}")
            elif choice == "8":
                destination = Path(__file__).parent / "applications.csv"
                if destination.exists() and input("Replace existing export? (y/n): ").lower() != "y":
                    print("Export cancelled.")
                else:
                    tracker.export_csv(destination)
                    print(f"Saved to {destination}")
            elif choice == "9":
                show_applications(tracker.list())
                app_id = int(input("Application ID: "))
                if input("Permanently delete this application? (y/n): ").lower() == "y":
                    print("Deleted." if tracker.delete(app_id) else "Application not found.")
            elif choice == "0":
                print("Good luck with your internship search!")
                break
            else:
                print("Please choose an option from the menu.")
        except (ValueError, OSError) as error:
            print(f"Could not complete action: {error}")


if __name__ == "__main__":
    main()
