"""
Homomorphism-based pruning of positive and negative example sets.

Both directions use the same ordinary homomorphism relation defined in
ltl.homomorphism.leq_hom (h(0) = 0, h strictly increasing, label inclusion
u[i] ⊆ v[h(i)]). There is no separate "positive" homomorphism relation —
the paper does not require equal labels, identity alignment h(i) = i, or a
closed-world rule confining {} to map only to {}. Because {} is the empty
set, it is a subset of every label, so {} may map to any target letter.

Positive pruning:
  Remove e2 if there exists e1 != e2 with e1 <=_hom e2.
  Reason: Up(e2) ⊆ Up(e1), so e2 adds no information to the upward closure.

Negative pruning:
  Remove e1 if there exists e2 != e1 with e1 <=_hom e2.
  Reason: Down(e1) ⊆ Down(e2), so e1 adds no information to the downward coverage.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

MAX_PRUNING_EXAMPLES = 500


@dataclass
class PruningResult:
    examples: list           # retained examples (original form)
    removed_examples: list   # removed examples (original form)
    comparisons: int
    unsupported_comparisons: int
    reason: str
    pruning_time_ms: float = 0.0


def prune_positive_examples(examples: list) -> PruningResult:
    """Keep hom-minimal positive examples."""
    return _prune(examples, keep_min=True)


def prune_negative_examples(examples: list) -> PruningResult:
    """Keep hom-maximal negative examples."""
    return _prune(examples, keep_min=False)


def _prune(examples: list, keep_min: bool) -> PruningResult:
    from .homomorphism import leq_hom, normalize_regular_ordinal_word, pretty_print_row

    start = time.time()
    n = len(examples)

    if n == 0:
        return PruningResult([], [], 0, 0, "Empty input.", 0.0)

    if n > MAX_PRUNING_EXAMPLES:
        return PruningResult(
            list(examples), [],
            0, 0,
            f"Skipped: {n} examples exceeds MAX_PRUNING_EXAMPLES={MAX_PRUNING_EXAMPLES}.",
            0.0,
        )

    # Normalize all examples; track which are unsupported
    nf_list = []
    for ex in examples:
        nf, err = normalize_regular_ordinal_word(ex)
        nf_list.append(nf)  # None if unsupported

    # Compute pairwise hom matrix
    # hom_matrix[i][j] = True/False/None (None = unsupported)
    hom_matrix = [[None] * n for _ in range(n)]
    comparisons = 0
    unsupported = 0

    for i in range(n):
        for j in range(n):
            if i == j:
                hom_matrix[i][j] = True  # reflexive
                continue
            if nf_list[i] is None or nf_list[j] is None:
                hom_matrix[i][j] = None
                unsupported += 1
                continue
            r = leq_hom(examples[i], examples[j])
            comparisons += 1
            hom_matrix[i][j] = r
            if r is None:
                unsupported += 1

    # Find equivalence classes (mutual hom)
    # i ~ j iff hom[i][j] == True and hom[j][i] == True

    # Union-Find for equivalence classes
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x, y):
        px, py = find(x), find(y)
        if px != py:
            parent[px] = py

    for i in range(n):
        for j in range(i + 1, n):
            if hom_matrix[i][j] is True and hom_matrix[j][i] is True:
                union(i, j)

    # Group by equivalence class
    classes: dict[int, list[int]] = {}
    for i in range(n):
        root = find(i)
        if root not in classes:
            classes[root] = []
        classes[root].append(i)

    # Pick representative for each class: smallest by (pretty_print length, pretty_print, original index)
    def _rep_key(idx):
        ex = examples[idx]
        nf = nf_list[idx]
        if nf is not None:
            pp = pretty_print_row(nf)
        else:
            pp = str(ex)
        return (len(pp), pp, idx)

    representatives: list[int] = []
    non_reps: list[int] = []

    for root, members in classes.items():
        rep = min(members, key=_rep_key)
        representatives.append(rep)
        for m in members:
            if m != rep:
                non_reps.append(m)

    # Among representatives, apply strict dominance pruning
    dominated: set[int] = set()

    for i in representatives:
        for j in representatives:
            if i == j or j in dominated:
                continue
            if keep_min:
                # Positive: remove j if i <=_hom j (i is simpler, j is redundant)
                val = hom_matrix[i][j]
                if val is True and hom_matrix[j][i] is not True:
                    dominated.add(j)
            else:
                # Negative: remove i if i <=_hom j (j is richer, i is dominated)
                val = hom_matrix[i][j]
                if val is True and hom_matrix[j][i] is not True:
                    dominated.add(i)

    removed_indices = set(non_reps) | dominated

    retained = [examples[i] for i in range(n) if i not in removed_indices]
    removed = [examples[i] for i in removed_indices]

    elapsed_ms = (time.time() - start) * 1000

    direction = "minimal" if keep_min else "maximal"
    reason = (
        f"Kept hom-{direction} examples. "
        f"Removed {len(removed)} of {n} examples. "
        f"{comparisons} comparisons, {unsupported} unsupported."
    )

    return PruningResult(
        examples=retained,
        removed_examples=removed,
        comparisons=comparisons,
        unsupported_comparisons=unsupported,
        reason=reason,
        pruning_time_ms=elapsed_ms,
    )
