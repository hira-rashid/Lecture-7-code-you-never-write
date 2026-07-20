"""
books_reconciliation.py
------------------------
Class Picnic Dues Reconciliation

WHAT THIS SCRIPT DOES
Everyone in the group owes 600 for the class picnic (8 people, 4,800 expected
total). This script takes the raw EasyPaisa payment record and reconciles it
against that expectation, applying a few facts that only the group organizer
knows (see RULES below), since the payment record alone doesn't capture them.

For each of the 8 people, it reports whether they've paid in full, partially
paid, overpaid, or not paid at all. It flags any payment in the record that
can't be matched to a known person (without guessing who it belongs to), and
it checks its own arithmetic two independent ways before reporting a final
answer, so the totals can be trusted rather than just asserted.

THE RAW RECORD (as received from EasyPaisa, unedited)
  2025-10-11  Ahmed          1200  "picnic me + Fatima"
  2025-10-11  Hamza           600  (no memo)
  2025-10-12  Areeba         1200  "for me and Danish"
  2025-10-12  Noor            600  "picnic"
  2025-10-13  Saad            200  "tea"
  2025-10-13  0315-unknown    600  (no memo)
  2025-10-14  Maryam          600  "class picnic"

RULES (known only to the organizer, not visible in the raw data itself)
  1. Ahmed's 1,200 payment covers both Ahmed and Fatima -> 600 credited to each.
  2. Areeba's 1,200 payment covers both Areeba and Danish -> 600 credited to each.
  3. Saad's 200 payment is memo'd "tea" -> not picnic dues, excluded entirely.
  4. The 600 from "0315-unknown" doesn't match any known person -> it is
     flagged as UNMATCHED and deliberately NOT assigned to anyone, even
     though it's tempting to guess it's Saad's missing payment.

HOW TO RUN
  python3 books_reconciliation.py

OUTPUT
  - Raw record and the rules applied to it
  - Each person's Expected vs. Credited amount
  - Four status categories: UNPAID, PARTIALLY PAID, OVERPAID, UNDERPAID
    (UNDERPAID is a combined "still owes money" view that includes everyone
    who is UNPAID or PARTIALLY PAID)
  - Unmatched and excluded (non-dues) payments, listed separately
  - A verification section that recomputes the shortfall two independent
    ways and confirms they agree
"""

import pandas as pd
from io import StringIO

DUE = 600
ROUNDING_TOLERANCE = 0.01  # treat differences smaller than this as "exact"

CSV_DATA = """Date,From,Amount,Memo
2025-10-11,Ahmed,1200,picnic me + Fatima
2025-10-11,Hamza,600,
2025-10-12,Areeba,1200,for me and Danish
2025-10-12,Noor,600,picnic
2025-10-13,Saad,200,tea
2025-10-13,0315-unknown,600,
2025-10-14,Maryam,600,class picnic
"""

PEOPLE = ["Ahmed", "Fatima", "Hamza", "Areeba", "Danish", "Noor", "Maryam", "Saad"]


# ---------------------------------------------------------------------------
# STEP 1: LOAD
# ---------------------------------------------------------------------------

def load_data():
    """Read the raw EasyPaisa transaction log."""
    return pd.read_csv(StringIO(CSV_DATA))


# ---------------------------------------------------------------------------
# STEP 2: APPLY THE ORGANIZER'S RULES
# ---------------------------------------------------------------------------

def apply_rules(raw_df):
    """
    Turn the raw transaction log into a clean per-person table
    (Person, Expected, Paid), applying the organizer's known facts:

      - Ahmed's 1200 is split 600/600 between Ahmed and Fatima.
      - Areeba's 1200 is split 600/600 between Areeba and Danish.
      - Saad's 200 "tea" payment is excluded - it isn't picnic dues.
      - The "0315-unknown" payment can't be matched to anyone, so it is
        NOT credited to any person. It is set aside and reported
        separately instead of being guessed at.

    Every other payment is credited directly to the name on the
    transaction.

    Returns:
      df           - one row per person, with Expected (600 each) and
                      Paid (total credited to them after applying rules)
      unmatched    - list of transactions that couldn't be matched to a
                      known person
      excluded     - list of transactions matched to a person but
                      excluded because they aren't picnic dues
    """
    credited = {p: 0 for p in PEOPLE}
    unmatched = []
    excluded = []

    for _, row in raw_df.iterrows():
        frm, amt, memo = row["From"], row["Amount"], str(row["Memo"])

        if frm == "Ahmed" and amt == 1200:
            credited["Ahmed"] += 600
            credited["Fatima"] += 600
        elif frm == "Areeba" and amt == 1200:
            credited["Areeba"] += 600
            credited["Danish"] += 600
        elif frm == "Saad" and amt == 200:
            excluded.append((row["Date"], frm, amt, memo, "not picnic dues (tea)"))
        elif frm == "0315-unknown":
            unmatched.append((row["Date"], frm, amt, memo))
        elif frm in PEOPLE:
            credited[frm] += amt
        else:
            unmatched.append((row["Date"], frm, amt, memo))

    df = pd.DataFrame({
        "Person": PEOPLE,
        "Expected": [DUE] * len(PEOPLE),
        "Paid": [credited[p] for p in PEOPLE],
    })

    return df, unmatched, excluded


# ---------------------------------------------------------------------------
# STEP 3: PER-PERSON DIFFERENCE
# ---------------------------------------------------------------------------

def add_difference_column(df):
    """
    Difference = Paid - Expected.
        Difference > 0  -> overpaid by that amount
        Difference < 0  -> short by that amount (underpaid)
        Difference == 0 -> paid in full, exactly as expected
    """
    df = df.copy()
    df["Difference"] = df["Paid"] - df["Expected"]
    return df


# ---------------------------------------------------------------------------
# STEP 4: TOTALS
# ---------------------------------------------------------------------------

def calculate_totals(df):
    """
    Expected Total = sum of what everyone was supposed to pay (8 x 600).
    Received Total = sum of what was actually credited to a real person
                     (excludes the tea charge and the unmatched payment).
    Missing Amount = Expected Total - Received Total (the net shortfall).
    """
    expected_total = df["Expected"].sum()
    received_total = df["Paid"].sum()
    missing_amount = expected_total - received_total
    return expected_total, received_total, missing_amount


# ---------------------------------------------------------------------------
# STEP 5: CATEGORIZATION
# ---------------------------------------------------------------------------

def categorize(df):
    """
    Split people into four status categories:

      UNPAID           - credited $0, and 600 was expected from them.
      PARTIALLY PAID    - credited something, but less than the 600 owed.
      OVERPAID          - credited more than the 600 owed.
      UNDERPAID         - credited less than 600, period. This is a
                           combined "who still owes money" view and
                           deliberately overlaps with UNPAID and
                           PARTIALLY PAID (every unpaid or
                           partially-paid person is, by definition,
                           also underpaid).

    People who paid exactly 600 (Difference == 0, within rounding
    tolerance) appear in none of these lists - they're fully settled.
    """
    unpaid = df[(df["Paid"] <= 0) & (df["Expected"] > 0)]

    partially_paid = df[
        (df["Paid"] > 0) & (df["Difference"] < -ROUNDING_TOLERANCE)
    ]

    overpaid = df[df["Difference"] > ROUNDING_TOLERANCE]

    underpaid = df[
        (df["Difference"] < -ROUNDING_TOLERANCE) & (df["Expected"] > 0)
    ]

    return unpaid, partially_paid, overpaid, underpaid


# ---------------------------------------------------------------------------
# STEP 6: VERIFICATION (cross-check the math two independent ways)
# ---------------------------------------------------------------------------

def verify_reconciliation(missing_amount, underpaid_df, overpaid_df):
    """
    A reconciliation isn't trustworthy unless it's been checked. The
    Missing Amount is computed a SECOND, independent way and compared
    against the first:

      Method 1 (already done in calculate_totals):
          Missing Amount = Expected Total - Received Total

      Method 2 (computed here):
          Missing Amount = (total shortfall from underpaid people)
                            - (total excess from overpaid people)

    If both methods agree, the books are internally consistent.
    """
    total_shortfall = (underpaid_df["Expected"] - underpaid_df["Paid"]).sum()
    total_excess = (overpaid_df["Paid"] - overpaid_df["Expected"]).sum()
    method_2_value = total_shortfall - total_excess

    matches = abs(method_2_value - missing_amount) < ROUNDING_TOLERANCE
    return total_shortfall, total_excess, method_2_value, matches


# ---------------------------------------------------------------------------
# OUTPUT
# ---------------------------------------------------------------------------

def print_header(title):
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


def money(x):
    return f"Rs {x:,.0f}"


def print_raw_record(raw_df):
    print_header("RAW RECORD (as received from EasyPaisa)")
    print(raw_df.to_string(index=False))


def print_rules_applied():
    print_header("RULES APPLIED (known only to the organizer)")
    print("Ahmed 1200   -> split 600 to Ahmed + 600 to Fatima")
    print("Areeba 1200  -> split 600 to Areeba + 600 to Danish")
    print("Saad 200     -> excluded (memo: tea, not picnic dues)")
    print("0315-unknown -> unmatched, NOT assigned to anyone")


def print_summary(expected_total, received_total, missing_amount):
    print_header("SUMMARY")
    print(f"Expected Total (8 x 600) : {money(expected_total)}")
    print(f"Received Total (matched) : {money(received_total)}")
    print(f"Missing Amount           : {money(missing_amount)}")


def print_group(title, group_df, amount_label="Amount", show_as_positive=True):
    print_header(title)
    if group_df.empty:
        print("None.")
        return
    view = group_df[["Person", "Expected", "Paid", "Difference"]].copy()
    amount = view["Difference"].abs() if show_as_positive else view["Difference"]
    view = view.drop(columns=["Difference"])
    view[amount_label] = amount
    print(view.to_string(index=False))


def print_flagged(unmatched, excluded):
    print_header("UNMATCHED PAYMENTS (flagged, not assigned to anyone)")
    if not unmatched:
        print("None.")
    for u in unmatched:
        print(u)

    print_header("EXCLUDED PAYMENTS (matched to a person, but not dues)")
    if not excluded:
        print("None.")
    for e in excluded:
        print(e)


def print_verification(expected_total, received_total, missing_amount,
                        total_shortfall, total_excess, method_2_value, matches):
    print_header("VERIFICATION")
    print("Method 1: Expected Total - Received Total")
    print(f"          {money(expected_total)} - {money(received_total)} "
          f"= {money(missing_amount)}")
    print()
    print("Method 2: Total Shortfall - Total Excess")
    print(f"          {money(total_shortfall)} - {money(total_excess)} "
          f"= {money(method_2_value)}")
    print()
    if matches:
        print("RESULT: Both methods agree - the reconciliation balances.")
    else:
        print("RESULT: MISMATCH - the two methods disagree. Re-check the "
              "underlying data before relying on these figures.")


def print_against_organizer_count(received_total, unmatched, excluded):
    print_header("CHECK AGAINST ORGANIZER'S COUNTED TOTAL (4,800)")
    unmatched_total = sum(a for _, _, a, _ in unmatched)
    excluded_total = sum(a for _, _, a, _, _ in excluded)
    raw_total = received_total + unmatched_total + excluded_total
    print(f"Sum of ALL rows in raw record         : {money(raw_total)}")
    print(f"  minus excluded (non-dues)           : -{money(excluded_total)}")
    print(f"  minus unmatched (unassigned)        : -{money(unmatched_total)}")
    print(f"  = matched dues total                : {money(received_total)}")
    print(f"Organizer's counted total (given)      : {money(4800)}")
    diff = 4800 - received_total
    print(f"Difference (organizer count vs matched): {money(diff)}")
    print("This gap is the unmatched 600 that the organizer's manual count")
    print("still includes but this script deliberately does not assign.")


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def main():
    raw_df = load_data()
    print_raw_record(raw_df)
    print_rules_applied()

    df, unmatched, excluded = apply_rules(raw_df)
    df = add_difference_column(df)

    expected_total, received_total, missing_amount = calculate_totals(df)
    unpaid, partially_paid, overpaid, underpaid = categorize(df)

    total_shortfall, total_excess, method_2_value, matches = verify_reconciliation(
        missing_amount, underpaid, overpaid
    )

    print_summary(expected_total, received_total, missing_amount)
    print_group("UNPAID", unpaid, amount_label="Owed")
    print_group("PARTIALLY PAID", partially_paid, amount_label="Still Owed")
    print_group("OVERPAID", overpaid, amount_label="Overpaid By", show_as_positive=False)
    print_group("UNDERPAID (combined view)", underpaid, amount_label="Short By")
    print_flagged(unmatched, excluded)
    print_verification(expected_total, received_total, missing_amount,
                        total_shortfall, total_excess, method_2_value, matches)
    print_against_organizer_count(received_total, unmatched, excluded)


if __name__ == "__main__":
    main()
