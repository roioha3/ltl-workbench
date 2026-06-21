from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import chain, combinations
from typing import FrozenSet, Iterable, Optional


# ============================================================
# 1. Operators
# ============================================================

OPS: tuple[str, ...] = ("U", "F", "FS", "X", "AND", "OR", "NEG", "TOP", "BOT")
TEMPORAL: frozenset[str] = frozenset({"U", "F", "FS", "X"})


# ============================================================
# 2. Positive families from the theorem
#    A fragment is syntactically YES if it is a subset of one
#    of these families.
# ============================================================

GOOD_FAMILIES: tuple[FrozenSet[str], ...] = (
    frozenset({"FS", "X", "AND", "TOP"}),
    frozenset({"F", "OR", "TOP", "BOT"}),
    frozenset({"F", "NEG", "TOP", "BOT"}),
    frozenset({"F", "FS", "X", "TOP"}),
    frozenset({"X", "NEG"}),
    frozenset({"FS", "NEG"}),
)


# ============================================================
# 3. Bad witnesses from the negative theorem
#    A fragment is NO if, after closure under definability,
#    it contains one of these bad patterns.
# ============================================================

BAD_WITNESSES: tuple[FrozenSet[str], ...] = (
    frozenset({"U"}),
    frozenset({"F", "AND"}),
    frozenset({"X", "OR"}),
    frozenset({"FS", "OR"}),
    frozenset({"X", "BOT"}),
    frozenset({"FS", "BOT"}),
    frozenset({"X", "AND", "NEG"}),
    frozenset({"F", "AND", "NEG"}),
    frozenset({"FS", "AND", "NEG"}),
    frozenset({"FS", "X", "NEG"}),
    frozenset({"F", "FS", "NEG"}),
)


# ============================================================
# 4. Powerset / fragments
# ============================================================

def powerset(items: Iterable[str]) -> Iterable[tuple[str, ...]]:
    """
    Generate all subsets of the given iterable.
    """
    items = list(items)
    return chain.from_iterable(combinations(items, r) for r in range(len(items) + 1))


def valid_fragments() -> list[FrozenSet[str]]:
    """
    All fragments O ⊆ OPS containing at least one temporal operator.
    """
    result: list[FrozenSet[str]] = []
    for subset in powerset(OPS):
        fragment = frozenset(subset)
        if fragment & TEMPORAL:
            result.append(fragment)
    return result


ALL_FRAGMENTS: list[FrozenSet[str]] = valid_fragments()


# ============================================================
# 5. Expressive closure rules
#
#    These account for the fact that some operators become
#    definable from others. In particular:
#
#      NEG + OR  => AND
#      NEG + AND => OR
#      NEG + TOP => BOT
#      NEG + BOT => TOP
#
#    You can extend this later if you decide to include more
#    definability rules.
# ============================================================

def expressive_closure(fragment: FrozenSet[str]) -> FrozenSet[str]:
    """
    Saturate the fragment under simple Boolean definability rules.
    """
    closure = set(fragment)
    changed = True

    while changed:
        changed = False

        # NEG + OR => AND
        if "NEG" in closure and "OR" in closure and "AND" not in closure:
            closure.add("AND")
            changed = True

        # NEG + AND => OR
        if "NEG" in closure and "AND" in closure and "OR" not in closure:
            closure.add("OR")
            changed = True

        # NEG + TOP => BOT
        if "NEG" in closure and "TOP" in closure and "BOT" not in closure:
            closure.add("BOT")
            changed = True

        # NEG + BOT => TOP
        if "NEG" in closure and "BOT" in closure and "TOP" not in closure:
            closure.add("TOP")
            changed = True
        
        if "X" in closure and "F" in closure and "FS" not in closure:
            closure.add("FS")
            changed = True
        
        if "FS" in closure and "OR" in closure and "F" not in closure:
            closure.add("F")
            changed = True

    return frozenset(closure)


# ============================================================
# 6. Classification and certificates
#
#    We use theorem-style logic:
#
#    YES: syntactically contained in one of the good families
#    NO : expressively contains a bad witness
#
#    Since your theorem is complete, every fragment should fall
#    into exactly one of these two classes. If not, we raise an
#    error so you can inspect missing closure rules or theorem
#    mismatches.
# ============================================================

def good_certificate(fragment: FrozenSet[str]) -> Optional[str]:
    """
    Return a certificate G_i if fragment ⊆ G_i.
    """
    for i, good in enumerate(GOOD_FAMILIES, start=1):
        if fragment <= good:
            return f"G{i}: {sorted(good)}"
    return None


def bad_certificate(fragment: FrozenSet[str]) -> Optional[str]:
    """
    Return a certificate B_j if some bad witness is contained in
    the expressive closure of the fragment.
    """
    closure = expressive_closure(fragment)
    for j, bad in enumerate(BAD_WITNESSES, start=1):
        if bad <= closure:
            return f"B{j}: {sorted(bad)} via closure {sorted(closure)}"
    return None


def classify(fragment: FrozenSet[str]) -> tuple[bool, str]:
    """
    Classify a fragment using:
      - YES if syntactically contained in a positive family
      - NO if its expressive closure contains a bad witness

    Returns:
      (label, certificate)
      where label=True means YES, label=False means NO
    """
    g_cert = good_certificate(fragment)
    b_cert = bad_certificate(fragment)

    if g_cert is not None and b_cert is not None:
        raise ValueError(
            f"Conflict: fragment {sorted(fragment)} is both YES and NO.\n"
            f"  YES certificate: {g_cert}\n"
            f"  NO certificate : {b_cert}"
        )

    if g_cert is not None:
        return True, g_cert

    if b_cert is not None:
        return False, b_cert

    raise ValueError(
        f"Unclassified fragment: {sorted(fragment)}.\n"
        f"Closure = {sorted(expressive_closure(fragment))}\n"
        f"This usually means you need additional closure rules or "
        f"your theorem data is incomplete for the current encoding."
    )


# ============================================================
# 7. Tree representation
# ============================================================

@dataclass(frozen=True)
class Leaf:
    label: bool
    certificate: str
    fragments: tuple[FrozenSet[str], ...]

    @property
    def kind(self) -> str:
        return "YES" if self.label else "NO"


@dataclass(frozen=True)
class Query:
    op: str
    yes_branch: "Node"
    no_branch: "Node"


Node = Leaf | Query


# ============================================================
# 8. Encode states as bitmasks for DP
# ============================================================

FRAGMENT_TO_INDEX: dict[FrozenSet[str], int] = {
    fragment: i for i, fragment in enumerate(ALL_FRAGMENTS)
}
INDEX_TO_FRAGMENT: dict[int, FrozenSet[str]] = {
    i: fragment for fragment, i in FRAGMENT_TO_INDEX.items()
}


def encode_state(fragments: Iterable[FrozenSet[str]]) -> int:
    """
    Encode a set of fragments as a bitmask.
    """
    mask = 0
    for fragment in fragments:
        mask |= (1 << FRAGMENT_TO_INDEX[fragment])
    return mask


def decode_state(mask: int) -> tuple[FrozenSet[str], ...]:
    """
    Decode a bitmask to the corresponding tuple of fragments.
    """
    result: list[FrozenSet[str]] = []
    i = 0
    temp_mask = mask

    while temp_mask:
        if temp_mask & 1:
            result.append(INDEX_TO_FRAGMENT[i])
        temp_mask >>= 1
        i += 1

    return tuple(result)


INITIAL_MASK: int = encode_state(ALL_FRAGMENTS)


# ============================================================
# 9. Helpers for solving
# ============================================================

def state_is_pure(fragments: tuple[FrozenSet[str], ...]) -> tuple[bool, Optional[bool], Optional[str]]:
    """
    Check whether all fragments in this state have the same label.

    Returns:
      (is_pure, common_label, certificate)
    """
    first_label: Optional[bool] = None
    first_certificate: Optional[str] = None

    for fragment in fragments:
        label, certificate = classify(fragment)
        if first_label is None:
            first_label = label
            first_certificate = certificate
        elif label != first_label:
            return False, None, None

    assert first_label is not None
    assert first_certificate is not None
    return True, first_label, first_certificate


# ============================================================
# 10. Exact DP: minimum number of internal query nodes
#
#     OPT(S) =
#       0                                      if S is pure
#       1 + min_a (OPT(S_yes^a)+OPT(S_no^a))   otherwise
# ============================================================

@lru_cache(maxsize=None)
def solve(mask: int) -> tuple[int, Node]:
    fragments = decode_state(mask)

    pure, common_label, certificate = state_is_pure(fragments)
    if pure:
        assert common_label is not None
        assert certificate is not None
        return 0, Leaf(common_label, certificate, fragments)

    best_cost = float("inf")
    best_tree: Optional[Node] = None

    for op in OPS:
        yes_fragments = tuple(f for f in fragments if op in f)
        no_fragments = tuple(f for f in fragments if op not in f)

        # useless query: does not split the state
        if not yes_fragments or not no_fragments:
            continue

        yes_mask = encode_state(yes_fragments)
        no_mask = encode_state(no_fragments)

        yes_cost, yes_tree = solve(yes_mask)
        no_cost, no_tree = solve(no_mask)

        total_cost = 1 + yes_cost + no_cost

        if total_cost < best_cost:
            best_cost = total_cost
            best_tree = Query(op, yes_tree, no_tree)

    if best_tree is None:
        raise RuntimeError("No valid splitting query found, but state is not pure.")

    return best_cost, best_tree


# ============================================================
# 11. Pretty printing
# ============================================================

def print_tree(node: Node, indent: str = "") -> None:
    if isinstance(node, Leaf):
        print(f"{indent}{node.kind}  [{node.certificate}]")
        return

    print(f"{indent}Q: does the fragment contain {node.op}?")
    print(f"{indent}├─ yes:")
    print_tree(node.yes_branch, indent + "│  ")
    print(f"{indent}└─ no:")
    print_tree(node.no_branch, indent + "   ")


# ============================================================
# 12. Optional Graphviz export
# ============================================================

def to_dot(node: Node) -> str:
    """
    Export the tree to Graphviz DOT format.
    """
    lines: list[str] = [
        "digraph DecisionTree {",
        '  rankdir=TB;',
        '  node [shape=box, fontsize=10];'
    ]
    counter = {"value": 0}

    def new_id() -> str:
        counter["value"] += 1
        return f"n{counter['value']}"

    def esc(s: str) -> str:
        return s.replace('"', '\\"')

    def visit(cur: Node) -> str:
        node_id = new_id()

        if isinstance(cur, Leaf):
            label = f"{cur.kind}\\n{cur.certificate}"
            lines.append(f'  {node_id} [shape=ellipse, label="{esc(label)}"];')
            return node_id

        lines.append(f'  {node_id} [label="{esc(cur.op)}?"];')
        yes_id = visit(cur.yes_branch)
        no_id = visit(cur.no_branch)
        lines.append(f'  {node_id} -> {yes_id} [label="yes"];')
        lines.append(f'  {node_id} -> {no_id} [label="no"];')
        return node_id

    visit(node)
    lines.append("}")
    return "\n".join(lines)


# ============================================================
# 13. Diagnostics
# ============================================================

def print_fragment_table() -> None:
    """
    Print all fragments and how they are classified.
    Useful for debugging the theorem encoding.
    """
    for fragment in sorted(ALL_FRAGMENTS, key=lambda x: (len(x), sorted(x))):
        label, cert = classify(fragment)
        tag = "YES" if label else "NO"
        print(f"{sorted(fragment):50} -> {tag:3} | {cert}")


def sanity_check() -> None:
    """
    Verify that every fragment is classified, and show counts.
    """
    yes_count = 0
    no_count = 0

    for fragment in ALL_FRAGMENTS:
        label, _ = classify(fragment)
        if label:
            yes_count += 1
        else:
            no_count += 1

    print(f"Total valid fragments: {len(ALL_FRAGMENTS)}")
    print(f"YES fragments        : {yes_count}")
    print(f"NO fragments         : {no_count}")


# ============================================================
# 14. Main
# ============================================================

if __name__ == "__main__":
    # First, verify the theorem encoding is complete on this operator universe.
    sanity_check()

    # Uncomment to inspect every fragment:
    # print_fragment_table()

    cost, tree = solve(INITIAL_MASK)

    print()
    print("Minimum number of internal query nodes:", cost)
    print()
    print_tree(tree)

    #Uncomment to export to Graphviz:
    dot = to_dot(tree)
    with open("fragment_tree.dot", "w", encoding="utf-8") as f:
        f.write(dot)
    print("\nDOT file written to fragment_tree.dot")