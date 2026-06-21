from ltl.automata import DeterministicOrdinalAutomaton
from ltl.word import Letter, Omega, Concatination


def test_accepts_p_omega():
    aut = DeterministicOrdinalAutomaton(
        states={"good", "bad", "accept"},
        initial_state="good",
        accepting_states={"accept"},
        delta={
            ("good", frozenset({"p"})): "good",
            ("good", frozenset()): "bad",

            ("bad", frozenset({"p"})): "bad",
            ("bad", frozenset()): "bad",

            ("accept", frozenset({"p"})): "accept",
            ("accept", frozenset()): "accept",
        },
        limit_delta={
            frozenset({"good"}): "accept",
            frozenset({"bad"}): "bad",
            frozenset({"accept"}): "accept",
        },
    )

    word = Omega(Letter({"p"}))

    assert aut.accepts(word) is True


def test_rejects_empty_omega():
    aut = DeterministicOrdinalAutomaton(
        states={"good", "bad", "accept"},
        initial_state="good",
        accepting_states={"accept"},
        delta={
            ("good", frozenset({"p"})): "good",
            ("good", frozenset()): "bad",

            ("bad", frozenset({"p"})): "bad",
            ("bad", frozenset()): "bad",

            ("accept", frozenset({"p"})): "accept",
            ("accept", frozenset()): "accept",
        },
        limit_delta={
            frozenset({"good"}): "accept",
            frozenset({"bad"}): "bad",
            frozenset({"accept"}): "accept",
        },
    )

    word = Omega(Letter(set()))

    assert aut.accepts(word) is False


def test_accepts_omega_plus_omega():
    aut = DeterministicOrdinalAutomaton(
        states={"start", "seen_p_limit", "seen_q_limit", "bad"},
        initial_state="start",
        accepting_states={"seen_q_limit"},
        delta={
            ("start", frozenset({"p"})): "start",
            ("start", frozenset({"q"})): "bad",
            ("start", frozenset()): "bad",

            ("seen_p_limit", frozenset({"q"})): "seen_p_limit",
            ("seen_p_limit", frozenset({"p"})): "bad",
            ("seen_p_limit", frozenset()): "bad",

            ("seen_q_limit", frozenset({"p"})): "seen_q_limit",
            ("seen_q_limit", frozenset({"q"})): "seen_q_limit",
            ("seen_q_limit", frozenset()): "seen_q_limit",

            ("bad", frozenset({"p"})): "bad",
            ("bad", frozenset({"q"})): "bad",
            ("bad", frozenset()): "bad",
        },
        limit_delta={
            frozenset({"start"}): "seen_p_limit",
            frozenset({"seen_p_limit"}): "seen_q_limit",
            frozenset({"seen_q_limit"}): "seen_q_limit",
            frozenset({"bad"}): "bad",
        },
    )

    word = Concatination(
        Omega(Letter({"p"})),
        Omega(Letter({"q"})),
    )

    assert aut.accepts(word) is True