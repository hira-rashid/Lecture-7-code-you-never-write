"""
Money Detective
------------------------------------------------
Reads a personal transaction history CSV and reports three things,
as separate sections:

    1. Recurring charges          -- anything billed more than once
    2. Possible forgotten subscriptions -- a stricter subset of #1: charges
       that hit in every single month present in the data, meaning there's
       no month where you skipped paying
    3. Duplicate / repeated payments -- same charge billed twice on the
       same day (likely a billing error, not a subscription)

CSV columns expected (case-insensitive): date, description, amount
    date        e.g. 2025-10-02        (YYYY-MM-DD)
    description e.g. Netflix subscription
    amount      money IN as positive, money OUT as negative, e.g. -499

Usage:
    python money_detective.py transactions.csv
"""

import csv
import sys
from collections import defaultdict
from datetime import datetime

# Change this to your usual next allowance/income amount -- used for the
# projected balance at the end of the report.
NEXT_INCOME = 6000

# Change this if your transactions are in a different currency.
CURRENCY = "Rs"


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------

def load_transactions(path):
    """Reads the CSV into a list of dicts. Header names are matched
    case-insensitively so 'Date' and 'date' both work."""
    transactions = []
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        fieldmap = {name.lower(): name for name in reader.fieldnames}

        for row in reader:
            date_val = row[fieldmap["date"]].strip()
            desc_val = row[fieldmap["description"]].strip()
            amount_val = row[fieldmap["amount"]].strip().replace("+", "")

            transactions.append({
                "date": datetime.strptime(date_val, "%Y-%m-%d"),
                "description": desc_val,
                "amount": float(amount_val),
            })
    return transactions


# ---------------------------------------------------------------------------
# 1. Monthly totals (context for the rest of the report)
# ---------------------------------------------------------------------------

def monthly_totals(transactions):
    """Returns {month: {'in': x, 'out': y, 'net': z}}. Money in and money
    out are kept separate so a busy month doesn't look the same as a
    quiet one just because the numbers happen to cancel out."""
    totals = defaultdict(lambda: {"in": 0.0, "out": 0.0, "net": 0.0})
    for t in transactions:
        key = t["date"].strftime("%Y-%m")
        if t["amount"] >= 0:
            totals[key]["in"] += t["amount"]
        else:
            totals[key]["out"] += t["amount"]
        totals[key]["net"] += t["amount"]
    return totals


# ---------------------------------------------------------------------------
# 2. Recurring charges
# ---------------------------------------------------------------------------

def find_recurring_charges(transactions):
    """A charge is 'recurring' if the same description appears 2+ times
    as a charge (not income) with roughly the same amount each time --
    within 15% of the average, so slightly-different Uber fares still
    count as 'the same charge' rather than being treated as unrelated."""
    groups = defaultdict(list)
    for t in transactions:
        if t["amount"] < 0:  # only spending counts as a "charge"
            groups[t["description"]].append(t)

    recurring = []
    for desc, txns in groups.items():
        if len(txns) < 2:
            continue
        amounts = [abs(t["amount"]) for t in txns]
        avg_amount = sum(amounts) / len(amounts)
        biggest_gap = max(amounts) - min(amounts)
        if biggest_gap <= avg_amount * 0.15:
            months = sorted(set(t["date"].strftime("%Y-%m") for t in txns))
            recurring.append({
                "description": desc,
                "count": len(txns),
                "avg_amount": avg_amount,
                "total": sum(amounts),
                "months": months,
            })
    return recurring


# ---------------------------------------------------------------------------
# 3. Possible forgotten subscriptions
# ---------------------------------------------------------------------------

def find_possible_forgotten_subscriptions(recurring_charges, all_transactions):
    """A stricter subset of recurring charges: ones that hit in EVERY month
    present in the data, not just twice somewhere. That's the hallmark of
    an autopay subscription rather than a habit you sometimes skip."""
    total_months = len(set(t["date"].strftime("%Y-%m") for t in all_transactions))

    flagged = []
    for r in recurring_charges:
        if total_months >= 2 and len(r["months"]) == total_months:
            flagged.append(r)
    return flagged


# ---------------------------------------------------------------------------
# 4. Duplicate / repeated same-day payments
# ---------------------------------------------------------------------------

def find_duplicate_charges(transactions):
    """Flags charges with the same amount + description on the same date --
    a strong signal of an accidental double-charge, not a subscription."""
    seen = defaultdict(list)
    for t in transactions:
        if t["amount"] < 0:
            key = (t["date"].date(), t["description"], round(t["amount"], 2))
            seen[key].append(t)

    duplicates = []
    for key, txns in seen.items():
        if len(txns) > 1:
            duplicates.append({
                "date": key[0],
                "description": key[1],
                "amount": key[2],
                "times_charged": len(txns),
            })
    return duplicates


# ---------------------------------------------------------------------------
# 5. Balance summary + next-income forecast
# ---------------------------------------------------------------------------

def balance_summary(transactions, next_income):
    """Adds up every transaction in the file to get the final balance,
    then adds the next expected income on top to project what's coming."""
    final_balance = sum(t["amount"] for t in transactions)
    projected = final_balance + next_income
    return {
        "final_balance": final_balance,
        "next_income": next_income,
        "projected": projected,
    }


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "transactions.csv"
    transactions = load_transactions(path)

    print("=" * 55)
    print("MONEY DETECTIVE -- REPORT")
    print("=" * 55)

    print("\n--- Monthly Totals ---")
    totals = monthly_totals(transactions)
    for month, t in sorted(totals.items()):
        print(f"{month}:  in {CURRENCY}{t['in']:,.2f}  |  out {CURRENCY}{abs(t['out']):,.2f}  "
              f"|  net {CURRENCY}{t['net']:,.2f}")

    print("\n--- 1. Recurring Charges ---")
    recurring = find_recurring_charges(transactions)
    if recurring:
        for r in sorted(recurring, key=lambda x: x["description"]):
            print(f"{r['description']:<28} x{r['count']:<2} "
                  f"@ ~{CURRENCY}{r['avg_amount']:.2f} each | total: {CURRENCY}{r['total']:,.2f} "
                  f"| months: {', '.join(r['months'])}")
    else:
        print("None found.")

    print("\n--- 2. Possible Forgotten Subscriptions ---")
    forgotten = find_possible_forgotten_subscriptions(recurring, transactions)
    if forgotten:
        for f in forgotten:
            print(f"[!] {f['description']} -- charged every month "
                  f"({f['count']}x total, ~{CURRENCY}{f['avg_amount']:.2f} each). "
                  f"Still using this?")
    else:
        print("None flagged.")

    print("\n--- 3. Duplicate / Repeated Same-Day Charges ---")
    duplicates = find_duplicate_charges(transactions)
    if duplicates:
        for d in duplicates:
            print(f"[!] {d['date']} -- '{d['description']}' charged "
                  f"{d['times_charged']}x at {CURRENCY}{abs(d['amount']):.2f} each "
                  f"(possible duplicate charge)")
    else:
        print("None found.")

    print("\n--- 4. Balance Summary ---")
    balance = balance_summary(transactions, NEXT_INCOME)
    print(f"Final balance (end of file):     {CURRENCY}{balance['final_balance']:,.2f}")
    print(f"Next income (allowance, etc.):   +{CURRENCY}{balance['next_income']:,.2f}")
    print(f"Projected balance:                {CURRENCY}{balance['projected']:,.2f}")

    print("\n" + "=" * 55)


if __name__ == "__main__":
    main()
