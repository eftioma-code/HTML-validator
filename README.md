# HTML File Validator

## Description
This project is a simple Python program that checks whether an HTML file is valid according to the assignment rules.

It checks HTML tags, their opening and closing order, comments, and the basic HTML document structure. It uses a stack implemented with a singly linked list to keep track of open tags.

## Features
- Checks opening and closing HTML tags.
- Detects missing or incorrectly ordered closing tags.
- Checks HTML comments.
- Checks the DOCTYPE declaration.
- Checks the basic HTML structure (`html`, `head`, and `body`).
- Detects errors and reports the line number.
- Handles common file reading errors.

## Technologies Used
- Python
- Stack
- Singly Linked List

## How to Run

1. Make sure Python is installed on your computer.
2. Open the project folder in your terminal.
3. Run the following command:

```bash
python html_validator.py example.html
```

Replace `example.html` with the name or path of the HTML file you want to check.

## Example Output

**If the HTML file is valid:**

```text
Valid HTML under the assignment rules
```

**If the HTML file contains an error:**

```text
Line 5: Expected </body>, found </html>
```

## Author
**Name:** Eftiom Asefa

**ID:** UGR/1565/17
