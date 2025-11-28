from __future__ import annotations
import json
import sys
from dataclasses import dataclass, asdict, field
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Dict
import uuid
import re
import webbrowser

try:
    from colorama import init as colorama_init, Fore, Style
    colorama_init(autoreset=True)
except Exception:
    class _Dummy:
        RESET_ALL = ""
    class _Fore:
        RED = GREEN = YELLOW = CYAN = MAGENTA = BLUE = ""
        RESET = ""
    class _Style:
        BRIGHT = NORMAL = ""
        RESET_ALL = ""
    Fore, Style = _Fore(), _Style()

SCRIPT_DIR = Path(__file__).parent
DB_PATH = SCRIPT_DIR / "contacts.json"

ALLOWED_TAGS = {"personal", "work", "other"}

@dataclass
class Contact:
    id: str
    name: str
    phone: str = ""
    email: str = ""
    notes: str = ""
    created_at: str = ""
    favorite: bool = False
    tags: List[str] = field(default_factory=list)
    linkedin: str = ""
    birthday: str = ""  # YYYY-MM-DD

    @staticmethod
    def new(
        name: str,
        phone: str = "",
        email: str = "",
        notes: str = "",
        contact_id: str = "",
        favorite: bool = False,
        tags: Optional[List[str]] = None,
        linkedin: str = "",
        birthday: str = "",
    ) -> "Contact":
        return Contact(
            id=contact_id or str(uuid.uuid4()),
            name=normalize_name(name),
            phone=phone.strip(),
            email=email.strip().lower(),
            notes=notes.strip(),
            created_at=datetime.now(timezone.utc).isoformat(timespec="seconds") + "Z",
            favorite=favorite,
            tags=normalize_tags(tags or []),
            linkedin=linkedin.strip(),
            birthday=birthday.strip(),
        )

    @staticmethod
    def from_dict(d: Dict) -> "Contact":
        return Contact(
            id=d.get("id", str(uuid.uuid4())),
            name=normalize_name(d.get("name", "")),
            phone=d.get("phone", "").strip(),
            email=d.get("email", "").strip().lower(),
            notes=d.get("notes", "").strip(),
            created_at=d.get("created_at", datetime.now(timezone.utc).isoformat(timespec="seconds") + "Z"),
            favorite=bool(d.get("favorite", False)),
            tags=normalize_tags(d.get("tags", []) if isinstance(d.get("tags", []), list) else []),
            linkedin=d.get("linkedin", "").strip(),
            birthday=d.get("birthday", "").strip(),
        )

    def to_dict(self) -> Dict:
        return asdict(self)
    
    


def load_db(db_path: Path = DB_PATH) -> List[Contact]:
    if not db_path.exists():
        save_db([], db_path=db_path)
        return []
    try:
        with db_path.open("r", encoding="utf-8") as f:
            raw = json.load(f)
        if not isinstance(raw, list):
            raise json.JSONDecodeError("Root is not a list", doc=str(raw), pos=0)
        return [Contact.from_dict(item) for item in raw]
    except json.JSONDecodeError:
        print(f"{Fore.RED}{Style.BRIGHT}ERROR:{Style.RESET_ALL} '{db_path}' is corrupt or not valid JSON.", file=sys.stderr)
        print(f"{Fore.YELLOW}Attempting to back up and start fresh...{Style.RESET_ALL}", file=sys.stderr)
        backup = db_path.with_suffix(".json.bak")
        try:
            db_path.replace(backup)
            save_db([], db_path=db_path)
            return []
        except Exception as e:
            print(f"{Fore.RED}Backup/Reset failed: {e}{Style.RESET_ALL}", file=sys.stderr)
            sys.exit(1)


def save_db(contacts: List[Contact], db_path: Path = DB_PATH) -> None:
    tmp = db_path.with_suffix(".json.tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump([c.to_dict() for c in contacts], f, indent=2, ensure_ascii=False)
    tmp.replace(db_path)

def normalize_name(name: str) -> str:
    return " ".join(part.capitalize() for part in name.strip().split())


def normalize_tags(tags: List[str]) -> List[str]:
    norm = []
    for t in tags:
        if not t:
            continue
        t = t.strip().lower()
        if t in ALLOWED_TAGS and t not in norm:
            norm.append(t)
    return norm


def get_next_id(contacts: List[Contact]) -> str:
    if not contacts:
        return "1"
    numeric_ids = []
    for c in contacts:
        try:
            numeric_ids.append(int(c.id))
        except ValueError:
            pass
    if not numeric_ids:
        return "1"
    return str(max(numeric_ids) + 1)


def find_by_id(contacts: List[Contact], cid: str) -> Optional[Contact]:
    for c in contacts:
        if c.id == cid:
            return c
    return None


def search_contacts(contacts: List[Contact], query: str) -> List[Contact]:
    q = query.strip().lower()
    def match(c: Contact) -> bool:
        fields = [
            c.name,
            c.phone,
            c.email,
            c.notes,
            ",".join(c.tags),
            c.linkedin,
            c.birthday,
        ]
        hay = " | ".join(fields).lower()
        return q in hay
    return [c for c in contacts if match(c)]


def validate_email(email: str) -> bool:
    if not email:
        return True
    return re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email) is not None


def validate_phone(phone: str) -> bool:
    if not phone:
        return True
    return re.match(r"^[\d\s+\-()]{5,14}$", phone) is not None


def validate_linkedin(url: str) -> bool:
    if not url:
        return True
    url = url.strip().lower()
    return (url.startswith("http://") or url.startswith("https://")) and ("linkedin.com" in url)


def validate_birthday(date_str: str) -> bool:
    if not date_str:
        return True
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def print_contacts(rows: List[Contact], *, show_ids: bool = True) -> None:
    if not rows:
        print(f"{Fore.YELLOW}(no contacts){Style.RESET_ALL}")
        return

    def cap(n: int, mx: int) -> int:
        return min(n, mx)

    name_w = max(len("Name"), *(len(c.name) + 2 for c in rows))  
    phone_w = max(len("Phone"), *(len(c.phone) for c in rows))
    email_w = max(len("Email"), *(len(c.email) for c in rows))
    tags_w = max(len("Tags"), *(len(",".join(c.tags)) for c in rows))
    id_w = max(len("ID"), *(len(c.id) for c in rows)) if show_ids else 0
    bd_w = max(len("Birthday"), *(len(c.birthday) for c in rows))
    li_w = max(len("LinkedIn"), *(len(c.linkedin) for c in rows))

    name_w = cap(name_w, 28)
    phone_w = cap(phone_w, 18)
    email_w = cap(email_w, 28)
    tags_w  = cap(tags_w, 14)
    bd_w    = cap(bd_w, 10)
    li_w    = cap(li_w, 28)

    header = []
    if show_ids:
        header.append("ID")
    header += ["Name", "Phone", "Email", "Birthday", "Tags", "LinkedIn"]

    print(f"{Style.BRIGHT}{Fore.CYAN}" + " | ".join(header) + f"{Style.RESET_ALL}")
    print("-" * (sum(len(h) for h in header) + 3 * (len(header) - 1)))

    for c in rows:
        cols = []
        if show_ids:
            cols.append(c.id.ljust(id_w))
        star = "★ " if c.favorite else "  "
        name_display = (star + c.name)
        def trunc(s: str, w: int) -> str:
            return s if len(s) <= w else s[: max(0, w - 1)] + "…"

        cols += [
            trunc(name_display, name_w).ljust(name_w),
            trunc(c.phone, phone_w).ljust(phone_w),
            trunc(c.email, email_w).ljust(email_w),
            trunc(c.birthday or "-", bd_w).ljust(bd_w),
            trunc(",".join(c.tags) or "-", tags_w).ljust(tags_w),
            trunc(c.linkedin or "-", li_w).ljust(li_w),
        ]
        print(" | ".join(cols))


def show_menu() -> None:
    print("\n" + "=" * 50)
    print(f"{Style.BRIGHT}{Fore.MAGENTA}Contact Book{Style.RESET_ALL}".center(50))
    print("=" * 50)
    print("1. Add contact")
    print("2. List all contacts")
    print("3. List favorite contacts")
    print("4. Search contacts")
    print("5. Edit contact")
    print("6. Delete contact")
    print("7. Count contacts")
    print("8. Open LinkedIn profile")
    print("9. Show upcoming birthdays")
    print("10. Exit")
    print("=" * 50)


def pause() -> None:
    input(f"\n{Fore.BLUE}Press Enter to continue...{Style.RESET_ALL}")


def _prompt_tags(existing: Optional[List[str]] = None) -> List[str]:
    print(f"\nAllowed tags: {', '.join(sorted(ALLOWED_TAGS))}")
    raw = input("Tags (comma-separated, optional): ").strip()
    if not raw:
        return normalize_tags(existing or [])
    tags = [t.strip() for t in raw.split(",")]
    validated = normalize_tags(tags)
    invalid = [t for t in tags if t.strip().lower() not in ALLOWED_TAGS]
    if invalid:
        print(f"{Fore.YELLOW}Ignored invalid tags: {', '.join(invalid)}{Style.RESET_ALL}")
    return validated


def interactive_add() -> None:
    print(f"\n{Style.BRIGHT}=== Add New Contact ==={Style.RESET_ALL}")
    name = input("Name: ").strip()
    if not name:
        print(f"{Fore.RED}ERROR: Name is required.{Style.RESET_ALL}")
        return

    phone = input("Phone: ").strip()
    if not phone:
        print(f"{Fore.RED}ERROR: Phone number is required.{Style.RESET_ALL}")
        return
    elif not validate_phone(phone):
        print(f"{Fore.RED}ERROR: Invalid phone format.{Style.RESET_ALL}")
        return

    email = input("Email (optional): ").strip().lower()
    if email and not validate_email(email):
        print(f"{Fore.RED}ERROR: Invalid email format.{Style.RESET_ALL}")
        return

    birthday = input("Birthday (YYYY-MM-DD, optional): ").strip()
    if birthday and not validate_birthday(birthday):
        print(f"{Fore.RED}ERROR: Invalid birthday format. Use YYYY-MM-DD.{Style.RESET_ALL}")
        return

    linkedin = input("LinkedIn URL (optional): ").strip()
    if linkedin and not validate_linkedin(linkedin):
        print(f"{Fore.RED}ERROR: Invalid LinkedIn URL (must include linkedin.com).{Style.RESET_ALL}")
        return

    notes = input("Notes (optional): ").strip()
    tags = _prompt_tags()
    favorite_input = input("Mark as favorite? (y/n) [default: n]: ").strip().lower()
    favorite = favorite_input == "y"

    contacts = load_db()
    next_id = get_next_id(contacts)
    c = Contact.new(
        name=name,
        phone=phone,
        email=email,
        notes=notes,
        contact_id=next_id,
        favorite=favorite,
        tags=tags,
        linkedin=linkedin,
        birthday=birthday,
    )
    contacts.append(c)
    contacts = sorted(contacts, key=lambda cc: cc.name.lower())
    save_db(contacts)

    fav_marker = f"{Fore.YELLOW}★ {Style.RESET_ALL}" if c.favorite else ""
    print(f"\n{Fore.GREEN}✓ Added:{Style.RESET_ALL} {fav_marker}{Style.BRIGHT}{c.name}{Style.RESET_ALL} (id={c.id})")


def _sorted_rows(contacts: List[Contact], *, sort_key: str = "name") -> List[Contact]:
    if sort_key == "created":
        key_fn = lambda c: c.created_at
    else:
        key_fn = lambda c: c.name.lower()
    return sorted(contacts, key=lambda c: (not c.favorite, key_fn(c)))


def interactive_list(*, favorites_only: bool = False) -> None:
    title = "Favorite Contacts" if favorites_only else "All Contacts"
    print(f"\n{Style.BRIGHT}=== {title} ==={Style.RESET_ALL}")
    contacts = load_db()
    if favorites_only:
        contacts = [c for c in contacts if c.favorite]

    if not contacts:
        print(f"{Fore.YELLOW}(no contacts){Style.RESET_ALL}")
        return

    sort_choice = input("Sort by: (1) Name (2) Created [default: 1]: ").strip()
    sort_key = "created" if sort_choice == "2" else "name"

    show_ids_input = input("Show IDs? (y/n) [default: y]: ").strip().lower()
    show_ids = show_ids_input != "n"

    rows = _sorted_rows(contacts, sort_key=sort_key)
    print()
    print_contacts(rows, show_ids=show_ids)


def interactive_search() -> None:
    print(f"\n{Style.BRIGHT}=== Search Contacts ==={Style.RESET_ALL}")
    query = input("Search query: ").strip()
    if not query:
        print(f"{Fore.RED}ERROR: Query cannot be empty.{Style.RESET_ALL}")
        return

    contacts = load_db()
    rows = search_contacts(contacts, query)
    print()
    print_contacts(rows, show_ids=True)


def interactive_edit() -> None:
    print(f"\n{Style.BRIGHT}=== Edit Contact ==={Style.RESET_ALL}")
    cid = input("Contact ID (tip: use 'List' to see IDs): ").strip()
    if not cid:
        print(f"{Fore.RED}ERROR: Contact ID is required.{Style.RESET_ALL}")
        return

    contacts = load_db()
    c = find_by_id(contacts, cid)
    if c is None:
        print(f"{Fore.RED}ERROR: Contact not found.{Style.RESET_ALL}")
        return

    fav_indicator = f"{Fore.YELLOW}★ {Style.RESET_ALL}" if c.favorite else ""
    print(f"\nCurrent: {fav_indicator}{Style.BRIGHT}{c.name}{Style.RESET_ALL}")
    print(f"  Phone: {c.phone or '-'}")
    print(f"  Email: {c.email or '-'}")
    print(f"  Birthday: {c.birthday or '-'}")
    print(f"  LinkedIn: {c.linkedin or '-'}")
    print(f"  Tags: {', '.join(c.tags) or '-'}")
    print(f"  Notes: {c.notes or '-'}")
    print(f"  Favorite: {'Yes' if c.favorite else 'No'}\n")

    name = input("New name (leave blank to keep current): ").strip()
    if name:
        c.name = normalize_name(name)

    phone = input("New phone (leave blank to keep current): ").strip()
    if phone:
        if not validate_phone(phone):
            print(f"{Fore.RED}ERROR: Invalid phone format.{Style.RESET_ALL}")
            return
        c.phone = phone

    email = input("New email (leave blank to keep current): ").strip().lower()
    if email:
        if not validate_email(email):
            print(f"{Fore.RED}ERROR: Invalid email format.{Style.RESET_ALL}")
            return
        c.email = email

    birthday = input("New birthday YYYY-MM-DD (blank to keep): ").strip()
    if birthday:
        if not validate_birthday(birthday):
            print(f"{Fore.RED}ERROR: Invalid birthday format. Use YYYY-MM-DD.{Style.RESET_ALL}")
            return
        c.birthday = birthday

    linkedin = input("New LinkedIn URL (blank to keep): ").strip()
    if linkedin:
        if not validate_linkedin(linkedin):
            print(f"{Fore.RED}ERROR: Invalid LinkedIn URL (must include linkedin.com).{Style.RESET_ALL}")
            return
        c.linkedin = linkedin

    notes = input("New notes (leave blank to keep current): ").strip()
    if notes:
        c.notes = notes

    tag_change = input("Change tags? (y/n) [default: n]: ").strip().lower()
    if tag_change == "y":
        c.tags = _prompt_tags(existing=c.tags)

    favorite_input = input(f"Toggle favorite? Current: {'Yes' if c.favorite else 'No'} (y/n) [default: n]: ").strip().lower()
    if favorite_input == "y":
        c.favorite = not c.favorite

    contacts = sorted(contacts, key=lambda cc: cc.name.lower())
    save_db(contacts)
    fav_marker = f"{Fore.YELLOW}★ {Style.RESET_ALL}" if c.favorite else ""
    print(f"\n{Fore.GREEN}✓ Updated:{Style.RESET_ALL} {fav_marker}{Style.BRIGHT}{c.name}{Style.RESET_ALL}")


def interactive_delete() -> None:
    print(f"\n{Style.BRIGHT}=== Delete Contact ==={Style.RESET_ALL}")
    cid = input("Contact ID: ").strip()
    if not cid:
        print(f"{Fore.RED}ERROR: Contact ID is required.{Style.RESET_ALL}")
        return

    contacts = load_db()
    c = find_by_id(contacts, cid)
    if c is None:
        print(f"{Fore.RED}ERROR: Contact not found.{Style.RESET_ALL}")
        return

    print(f"\nContact: {Style.BRIGHT}{c.name}{Style.RESET_ALL}")
    print(f"  Phone: {c.phone or '-'}")
    print(f"  Email: {c.email or '-'}")
    confirm = input(f"\n{Fore.RED}Are you sure? (y/n): {Style.RESET_ALL}").strip().lower()
    if confirm != "y":
        print(f"{Fore.YELLOW}Cancelled.{Style.RESET_ALL}")
        return

    contacts = [x for x in contacts if x.id != cid]
    save_db(contacts)
    print(f"\n{Fore.GREEN}✓ Deleted:{Style.RESET_ALL} {Style.BRIGHT}{c.name}{Style.RESET_ALL}")


def interactive_count() -> None:
    print(f"\n{Style.BRIGHT}=== Count Contacts ==={Style.RESET_ALL}")
    print("Tip: Enter a search filter to count only matching contacts.")
    query = input("Filter query (leave blank for total): ").strip()

    contacts = load_db()
    if query:
        rows = search_contacts(contacts, query)
        print(f"\nMatches: {Style.BRIGHT}{len(rows)}{Style.RESET_ALL}")
    else:
        print(f"\nTotal contacts: {Style.BRIGHT}{len(contacts)}{Style.RESET_ALL}")


def interactive_menu() -> None:
    try:
        while True:
            show_menu()
            choice = input("\nChoose an option (1-10): ").strip()

            if choice == "1":
                interactive_add()
                pause()
            elif choice == "2":
                interactive_list(favorites_only=False)
                pause()
            elif choice == "3":
                interactive_list(favorites_only=True)
                pause()
            elif choice == "4":
                interactive_search()
                pause()
            elif choice == "5":
                interactive_edit()
                pause()
            elif choice == "6":
                interactive_delete()
                pause()
            elif choice == "7":
                interactive_count()
                pause()
            elif choice == "8":
                interactive_open_linkedin()
                pause()
            elif choice == "9": 
                interactive_upcoming_birthdays()
                pause()
            elif choice == "10":
                print(f"\n{Fore.CYAN}Goodbye!{Style.RESET_ALL}")
                break

            else:
                print(f"{Fore.RED}Invalid choice. Please enter 1-8.{Style.RESET_ALL}")
    except (KeyboardInterrupt, EOFError):
        print(f"\n\n{Fore.CYAN}Goodbye!{Style.RESET_ALL}")

def interactive_open_linkedin() -> None:
    print(f"\n{Style.BRIGHT}=== Open LinkedIn Profile ==={Style.RESET_ALL}")
    cid = input("Enter Contact ID or name: ").strip()
    if not cid:
        print(f"{Fore.RED}ERROR: ID or name is required.{Style.RESET_ALL}")
        return

    contacts = load_db()
    contact = find_by_id(contacts, cid)
    if not contact:
        matches = [c for c in contacts if cid.lower() in c.name.lower()]
        if not matches:
            print(f"{Fore.RED}No contact found matching '{cid}'.{Style.RESET_ALL}")
            return
        elif len(matches) > 1:
            print(f"{Fore.YELLOW}Multiple matches found:{Style.RESET_ALL}")
            for i, m in enumerate(matches, start=1):
                print(f"{i}. {m.name} (id={m.id})")
            choice = input("Select number: ").strip()
            if not choice.isdigit() or not (1 <= int(choice) <= len(matches)):
                print(f"{Fore.RED}Invalid selection.{Style.RESET_ALL}")
                return
            contact = matches[int(choice) - 1]
        else:
            contact = matches[0]

    if not contact.linkedin:
        print(f"{Fore.YELLOW}{contact.name} has no LinkedIn URL saved.{Style.RESET_ALL}")
        return

    print(f"{Fore.CYAN}Opening LinkedIn for {Style.BRIGHT}{contact.name}{Style.RESET_ALL}...")
    webbrowser.open(contact.linkedin)

def interactive_upcoming_birthdays() -> None:
    print(f"\n{Style.BRIGHT}=== Upcoming Birthdays ==={Style.RESET_ALL}")
    days_input = input("Show birthdays in the next how many days? [default: 30]: ").strip()
    
    try:
        days = int(days_input) if days_input else 30
        if days < 1:
            print(f"{Fore.RED}ERROR: Days must be positive.{Style.RESET_ALL}")
            return
    except ValueError:
        print(f"{Fore.RED}ERROR: Invalid number.{Style.RESET_ALL}")
        return
    
    contacts = load_db()
    contacts_with_bday = [c for c in contacts if c.birthday]
    
    if not contacts_with_bday:
        print(f"{Fore.YELLOW}No contacts have birthdays saved.{Style.RESET_ALL}")
        return
    
    from datetime import date
    today = date.today()
    upcoming = []
    
    for c in contacts_with_bday:
        try:
            bday = datetime.strptime(c.birthday, "%Y-%m-%d").date()
            this_year_bday = bday.replace(year=today.year)
            
            if this_year_bday < today:
                this_year_bday = bday.replace(year=today.year + 1)
            
            days_until = (this_year_bday - today).days
            
            if 0 <= days_until <= days:
                age = today.year - bday.year
                if this_year_bday.year > today.year:
                    age += 1
                upcoming.append((c, days_until, age))
        except ValueError:
            continue
    
    if not upcoming:
        print(f"{Fore.YELLOW}No upcoming birthdays in the next {days} days.{Style.RESET_ALL}")
        return
    
    
    upcoming.sort(key=lambda x: x[1])
    
    print(f"\n{Style.BRIGHT}Found {len(upcoming)} upcoming birthday(s):{Style.RESET_ALL}\n")
    
    for c, days_until, age in upcoming:
        bday_date = datetime.strptime(c.birthday, "%Y-%m-%d").date()
        this_year_bday = bday_date.replace(year=today.year)
        if this_year_bday < today:
            this_year_bday = bday_date.replace(year=today.year + 1)
        
        fav_marker = f"{Fore.YELLOW}* {Style.RESET_ALL}" if c.favorite else ""
        
        if days_until == 0:
            day_str = f"{Fore.GREEN}{Style.BRIGHT}TODAY!{Style.RESET_ALL}"
        elif days_until == 1:
            day_str = f"{Fore.CYAN}Tomorrow{Style.RESET_ALL}"
        else:
            day_str = f"in {days_until} days"
        
        print(f"{fav_marker}{Style.BRIGHT}{c.name}{Style.RESET_ALL}")
        print(f"  Birthday: {this_year_bday.strftime('%B %d')} ({day_str})")
        print(f"  Turning: {age} years old")
        if c.phone:
            print(f"  Phone: {c.phone}")
        if c.email:
            print(f"  Email: {c.email}")
        print()

def main() -> int:
    interactive_menu()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())