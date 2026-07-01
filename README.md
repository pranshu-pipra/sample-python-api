# Sample Order Management API

A simple FastAPI app used as a **test target** for the Kiro AI PR Reviewer.

---

## Setup

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| POST | `/users` | Create user |
| GET | `/users/{id}` | Get user by ID |
| GET | `/users` | List all users |
| POST | `/orders` | Create order |
| GET | `/orders/{id}` | Get order by ID |
| GET | `/orders` | List all orders |

---

## Demo: Create a PR for Kiro to Review

### Step 1 — Push to GitHub

```bash
cd sample-python-api
git init
git add .
git commit -m "Initial commit: Order Management API"
gh repo create your-username/sample-python-api --public --push
```

### Step 2 — Create a "bad" feature branch

```bash
git checkout -b feature/notifications

# Copy the intentionally buggy code into the app
cp examples/bad_pr_example.py app/notifications.py

git add app/notifications.py
git commit -m "[PROJ-101] Add order notification system"
git push -u origin feature/notifications
```

### Step 3 — Open a PR

```bash
gh pr create \
  --title "[PROJ-101] Add order notification system" \
  --body "Adds notification support for order status changes. Linked to PROJ-101."
```

### Step 4 — Review with Kiro

Switch to the `ai-pr-reviewer` project in Kiro IDE:

```bash
# Fetch the PR
./scripts/fetch_pr.sh 1 your-username/sample-python-api

# Ask Kiro: "Review the PR in output/pr_context.md"
# Kiro analyzes and generates output/review_comments.json

# Generate visual report
python3 scripts/generate_report.py

# Post to GitHub
python3 scripts/post_comments.py 1 your-username/sample-python-api
```

---

## What the Bad PR Contains (Intentional Issues)

The file `examples/bad_pr_example.py` has these issues for Kiro to find:

| # | Category | Issue |
|---|----------|-------|
| 1 | 🔒 Security | Hardcoded API key in source code |
| 2 | 🐛 Bug | No null check after `db.get_order()` — crashes if order missing |
| 3 | 🐛 Bug | `get_all_user_notifications` returns None instead of empty list |
| 4 | ⚡ Performance | Database query inside a loop (N+1 pattern) |
| 5 | ⚡ Performance | Filtering orders in Python instead of at DB level |
| 6 | 🚨 Error Handling | HTTP call with no try/except and no timeout |
| 7 | 🧹 Code Quality | Unused import (`json`), magic number retry count |
| 8 | 📋 Requirement Gap | Console print instead of actual email sending |

Kiro should catch all 8 during the review.
