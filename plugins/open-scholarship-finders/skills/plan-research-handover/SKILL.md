---
name: plan-research-handover
description: "Use when the user is leaving a lab or institution, handing a project over, or wants to know which research files need a backup or a new owner before access ends."
---

# Plan a research handover

Rank up to 25 research files or systems by risk, and list what each one needs before access ends. This works in the conversation and needs no lookup. It moves and copies nothing.

## Ask about each item

Use a number and a type for each item: data, code, notebook, protocol, paper or other. Leave out names, contents and credentials. Then ask, with "unknown" as a fine answer:

- When does access end?
- Does access depend on the institution?
- Is there a backup?
- Is there a named successor?
- May it be copied or exported?
- Does it have a persistent ID or link?

## Work out the plan

1. Count the days from today to the end of access. Use dates in UTC, and say which date you used as today.
2. Set the priority. `urgent`: access ends within 30 days or has ended. `review`: something below is open. `reconfirm`: every answer is good, so check once more before access ends.
3. List the actions for each item:

| Answer | Action |
| --- | --- |
| Export is not allowed, or unknown | Do not copy it. Ask the custodian about permission and policy first |
| Access depends on the institution, or unknown | Check the end date with the custodian |
| No successor, or unknown | Name one, and test that they have authorized access |
| No backup, or unknown | Arrange an authorized backup, and test that it can be restored |
| No persistent ID, or unknown | Record an authorized link or an internal reference |
| Access has ended | Check what access is left |
| Access will end | Plan the handover before that date |

4. Sort by the days left, with unknown dates last. Put "Do not copy" first where it applies.

## Check a public code repository

Only if the user asks, open `https://api.github.com/repos/OWNER/NAME` with your own page reading. This sends the name to GitHub. Report `archived`, `disabled` and `pushed_at` if `private` is false and `full_name` matches. If the page cannot be read, say so and keep the rest of the plan. A public repository is not proof of a backup.

## Report

Give a short table with the item number, days left, priority and actions. Say that it rests only on the user's answers. If they want a file, save it where they choose. Never ask for credentials, transfer files, change access or send messages.

## Language

Answer in the user's language, and switch when they ask. Keep titles, names, numbers, IDs and links as published. Label a translated excerpt. On a right-to-left page, put IDs and links on their own lines. For Arabic, Chinese, English, French, Russian and Spanish, [the language guide](references/six-languages.md) has the name of this task, example requests and short phrases for limits and errors. The examples are not requests from the user.
