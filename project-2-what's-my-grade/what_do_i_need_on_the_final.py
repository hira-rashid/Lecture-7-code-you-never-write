"""
WHAT DO I NEED ON THE FINAL?
============================
Calculates my current course grade under my teacher's exact grading policy,
and (optionally) solves for the final exam score needed to reach a target
overall grade.

Grading policy:
  - Assignments (25%): drop the lowest assignment score, average the rest.
  - Labs (15%): only the best 5 of 6 lab scores count.
  - Project (20%): counts as-is.
  - Midterm (15%) and Final (25%): count as-is, UNLESS the improvement
    rule below applies.

Improvement Rule:
  If my final exam score is higher than my midterm score, the midterm
  score used in the calculation is replaced with the AVERAGE of the
  midterm and final scores (instead of the raw midterm score). Weights
  themselves never change -- midterm stays at 15%, final stays at 25%.
  This rewards improvement without letting a single exam dominate the
  grade the way a full score replacement would.
"""

WEIGHTS = {
    "assignments": 0.25,
    "labs": 0.15,
    "project": 0.20,
    "midterm": 0.15,
    "final": 0.25,
}

assignment_scores = [74, 89, 81, 96, 68, 92, 85]
lab_scores = [78, 94, 87, 100, 71, 90]
project_score = 83
midterm_score = 76
final_score = 88
target_overall_grade = 87.0


def average(scores):
    return sum(scores) / len(scores)


def assignments_average_with_drop(scores, drop_lowest=1):
    """Drop the lowest N scores, then average the rest."""
    sorted_scores = sorted(scores)
    kept = sorted_scores[drop_lowest:]
    dropped = sorted_scores[:drop_lowest]
    return average(kept), kept, dropped


def labs_best_n(scores, keep_best=5):
    """Keep only the best N scores, then average them."""
    sorted_scores = sorted(scores, reverse=True)
    kept = sorted_scores[:keep_best]
    dropped = sorted_scores[keep_best:]
    return average(kept), kept, dropped


def apply_improvement_rule(midterm, final):
    """
    If final > midterm, use the average of the two as the midterm score
    used in the grade calculation. Otherwise, use the midterm as-is.
    Weights are untouched either way.
    """
    if final > midterm:
        return (midterm + final) / 2, True
    return midterm, False


def compute_grade(assignment_avg, lab_avg, project, midterm_used, final):
    return (
        assignment_avg * WEIGHTS["assignments"]
        + lab_avg * WEIGHTS["labs"]
        + project * WEIGHTS["project"]
        + midterm_used * WEIGHTS["midterm"]
        + final * WEIGHTS["final"]
    )


def solve_needed_final(assignment_avg, lab_avg, project, midterm, target):
    """
    Solve for the final exam score needed to hit the target grade.
    Tries both branches of the improvement rule (applies / doesn't apply)
    and returns whichever answer is internally consistent.
    """
    fixed_base = (
        assignment_avg * WEIGHTS["assignments"]
        + lab_avg * WEIGHTS["labs"]
        + project * WEIGHTS["project"]
    )

    # Branch 1: assume final <= midterm (rule does NOT apply)
    x1 = (target - fixed_base - midterm * WEIGHTS["midterm"]) / WEIGHTS["final"]
    valid1 = x1 <= midterm

    # Branch 2: assume final > midterm (rule DOES apply, midterm used = average)
    denom = WEIGHTS["final"] + WEIGHTS["midterm"] / 2
    numer = target - fixed_base - midterm * WEIGHTS["midterm"] / 2
    x2 = numer / denom
    valid2 = x2 > midterm

    if valid2:
        return x2
    if valid1:
        return x1
    # Neither branch is self-consistent (can happen right at the boundary);
    # fall back to whichever is closer to being valid.
    return x2 if abs(x2 - midterm) < abs(x1 - midterm) else x1


def main():
    print("=" * 55)
    print("WHAT DO I NEED ON THE FINAL — REPORT")
    print("=" * 55)

    assignment_avg, kept_a, dropped_a = assignments_average_with_drop(assignment_scores)
    lab_avg, kept_l, dropped_l = labs_best_n(lab_scores)
    midterm_used, improved = apply_improvement_rule(midterm_score, final_score)

    print("\n=== Assignments ===")
    print(f"Dropped lowest: {dropped_a[0]}")
    print(f"Kept scores: {kept_a}")
    print(f"Average: {assignment_avg:.4f}")
    print(f"Weight: {WEIGHTS['assignments']*100:.1f}%  ->  "
          f"Subtotal: {assignment_avg * WEIGHTS['assignments']:.4f}")

    print("\n=== Labs ===")
    print(f"Dropped lowest: {dropped_l[0]}")
    print(f"Kept (best 5): {sorted(kept_l)}")
    print(f"Average: {lab_avg:.4f}")
    print(f"Weight: {WEIGHTS['labs']*100:.1f}%  ->  "
          f"Subtotal: {lab_avg * WEIGHTS['labs']:.4f}")

    print("\n=== Project ===")
    print(f"Score: {project_score}, Weight: {WEIGHTS['project']*100:.1f}%  ->  "
          f"Subtotal: {project_score * WEIGHTS['project']:.4f}")

    print("\n=== Improvement Rule Check ===")
    print(f"Final ({final_score}) > Midterm ({midterm_score}): {improved}")
    print(f"Midterm score used in calculation: {midterm_used:.2f}")

    print("\n=== Midterm ===")
    print(f"Score used: {midterm_used:.2f}, Weight: {WEIGHTS['midterm']*100:.1f}%  ->  "
          f"Subtotal: {midterm_used * WEIGHTS['midterm']:.4f}")

    print("\n=== Final Exam ===")
    print(f"Score: {final_score}, Weight: {WEIGHTS['final']*100:.1f}%  ->  "
          f"Subtotal: {final_score * WEIGHTS['final']:.4f}")

    total_weight = sum(WEIGHTS.values())
    print(f"\nWeight check (should be 100): {total_weight*100:.2f}%")

    final_grade = compute_grade(assignment_avg, lab_avg, project_score, midterm_used, final_score)
    print(f"\n=== CURRENT FINAL GRADE: {final_grade:.2f} ===")

    print(f"\n=== What final score reaches {target_overall_grade:.1f}%? ===")
    needed = solve_needed_final(assignment_avg, lab_avg, project_score, midterm_score, target_overall_grade)

    if needed > 100:
        print(f"Needed final: {needed:.2f}")
        print("⚠ This target is not achievable, even with a perfect (100) final exam score.")
    elif needed < 0:
        print(f"Needed final: {needed:.2f}")
        print("✅ This target is already secured regardless of the final exam score.")
    else:
        print(f"Exact score needed: {needed:.2f}")
        for x in [int(needed), int(needed) + 1]:
            m_used, _ = apply_improvement_rule(midterm_score, x)
            g = compute_grade(assignment_avg, lab_avg, project_score, m_used, x)
            status = "reaches target" if g >= target_overall_grade else "falls short"
            print(f"  Final = {x}  ->  Grade = {g:.4f}  ({status})")

    print("\n" + "=" * 55)


if __name__ == "__main__":
    main()
