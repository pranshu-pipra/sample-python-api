# Demo Steps (Quick Reference)

## Before the Talk

```bash
# Push sample-python-api to GitHub
cd sample-python-api
git init && git add . && git commit -m "Initial commit"
gh repo create your-username/sample-python-api --public --push

# Create the bad PR
git checkout -b feature/notifications
cp examples/bad_pr_example.py app/notifications.py
git add . && git commit -m "[PROJ-101] Add order notification system"
git push -u origin feature/notifications
gh pr create --title "[PROJ-101] Add order notification system" --body "Adds notifications"
```

## During the Talk (Live Demo)

```bash
# In ai-pr-reviewer folder, show the audience:

# Step 1: "Let me fetch this PR"
./scripts/fetch_pr.sh 1 your-username/sample-python-api

# Step 2: Open Kiro, say:
# "Review the PR in output/pr_context.md using the review prompt in prompts/review_prompt.txt"

# Step 3: After Kiro generates the JSON, run:
python3 scripts/generate_report.py

# Step 4: Open the HTML report in browser (wow moment)
open output/review_report.html    # macOS
xdg-open output/review_report.html  # Linux

# Step 5: Post to GitHub (live!)
python3 scripts/post_comments.py 1 your-username/sample-python-api

# Step 6: Switch to GitHub — show the comment on the PR
```

## Key Points to Say

- "No API keys. Kiro IS the AI."
- "Code never left my machine."
- "The prompt is fully customizable for your team."
- "This took 3 commands and one conversation with Kiro."
