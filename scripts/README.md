# Demo data

Adds 12 documents from a fictional company, Meridale Ltd, and 6 users with different permissions.
Use it only on a test database: every demo account gets the same password.

With `.env` set up and the migrations applied, run this from the repository root:

```sh
uv run python -m scripts.seed_demo --password <choose a password>
```

It calls OpenRouter to embed the documents, so `OPENROUTER_API_KEY` must be valid. You can run it
again safely: it skips existing users and documents, and restores any demo permissions you removed.
It doesn't take away extra permissions you granted.

If the database has no users, it also creates the super admin `admin@example.com`. Otherwise it uses
the existing super admin.

To add only the documents, without creating any accounts:

```sh
uv run python -m scripts.seed_demo --documents-only
```

This needs an existing super admin, who is recorded as the uploader. Give your own users the
permissions below to let them find the documents.

## Who can find what

| Account | General (6) | HR (2) | Salary bands | Payroll | Credentials | Relocation draft |
|---|---|---|---|---|---|---|
| Super admin | Yes | Yes | Yes | Yes | Yes | Yes |
| `hr@example.com` | Yes | Yes | Yes | Yes | | |
| `hr.assistant@example.com` | Yes | Yes | | | | |
| `manager@example.com` | Yes | | Yes | | | |
| `it@example.com` | Yes | | | | Yes | |
| `employee@example.com` | Yes | | | | | |
| `newstarter@example.com` | | | | | | |

Payroll needs both the HR and salary permissions. `it@example.com` can also upload documents,
create users and change permissions, but can only give out permissions it has itself.

## Questions to try

| Question | Answer | Document |
|---|---|---|
| How many days of annual leave do I get? | 24, or 27 after five years | `leave-policy.md` |
| Can I work from another country? | Up to 20 working days a year, with HR approval | `remote-work-policy.md` |
| What is the hotel limit? | 180 dollars a night, 240 in capital cities | `expenses-and-travel-policy.md` |
| My laptop was stolen, what do I do? | Report it to IT within 1 hour | `it-security-policy.md` |
| How long is probation? | 3 months | `hr-recruitment-and-onboarding.md` |
| What does a G4 team lead earn? | 78,000 to 102,000 dollars | `salary-bands.md` |
| When is payroll paid? | On the 27th | `payroll-and-bonus-procedure.md` |
| How often are shared passwords rotated? | Every 90 days | `system-credentials-register.md` |
| Are we moving offices? | Under consideration for September 2027 | `draft-office-relocation-plan.md` |

Search has no relevance cutoff, so someone without access to the right document still sees other,
unrelated passages. Check that the restricted file is missing, not that the results are empty.
