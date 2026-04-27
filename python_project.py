import argparse
import csv
import os
import re
import sys
from datetime import datetime

# where we store everything
CSV_FILE = "contacts.csv"
FIELDS = ["id", "name", "email", "phone", "category", "added_date"]

# regex for validating email and phone
email_regex = re.compile(r"^[\w.+\-]+@[\w\-]+\.[a-zA-Z]{2,}$")
phone_regex = re.compile(r"^\+?1?[-.\s]?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}$")

CATEGORIES = ["friend", "family", "work", "other"]


def load_contacts():
    if not os.path.exists(CSV_FILE):
        return []
    with open(CSV_FILE, newline="") as f:
        reader = csv.DictReader(f)
        return list(reader)


def save_contacts(contacts):
    with open(CSV_FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(contacts)


# get the next available id
def get_next_id(contacts):
    if len(contacts) == 0:
        return 1
    ids = [int(c["id"]) for c in contacts]
    return max(ids) + 1


def validate_email(email):
    if not email_regex.match(email):
        print("Error: invalid email address:", email)
        sys.exit(1)


def validate_phone(phone):
    if not phone_regex.match(phone):
        print("Error: invalid phone number:", phone)
        print("Try something like: 555-867-5309 or (555) 867-5309")
        sys.exit(1)


def validate_category(cat):
    if cat not in CATEGORIES:
        print("Error: category must be one of:", ", ".join(CATEGORIES))
        sys.exit(1)


def cmd_add(args):
    validate_email(args.email)
    validate_phone(args.phone)
    validate_category(args.category)

    contacts = load_contacts()

    # make sure email isn't already in there
    for c in contacts:
        if c["email"].lower() == args.email.lower():
            print("Error: that email already exists (ID " + c["id"] + ")")
            sys.exit(1)

    contact = {
        "id": get_next_id(contacts),
        "name": args.name,
        "email": args.email,
        "phone": args.phone,
        "category": args.category,
        "added_date": datetime.today().strftime("%Y-%m-%d")
    }

    contacts.append(contact)
    save_contacts(contacts)
    print("Added:", args.name)


def cmd_list(args):
    contacts = load_contacts()

    # filter by category if provided
    if args.category:
        validate_category(args.category)
        contacts = [c for c in contacts if c["category"] == args.category]

    # search by name or email
    if args.search:
        results = []
        for c in contacts:
            if args.search.lower() in c["name"].lower() or args.search.lower() in c["email"].lower():
                results.append(c)
        contacts = results

    if len(contacts) == 0:
        print("No contacts found.")
        return

    print(f"\n{'ID':<5} {'Name':<20} {'Email':<28} {'Phone':<15} {'Category':<10} Added")
    print("-" * 85)
    for c in contacts:
        print(f"{c['id']:<5} {c['name']:<20} {c['email']:<28} {c['phone']:<15} {c['category']:<10} {c['added_date']}")

    print(f"\n{len(contacts)} contact(s)")


def cmd_update(args):
    contacts = load_contacts()

    # find the contact with the given id
    found = None
    for c in contacts:
        if c["id"] == str(args.id):
            found = c
            break

    if found == None:
        print("Error: no contact with ID", args.id)
        sys.exit(1)

    if args.name:
        found["name"] = args.name
    if args.email:
        validate_email(args.email)
        found["email"] = args.email
    if args.phone:
        validate_phone(args.phone)
        found["phone"] = args.phone
    if args.category:
        validate_category(args.category)
        found["category"] = args.category

    save_contacts(contacts)
    print("Updated contact", args.id)


def cmd_delete(args):
    contacts = load_contacts()
    new_contacts = []

    deleted = False
    for c in contacts:
        if c["id"] == str(args.id):
            deleted = True
        else:
            new_contacts.append(c)

    if not deleted:
        print("Error: no contact with ID", args.id)
        sys.exit(1)

    save_contacts(new_contacts)
    print("Deleted contact", args.id)


def cmd_export(args):
    contacts = load_contacts()

    if args.category:
        validate_category(args.category)
        contacts = [c for c in contacts if c["category"] == args.category]

    # default filename if not given
    if args.output:
        filename = args.output
    else:
        filename = "export_" + datetime.today().strftime("%Y%m%d") + ".csv"

    with open(filename, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(contacts)

    print(f"Exported {len(contacts)} contacts to {filename}")


def cmd_import(args):
    if not os.path.exists(args.file):
        print("Error: file not found:", args.file)
        sys.exit(1)

    with open(args.file, newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        headers = reader.fieldnames

    # check that the file has the right columns
    needed = ["name", "email", "phone", "category"]
    for col in needed:
        if col not in headers:
            print("Error: missing column:", col)
            sys.exit(1)

    contacts = load_contacts()
    existing_emails = [c["email"].lower() for c in contacts]

    added = 0
    skipped = 0

    for row in rows:
        email = row["email"].strip()
        phone = row["phone"].strip()
        name = row["name"].strip()

        if not email_regex.match(email):
            print("Skipping", name, "- bad email")
            skipped += 1
            continue

        if not phone_regex.match(phone):
            print("Skipping", name, "- bad phone")
            skipped += 1
            continue

        if email.lower() in existing_emails:
            print("Skipping", name, "- duplicate email")
            skipped += 1
            continue

        cat = row["category"].strip().lower()
        if cat not in CATEGORIES:
            cat = "other"

        contacts.append({
            "id": get_next_id(contacts),
            "name": name,
            "email": email,
            "phone": phone,
            "category": cat,
            "added_date": datetime.today().strftime("%Y-%m-%d")
        })
        existing_emails.append(email.lower())
        added += 1

    save_contacts(contacts)
    print(f"Done! Added {added}, skipped {skipped}")


def main():
    parser = argparse.ArgumentParser(
        prog="contacts.py",
        description="A simple contact manager that saves to a CSV file",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""examples:
  python contacts.py add "John Doe" john@email.com 555-867-5309 --category friend
  python contacts.py list
  python contacts.py list --category work
  python contacts.py list --search john
  python contacts.py update 1 --email newemail@email.com
  python contacts.py delete 2
  python contacts.py import sample_contacts.csv
  python contacts.py export --output mycontacts.csv"""
    )

    subparsers = parser.add_subparsers(dest="command")
    subparsers.required = True

    # add command
    add_parser = subparsers.add_parser("add", help="add a new contact")
    add_parser.add_argument("name", help="contact's full name")
    add_parser.add_argument("email", help="email address")
    add_parser.add_argument("phone", help="phone number")
    add_parser.add_argument("--category", default="other", choices=CATEGORIES, help="category (default: other)")

    # list command
    list_parser = subparsers.add_parser("list", help="list all contacts")
    list_parser.add_argument("--category", choices=CATEGORIES, help="filter by category")
    list_parser.add_argument("--search", help="search by name or email")

    # update command
    update_parser = subparsers.add_parser("update", help="update a contact")
    update_parser.add_argument("id", type=int, help="contact ID")
    update_parser.add_argument("--name", help="new name")
    update_parser.add_argument("--email", help="new email")
    update_parser.add_argument("--phone", help="new phone")
    update_parser.add_argument("--category", choices=CATEGORIES, help="new category")

    # delete command
    delete_parser = subparsers.add_parser("delete", help="delete a contact")
    delete_parser.add_argument("id", type=int, help="contact ID")

    # export command
    export_parser = subparsers.add_parser("export", help="export contacts to csv")
    export_parser.add_argument("--category", choices=CATEGORIES, help="only export this category")
    export_parser.add_argument("--output", help="output file name")

    # import command
    import_parser = subparsers.add_parser("import", help="import contacts from a csv file")
    import_parser.add_argument("file", help="csv file to import from")

    args = parser.parse_args()

    if args.command == "add":
        cmd_add(args)
    elif args.command == "list":
        cmd_list(args)
    elif args.command == "update":
        cmd_update(args)
    elif args.command == "delete":
        cmd_delete(args)
    elif args.command == "export":
        cmd_export(args)
    elif args.command == "import":
        cmd_import(args)


main()