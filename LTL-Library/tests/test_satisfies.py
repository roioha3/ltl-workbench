import pytest
from ltl.formula import FormulaParser
from ltl.word import OmegaWord, FiniteWord


@pytest.fixture
def parser():
    return FormulaParser()


def make_word(prefix_letters, cycle_letters):
    return OmegaWord(
        FiniteWord([set(l) for l in prefix_letters]),
        FiniteWord([set(l) for l in cycle_letters]),
    )


SATISFIES_TESTS = [
    # atom
    ("p", [],       [["p"]],      True),
    ("p", [],       [[]],         False),
    ("p", [["p"]],  [[]],         True),
    ("p", [[]],     [["p"]],      False),
    # G (globally)
    ("Gp", [],       [["p"]],     True),
    ("Gp", [],       [[]],        False),
    ("Gp", [["p"]],  [["p"]],    True),
    ("Gp", [["p"]],  [[]],        False),
    ("Gp", [],       [["p","q"]], True),
    # F (eventually)
    ("Fp", [],    [["p"]], True),
    ("Fp", [],    [[]],    False),
    ("Fp", [[]], [["p"]], True),
    ("Fp", [[]], [[]],    False),
    # X (next)
    ("Xp", [],       [["p"]],        True),
    ("Xp", [],       [[]],           False),
    ("Xp", [[]],     [["p"]],        True),
    ("Xp", [["p"]],  [[]],           False),
    ("Xp", [],       [[], ["p"]],    True),
    # U (until)
    ("pUq", [],           [["q"]],       True),
    ("pUq", [["p"]],      [["q"]],       True),
    ("pUq", [["p","q"]],  [["q"]],       True),
    ("pUq", [],           [["p"]],       False),
    ("pUq", [[]],         [["q"]],       False),
    ("pUq", [],           [["p"],["q"]], True),
    # R (release)
    ("pRq", [],           [["q"]],        True),
    ("pRq", [],           [["p","q"]],    True),
    ("pRq", [["p","q"]],  [[]],           True),
    ("pRq", [],           [[]],           False),
    ("pRq", [["q"]],      [[]],           False),
    # compound formulas
    ("G(p=>Xq)", [],    [["p","q"]],    True),
    ("G(p=>Xq)", [],    [[]],           True),
    ("G(p=>Xq)", [],    [["p"],[]],     False),
    ("FGp",      [[]],  [["p"]],        True),
    ("FGp",      [],    [[]],           False),
    ("GFp",      [],    [[], ["p"]],    True),
    ("GFp",      [],    [[]],           False),
    ("p&q",      [],    [["p","q"]],    True),
    ("p&q",      [],    [["p"]],        False),
    ("p|q",      [],    [[]],           False),
    ("p|q",      [],    [["q"]],        True),
]


@pytest.mark.parametrize("formula_string,prefix,cycle,expected", SATISFIES_TESTS)
def test_satisfies(parser, formula_string, prefix, cycle, expected):
    formula = parser.parse_string(formula_string)
    word = make_word(prefix, cycle)
    assert formula.satisfies(word) == expected

FINITE_SATISFIES_TESTS = [
    # --------------------
    # atom
    # --------------------
    ("p", [["p"]], True),
    ("p", [[]], False),
    ("p", [["p"], []], True),
    ("p", [[], ["p"]], False),

    # --------------------
    # negation
    # --------------------
    ("!p", [[]], True),
    ("!p", [["p"]], False),
    ("!p", [[], ["p"]], True),
    ("!p", [["p"], []], False),

    # --------------------
    # conjunction / disjunction
    # --------------------
    ("p&q", [["p", "q"]], True),
    ("p&q", [["p"]], False),
    ("p&q", [["q"]], False),
    ("p&q", [[]], False),

    ("p|q", [["p"]], True),
    ("p|q", [["q"]], True),
    ("p|q", [["p", "q"]], True),
    ("p|q", [[]], False),

    # --------------------
    # implication
    # --------------------
    ("p=>q", [["p", "q"]], True),
    ("p=>q", [["p"]], False),
    ("p=>q", [["q"]], True),
    ("p=>q", [[]], True),

    # --------------------
    # X: next must stay inside the finite word
    # --------------------
    ("Xp", [["p"]], False),          # no next position
    ("Xp", [[], ["p"]], True),
    ("Xp", [[], []], False),
    ("Xp", [["p"], []], False),
    ("Xp", [["q"], ["p"]], True),
    ("Xp", [["p"], ["q"]], False),

    # nested X
    ("XXp", [[], ["p"]], False),     # only one next step exists
    ("XXp", [[], [], ["p"]], True),
    ("XXp", [[], [], []], False),
    ("XXp", [["p"], [], ["p"]], True),

    # --------------------
    # F: eventually inside the finite word
    # --------------------
    ("Fp", [["p"]], True),
    ("Fp", [[]], False),
    ("Fp", [[], ["p"]], True),
    ("Fp", [[], [], ["p"]], True),
    ("Fp", [[], [], []], False),
    ("Fp", [["q"], ["r"], ["p"]], True),

    # --------------------
    # G: globally only over finite positions
    # --------------------
    ("Gp", [["p"]], True),
    ("Gp", [[]], False),
    ("Gp", [["p"], ["p"]], True),
    ("Gp", [["p"], []], False),
    ("Gp", [[], ["p"]], False),
    ("Gp", [["p", "q"], ["p"]], True),

    # --------------------
    # FS: strict future, so current position does not count
    # --------------------
    ("FSp", [["p"]], False),          # no strict future position
    ("FSp", [[], ["p"]], True),
    ("FSp", [["p"], []], False),
    ("FSp", [["p"], ["q"], ["p"]], True),
    ("FSp", [["p"], ["q"]], False),

    # --------------------
    # GS: strict globally, only after current position
    # vacuously true if there is no future position
    # --------------------
    ("GSp", [["p"]], True),
    ("GSp", [[]], True),
    ("GSp", [[], ["p"]], True),
    ("GSp", [["p"], ["p"]], True),
    ("GSp", [["p"], []], False),
    ("GSp", [[], ["p"], ["p"]], True),
    ("GSp", [[], ["p"], []], False),

    # --------------------
    # U: until witness must be inside the finite word
    # --------------------
    ("pUq", [["q"]], True),
    ("pUq", [["p", "q"]], True),
    ("pUq", [["p"], ["q"]], True),
    ("pUq", [["p"], ["p"], ["q"]], True),
    ("pUq", [["p"]], False),          # no q before end
    ("pUq", [["p"], ["p"]], False),
    ("pUq", [[], ["q"]], False),      # p fails before q
    ("pUq", [["p"], [], ["q"]], False),

    # --------------------
    # R: release on finite words
    # p R q means q must hold until and including a possible p position;
    # if p never appears, q must hold until the finite end.
    # --------------------
    ("pRq", [["q"]], True),
    ("pRq", [["p", "q"]], True),
    ("pRq", [["q"], ["q"]], True),
    ("pRq", [["q"], ["p", "q"]], True),
    ("pRq", [[]], False),
    ("pRq", [["p"]], False),
    ("pRq", [["q"], []], False),
    ("pRq", [["q"], ["p"]], False),

    # --------------------
    # compound formulas
    # --------------------
    ("G(p=>Fq)", [["p"], ["q"]], True),
    ("G(p=>Fq)", [["p"], []], False),
    ("G(p=>Fq)", [[], ["p"], ["q"]], True),
    ("G(p=>Fq)", [[], ["p"], []], False),

    ("G(p=>Xq)", [["p"], ["q"]], True),
    ("G(p=>Xq)", [["p"]], False),     # p at last position needs next q
    ("G(p=>Xq)", [[], ["p"], ["q"]], True),
    ("G(p=>Xq)", [[], ["p"]], False),
    ("G(p=>Xq)", [["q"], ["q"]], True),

    ("FGp", [[], ["p"], ["p"]], True),
    ("FGp", [[], ["p"], []], False),
    ("FGp", [["p"], ["p"]], True),
    ("FGp", [[], []], False),

    ("GFp", [["p"], [], ["p"]], True),   # every position has a future p within the word
    ("GFp", [["p"], ["p"]], True),
    ("GFp", [["p"], []], False),         # pos 1 has no future p
    ("GFp", [[], ["p"]], True),          # pos 0 finds p at pos 1; pos 1 finds p at pos 1

    # --------------------
    # alive_reduction_ap should be usable as a normal AP too
    # The implementation should create alive_reduction_ap_1 internally.
    # --------------------
    ("alive_reduction_ap", [["alive_reduction_ap"]], True),
    ("alive_reduction_ap", [[]], False),
    ("Xalive_reduction_ap", [[], ["alive_reduction_ap"]], True),
    ("Falive_reduction_ap", [[], ["alive_reduction_ap"]], True),
]


@pytest.mark.parametrize("formula_string,letters,expected", FINITE_SATISFIES_TESTS)
def test_satisfies_finite_words(parser, formula_string, letters, expected):
    formula = parser.parse_string(formula_string)
    word = FiniteWord([set(l) for l in letters])
    assert formula.satisfies(word) == expected