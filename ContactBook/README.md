# Contact Book (CLI)

A lightweight command-line contact manager. No external dependencies—standard library only.

## Requirements

- Python 3.9+

## Usage

### Interactive Mode (Recommended)

Run without arguments to start the interactive menu:

```bash
python3 contact_book.py
```

You'll see a numbered menu:
```
========================================
         Contact Book
========================================
1. Add contact
2. List all contacts
3. Search contacts
4. Edit contact
5. Delete contact
6. Count contacts
7. Exit
========================================
```

Simply enter a number (1-7) to perform an action. The interface will guide you through each operation with prompts.

### CLI Mode (for scripting)

You can also use individual commands directly:

```bash
python3 contact_book.py <command> [options]
```

### Commands

**Add a contact**
```bash
python3 contact_book.py add "John Doe" --phone "+1-555-1234" --email john@example.com --notes "Met at conference"
```

**List all contacts**
```bash
python3 contact_book.py list
python3 contact_book.py list --sort created
python3 contact_book.py list --no-ids
```

**Search contacts**
```bash
python3 contact_book.py search "john"
python3 contact_book.py search "@example.com"
```

**Count contacts**
```bash
python3 contact_book.py count
python3 contact_book.py count -q "example"
```

**Edit a contact**
```bash
python3 contact_book.py edit <contact-id> --name "John Smith" --phone "+1-555-5678"
```

**Delete a contact**
```bash
python3 contact_book.py delete <contact-id>
```

### Finding contact IDs

Use `list` or `search` to see contact IDs (short preview shown in leftmost column).

## Data Storage

Contacts are saved to `contacts.json` in the current directory. The file is created automatically on the first `add` operation.

## Error Handling

- Invalid email or phone formats will show an error and exit with code 2.
- Missing contact IDs will show an error and exit with code 3.
- Corrupt JSON files will show an error and exit with code 1.
- Press Ctrl+C in interactive mode to exit gracefully.

## Features

- **Interactive menu**: Easy-to-use numbered menu for all operations
- **CLI commands**: Full command-line interface for scripting and automation
- **Input validation**: Email and phone number format checking
- **Search**: Case-insensitive substring search across all fields
- **Flexible sorting**: Sort by name or creation date
- **Safe deletion**: Confirmation prompt before deleting contacts
- **No dependencies**: Uses only Python standard library
- **Data persistence**: Automatic JSON storage with atomic writes

## Examples

### Interactive Mode Workflow
```bash
# Start the program
python3 contact_book.py

# Choose option 1 to add contacts
# Choose option 2 to view all contacts
# Choose option 3 to search
# Choose option 7 to exit
```

### CLI Mode Examples

```bash
# Start fresh
python3 contact_book.py add "Alice" --email alice@example.com
python3 contact_book.py add "Bob" --phone "555-9876"

# View all
python3 contact_book.py list

# Quick search
python3 contact_book.py search alice

# Check totals
python3 contact_book.py count
```
