from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from .word import Word, FiniteWord, Letter, Concatination, Omega


@dataclass(frozen=True)
class LetterSeg:
    letter: frozenset[str]


@dataclass(frozen=True)
class OmegaSeg:
    body: tuple


Segment = LetterSeg | OmegaSeg
Config = tuple[Segment, ...]


class TransfiniteModel:
    """
    Finite transition graph of symbolic suffixes of a transfinite word.

    Each state/config represents one current position in the word.
    The transition is the next ordinal position.
    """

    def __init__(self, word: Word):
        self.initial_config: Config = self._word_to_config(word)

        if not self.initial_config:
            raise ValueError("Cannot evaluate formulas on an empty word.")

        self.configs: list[Config] = []
        self.index: dict[Config, int] = {}
        self.labels: list[frozenset[str]] = []
        self.next_state: list[int | None] = []
        self.limit_next: list[int | None] = []

        self._build_graph()

    def _word_to_config(self, word: Word) -> Config:
        if isinstance(word, FiniteWord):
            return tuple(LetterSeg(frozenset(letter)) for letter in word.word)

        if isinstance(word, Letter):
            return (LetterSeg(frozenset(word.letter)),)

        if isinstance(word, Concatination):
            return self._word_to_config(word.left_word) + self._word_to_config(word.right_word)

        if isinstance(word, Omega):
            body = self._word_to_config(word.word)
            if not body:
                raise ValueError("Omega of an empty word is not allowed.")
            return (OmegaSeg(body),)

        raise TypeError(f"Unsupported word type: {type(word)}")

    def _read_one(self, config: Config) -> tuple[frozenset[str], Config]:
        """
        Return:
            current letter, next config

        For u^ω, after reading one position from u, the suffix is:
            remaining part of u, then u^ω again.
        """
        if not config:
            raise ValueError("Cannot read from empty config.")

        first = config[0]
        rest = config[1:]

        if isinstance(first, LetterSeg):
            return first.letter, rest

        if isinstance(first, OmegaSeg):
            letter, next_inside = self._read_one(first.body)
            return letter, next_inside + (first,) + rest

        raise TypeError(f"Bad segment: {first}")

    def _build_graph(self) -> None:
        stack = [self.initial_config]

        while stack:
            config = stack.pop()

            if config in self.index:
                continue

            state_id = len(self.configs)
            self.index[config] = state_id
            self.configs.append(config)

            label, next_config = self._read_one(config)
            self.labels.append(label)

            if next_config:
                if next_config not in self.index:
                    stack.append(next_config)
                # store temporarily as config; fix after all states are known
                self.next_state.append(next_config)  # type: ignore[arg-type]
            else:
                self.next_state.append(None)

            # Limit transition: configs starting with OmegaSeg have a limit at
            # the ordinal after the omega block, represented by config[1:].
            if isinstance(config[0], OmegaSeg):
                limit_config = config[1:]
                if limit_config:
                    if limit_config not in self.index:
                        stack.append(limit_config)
                    self.limit_next.append(limit_config)  # type: ignore[arg-type]
                else:
                    self.limit_next.append(None)
            else:
                self.limit_next.append(None)

        for i, nxt in enumerate(self.next_state):
            if isinstance(nxt, tuple):
                self.next_state[i] = self.index[nxt]
        for i, nxt in enumerate(self.limit_next):
            if isinstance(nxt, tuple):
                self.limit_next[i] = self.index[nxt]

    @property
    def n_states(self) -> int:
        return len(self.configs)

    def successors_from(self, start: int) -> set[int]:
        """
        All positions reachable from start, including start.
        """
        result = set()
        current: int | None = start

        while current is not None and current not in result:
            result.add(current)
            current = self.next_state[current]

        return result


def satisfies_transfinite(formula, word: Word) -> bool:
    model = TransfiniteModel(word)
    sat_states = _eval_formula(formula, model)
    return 0 in sat_states


def _pre(model: TransfiniteModel, states: set[int]) -> set[int]:
    result = set()
    for i, nxt in enumerate(model.next_state):
        if nxt is not None and nxt in states:
            result.add(i)
    return result


def _pre_limit(model: TransfiniteModel, states: set[int]) -> set[int]:
    result = set()
    for i, lnxt in enumerate(model.limit_next):
        if lnxt is not None and lnxt in states:
            result.add(i)
    return result


def _reach_before_limit(model: TransfiniteModel, start: int, barrier: int) -> set[int]:
    """
    All states reachable from `start` via next_state or limit_next
    without crossing `barrier` (the limit target).
    """
    visited: set[int] = set()
    stack = [start]
    while stack:
        u = stack.pop()
        if u == barrier or u in visited:
            continue
        visited.add(u)
        nxt = model.next_state[u]
        if nxt is not None:
            stack.append(nxt)
        lnxt = model.limit_next[u]
        if lnxt is not None:
            stack.append(lnxt)
    return visited


def _safe_limit_states(model: TransfiniteModel, left: set[int]) -> set[int]:
    """
    States s with limit_next[s] = t where `left` holds at every state
    reachable from s (via next_state or limit_next) before reaching t.
    A limit jump from s is valid for `left U ...` only if s is in this set.
    """
    result: set[int] = set()
    for s, t in enumerate(model.limit_next):
        if t is None:
            continue
        if _reach_before_limit(model, s, t).issubset(left):
            result.add(s)
    return result


def _least_fixpoint(initial: set[int], step) -> set[int]:
    current = set(initial)

    while True:
        nxt = step(current)
        if nxt == current:
            return current
        current = nxt


def _greatest_fixpoint(universe: set[int], step) -> set[int]:
    current = set(universe)

    while True:
        nxt = step(current)
        if nxt == current:
            return current
        current = nxt


def _eval_formula(formula, model: TransfiniteModel) -> set[int]:
    """
    Return the set of graph states where formula is true.
    """
    from .formula import (
        Atom,
        Top,
        Bottom,
        Not,
        And,
        Or,
        Implies,
        Next,
        Future,
        Strict_Future,
        Global,
        Strict_Global,
        Until,
        Release,
    )

    universe = set(range(model.n_states))

    @lru_cache(maxsize=None)
    def eval_cached(obj_id: int):
        # The cache key is id(formula object).
        # We still evaluate using the original object through id_to_formula.
        return frozenset(eval_uncached(id_to_formula[obj_id]))

    def eval_rec(f):
        id_to_formula[id(f)] = f
        return set(eval_cached(id(f)))

    def eval_uncached(f) -> set[int]:
        if isinstance(f, Top):
            return set(universe)

        if isinstance(f, Bottom):
            return set()

        if isinstance(f, Atom):
            return {
                i
                for i, letter in enumerate(model.labels)
                if f.atomic_proposition in letter
            }

        if isinstance(f, Not):
            return universe - eval_rec(f.formula)

        if isinstance(f, And):
            return eval_rec(f.left_formula) & eval_rec(f.right_formula)

        if isinstance(f, Or):
            return eval_rec(f.left_formula) | eval_rec(f.right_formula)

        if isinstance(f, Implies):
            return (universe - eval_rec(f.left_formula)) | eval_rec(f.right_formula)

        if isinstance(f, Next):
            sub = eval_rec(f.formula)
            return {
                i
                for i, nxt in enumerate(model.next_state)
                if nxt is not None and nxt in sub
            }

        if isinstance(f, Future):
            sub = eval_rec(f.formula)

            return _least_fixpoint(
                initial=sub,
                step=lambda current: sub | _pre(model, current) | _pre_limit(model, current),
            )

        if isinstance(f, Strict_Future):
            sub_future = eval_uncached(Future(f.formula))
            return {
                i
                for i, nxt in enumerate(model.next_state)
                if nxt is not None and nxt in sub_future
            }

        if isinstance(f, Global):
            sub = eval_rec(f.formula)

            def step(current: set[int]) -> set[int]:
                result = set()
                for i in universe:
                    nxt = model.next_state[i]
                    lnxt = model.limit_next[i]
                    if (i in sub
                            and (nxt is None or nxt in current)
                            and (lnxt is None or lnxt in current)):
                        result.add(i)
                return result

            return _greatest_fixpoint(universe, step)

        if isinstance(f, Strict_Global):
            sub_global = eval_uncached(Global(f.formula))

            result = set()
            for i, nxt in enumerate(model.next_state):
                # No strict future positions: vacuously true.
                if nxt is None:
                    result.add(i)
                elif nxt in sub_global:
                    result.add(i)

            return result

        if isinstance(f, Until):
            left = eval_rec(f.left_formula)
            right = eval_rec(f.right_formula)
            safe = _safe_limit_states(model, left)

            def step(current: set[int]) -> set[int]:
                return right | (left & _pre(model, current)) | (safe & _pre_limit(model, current))

            return _least_fixpoint(initial=right, step=step)

        if isinstance(f, Release):
            # φ R ψ := !(!φ U !ψ)
            not_left = Not(f.left_formula)
            not_right = Not(f.right_formula)
            dual_until = Until(not_left, not_right)
            return universe - eval_uncached(dual_until)

        raise TypeError(f"Unsupported formula type: {type(f)}")

    id_to_formula = {}
    return eval_rec(formula)