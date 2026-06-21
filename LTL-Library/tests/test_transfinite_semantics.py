import pytest

from ltl.formula import FormulaParser
from ltl.word import WordParser, Letter, Omega, Concatination


@pytest.fixture
def parser():
    return FormulaParser()


@pytest.fixture
def word_parser():
    return WordParser()


TRANSFINITE_TESTS = [
    # --------------------
    # atoms over one-letter words
    # --------------------
    ("p", "{p}", True),
    ("p", "{}", False),
    ("!p", "{}", True),
    ("!p", "{p}", False),

    # --------------------
    # finite concatenations
    # --------------------
    ("p", "{p}{q}", True),
    ("Xp", "{q}{p}", True),
    ("Xp", "{p}{q}", False),
    ("XXp", "{}{}{p}", True),
    ("XXp", "{}{p}", False),

    # --------------------
    # F / G over finite words
    # --------------------
    ("Fp", "{}{}{p}", True),
    ("Fp", "{}{}", False),
    ("Gp", "{p}{p}", True),
    ("Gp", "{p}{}", False),

    # --------------------
    # strict future / strict global over finite words
    # --------------------
    ("FSp", "{p}", False),
    ("FSp", "{}{p}", True),
    ("GSp", "{p}", True),
    ("GSp", "{}{p}{p}", True),
    ("GSp", "{}{p}{}", False),

    # --------------------
    # until over finite words
    # --------------------
    ("pUq", "{q}", True),
    ("pUq", "{p}{q}", True),
    ("pUq", "{p}{p}{q}", True),
    ("pUq", "{p}{p}", False),
    ("pUq", "{}{q}", False),

    # --------------------
    # release as dual of until
    # --------------------
    ("pRq", "{q}", True),
    ("pRq", "{p,q}", True),
    ("pRq", "{q}{q}", True),
    ("pRq", "{q}{p,q}", True),
    ("pRq", "{}", False),
    ("pRq", "{p}", False),
    ("pRq", "{q}{}", False),

    # --------------------
    # omega words
    # --------------------
    ("Gp", "({p})^omega", True),
    ("Gp", "({p}{p})^omega", True),
    ("Gp", "({p}{})^omega", False),
    ("Fp", "({})^omega", False),
    ("Fp", "({}{p})^omega", True),
    ("GFp", "({}{p})^omega", True),
    ("FGp", "({}{p})^omega", False),
    ("FGp", "{}({p})^omega", True),

    # --------------------
    # omega + omega
    # --------------------
    ("Fp", "({})^omega({p})^omega", True),
    ("Gp", "({p})^omega({p})^omega", True),
    ("Gp", "({p})^omega({})^omega", False),
    ("FGq", "({p})^omega({q})^omega", True),
    ("GFp", "({p})^omega({q})^omega", False),

    # --------------------
    # nested omega: omega^2-like representation
    # --------------------
    ("Gp", "(({p})^omega)^omega", True),
    ("Fp", "(({})^omega)^omega", False),
    ("GFp", "(({p})^omega)^omega", True),
    # --------------------
    # Until across omega limit: bug-catching tests
    # --------------------
    # q appears after the omega block, but p fails inside the block.
    # Therefore p U q must be False.
    ("pUq", "({p}{})^omega{q}", False),
    ("pUq", "({p}{r})^omega{q}", False),
    ("pUq", "({p}{p}{})^omega{q}", False),
    ("pUq", "({p}{r}{p})^omega{q}", False),
    ("pUq", "({p}{})^omega({q})^omega", False),
    ("pUq", "({p}{r})^omega({q})^omega", False),

    # Same bug, but with finite prefix before the omega block.
    ("pUq", "{p}({p}{})^omega{q}", False),
    ("pUq", "{p}{p}({p}{})^omega{q}", False),
    ("pUq", "{p}({p}{r})^omega{q}", False),

    # These are True: p holds everywhere before the q witness.
    ("pUq", "({p})^omega{q}", True),
    ("pUq", "({p}{p})^omega{q}", True),
    ("pUq", "{p}({p})^omega{q}", True),
    ("pUq", "({p})^omega({q})^omega", True),

    # q never appears.
    ("pUq", "({p})^omega", False),
    ("pUq", "({p})^omega({p})^omega", False),

    # q appears before the bad omega part, so these are True.
    ("pUq", "{q}({})^omega", True),
    ("pUq", "{p}{q}({})^omega", True),
    ("pUq", "{p}{p}{q}({})^omega", True),
    ("pUq", "{p}{q}({p}{})^omega", True),

    # q appears inside the omega block.
    ("pUq", "({p}{q})^omega", True),
    ("pUq", "({p}{p}{q})^omega", True),

    # First position before q is bad.
    ("pUq", "({}{q})^omega", False),
    ("pUq", "{r}({p})^omega{q}", False),

    # --------------------
    # Nested omega until tests
    # --------------------
    ("pUq", "(({p}{})^omega)^omega{q}", False),
    ("pUq", "(({p}{r})^omega)^omega{q}", False),
    ("pUq", "(({p})^omega)^omega{q}", True),
    ("pUq", "(({p})^omega)^omega", False),
    ("pUq", "(({p}{q})^omega)^omega", True),
    ("pUq", "(({}{q})^omega)^omega", False),

    # --------------------
    # Release across omega limit
    # --------------------
    ("pRq", "({q}{p,q})^omega{}", True),
    ("pRq", "({q}{q}{p,q})^omega{}", True),
    ("pRq", "{q}({q}{p,q})^omega{}", True),

    # q holds forever, so p R q is True.
    ("pRq", "({q})^omega", True),
    ("pRq", "({q})^omega({q})^omega", True),

    # q holds until p appears, including the p position.
    ("pRq", "({q})^omega{p,q}", True),
    ("pRq", "({q})^omega({p,q})^omega", True),

    # q fails before any valid release.
    ("pRq", "({q}{})^omega{p,q}", False),
    ("pRq", "({q}{r})^omega{p,q}", False),
    ("pRq", "{q}({q}{})^omega{p,q}", False),

    # p appears at the limit, but q does not hold there.
    ("pRq", "({q})^omega{p}", False),
    ("pRq", "({q})^omega({p})^omega", False),

    # p never appears and q eventually fails.
    ("pRq", "({q})^omega{}", False),
    ("pRq", "({q})^omega({})^omega", False),

    # --------------------
    # F / G sanity checks across limits
    # --------------------
    ("Fq", "({p})^omega{q}", True),
    ("Fq", "({p})^omega({q})^omega", True),
    ("Fq", "({p})^omega", False),

    ("Gq", "({q})^omega{q}", True),
    ("Gq", "({q})^omega({q})^omega", True),
    ("Gq", "({q})^omega{}", False),

    ("FGq", "({p})^omega({q})^omega", True),
    ("FGq", "({p})^omega{q}", True),
    ("FGq", "({p})^omega({q}{})^omega", False),

    ("GFq", "({p})^omega({q})^omega", True),
    ("GFq", "({q}{p})^omega", True),
    ("GFq", "({q})^omega({p})^omega", False),
]


@pytest.mark.parametrize("formula_string,word_string,expected", TRANSFINITE_TESTS)
def test_satisfies_transfinite(parser, word_parser, formula_string, word_string, expected):
    formula = parser.parse_string(formula_string)
    word = word_parser.parse_string(word_string)

    assert formula.satisfies_transfinite(word) == expected