from __future__ import annotations

from dataclasses import dataclass
from typing import FrozenSet, Iterable

from .word import Word, FiniteWord, TransfiniteWord, Letter, Concatination, Omega


State = str
LetterSet = FrozenSet[str]


@dataclass(frozen=True)
class RunResult:
    """
    The result of running an ordinal automaton on a word.

    end_state:
        The state reached after reading the whole ordinal word.

    cofinal_states:
        For an omega segment u^ω, these are the states that appear
        cofinally before the limit.
    """
    end_state: State
    cofinal_states: FrozenSet[State]


class DeterministicOrdinalAutomaton:
    """
    Deterministic ordinal automaton.

    It has two transition functions:

    1. Successor transition:
        delta(q, sigma) = q'

    2. Limit transition:
        limit_delta(S) = q

       where S is the set of states that appear cofinally before the limit.

    Acceptance:
        A word is accepted iff the final state after reading the whole
        ordinal word is in accepting_states.
    """

    def __init__(
        self,
        states: set[State],
        initial_state: State,
        accepting_states: set[State],
        delta: dict[tuple[State, LetterSet], State],
        limit_delta: dict[FrozenSet[State], State],
    ):
        self.states = states
        self.initial_state = initial_state
        self.accepting_states = accepting_states
        self.delta = delta
        self.limit_delta = limit_delta

        self._validate()

    def _validate(self) -> None:
        if self.initial_state not in self.states:
            raise ValueError(f"Initial state {self.initial_state} is not in states.")

        if not self.accepting_states <= self.states:
            missing = self.accepting_states - self.states
            raise ValueError(f"Accepting states not in states: {missing}")

        for (q, _letter), q_next in self.delta.items():
            if q not in self.states:
                raise ValueError(f"Transition source {q} is not in states.")
            if q_next not in self.states:
                raise ValueError(f"Transition target {q_next} is not in states.")

        for cofinal, q_limit in self.limit_delta.items():
            if not set(cofinal) <= self.states:
                raise ValueError(
                    f"Limit transition source contains unknown states: {set(cofinal) - self.states}"
                )
            if q_limit not in self.states:
                raise ValueError(f"Limit transition target {q_limit} is not in states.")

    def step(self, state: State, letter: set[str]) -> State:
        key = (state, frozenset(letter))

        if key not in self.delta:
            raise ValueError(f"Missing successor transition for {key}.")

        return self.delta[key]

    def limit_step(self, cofinal_states: Iterable[State]) -> State:
        key = frozenset(cofinal_states)

        if key not in self.limit_delta:
            raise ValueError(f"Missing limit transition for cofinal states {set(key)}.")

        return self.limit_delta[key]

    def accepts(self, word: Word) -> bool:
        result = self.run(word, self.initial_state)
        return result.end_state in self.accepting_states

    def run(self, word: Word, start_state: State | None = None) -> RunResult:
        if start_state is None:
            start_state = self.initial_state

        if start_state not in self.states:
            raise ValueError(f"Start state {start_state} is not in states.")

        if isinstance(word, FiniteWord):
            return self._run_finite_word(word, start_state)

        if isinstance(word, Letter):
            return self._run_letter(word, start_state)

        if isinstance(word, Concatination):
            return self._run_concatination(word, start_state)

        if isinstance(word, Omega):
            return self._run_omega(word, start_state)

        raise TypeError(f"Unsupported word type: {type(word)}")

    def _run_letter(self, word: Letter, start_state: State) -> RunResult:
        end_state = self.step(start_state, word.letter)

        return RunResult(
            end_state=end_state,
            cofinal_states=frozenset(),
        )

    def _run_finite_word(self, word: FiniteWord, start_state: State) -> RunResult:
        state = start_state

        for letter in word.word:
            state = self.step(state, letter)

        return RunResult(
            end_state=state,
            cofinal_states=frozenset(),
        )

    def _run_concatination(
        self,
        word: Concatination,
        start_state: State,
    ) -> RunResult:
        left_result = self.run(word.left_word, start_state)
        right_result = self.run(word.right_word, left_result.end_state)

        return RunResult(
            end_state=right_result.end_state,
            cofinal_states=right_result.cofinal_states,
        )

    def _run_omega(self, word: Omega, start_state: State) -> RunResult:
        """
        Run on u^ω.

        Important:
            u does NOT have to be finite.

        This supports things like:

            ({p})^ω
            (({p})^ω)^ω
            ({p})^ω · ({q})^ω

        Algorithm:
            q0 = start_state
            q1 = run(u, q0)
            q2 = run(u, q1)
            ...

        Since the state space is finite, the sequence q0, q1, q2, ...
        eventually repeats. The cycle states are the cofinal states before
        the omega-limit.
        """
        seen: dict[State, int] = {}
        order: list[State] = []

        state = start_state

        while state not in seen:
            seen[state] = len(order)
            order.append(state)

            block_result = self.run(word.word, state)
            state = block_result.end_state

        cycle_start = seen[state]
        cofinal_states = frozenset(order[cycle_start:])

        limit_state = self.limit_step(cofinal_states)

        return RunResult(
            end_state=limit_state,
            cofinal_states=cofinal_states,
        )