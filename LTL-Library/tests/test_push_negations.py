import pytest
from ltl.formula import FormulaParser


@pytest.fixture
def parser():
    return FormulaParser()


PUSH_NEGATION_TESTS = [
    # atoms
    ("p",   False, "p"),
    ("p",   True,  "!(p)"),
    ("!p",  False, "!(p)"),
    ("!p",  True,  "p"),
    # boolean
    ("p&q", False, "(p) & (q)"),
    ("p&q", True,  "(!(p)) | (!(q))"),
    ("p|q", False, "(p) | (q)"),
    ("p|q", True,  "(!(p)) & (!(q))"),
    # temporal unary
    ("Fp",  False, "F(p)"),
    ("Fp",  True,  "G(!(p))"),
    ("Gp",  False, "G(p)"),
    ("Gp",  True,  "F(!(p))"),
    ("FSp", False, "FS(p)"),
    ("FSp", True,  "GS(!(p))"),
    ("GSp", False, "GS(p)"),
    ("GSp", True,  "FS(!(p))"),
    ("Xp",  False, "X(p)"),
    ("Xp",  True,  "X(!(p))"),
    # until / release
    ("pUq", False, "(p) U (q)"),
    ("pUq", True,  "(!(p)) R (!(q))"),
    ("pRq", False, "(p) R (q)"),
    ("pRq", True,  "(!(p)) U (!(q))"),
    # negated compounds
    ("!(p&q)",  False, "(!(p)) | (!(q))"),
    ("!(p|q)",  False, "(!(p)) & (!(q))"),
    ("!(Fp)",   False, "G(!(p))"),
    ("!(Gp)",   False, "F(!(p))"),
    ("!(FSp)",  False, "GS(!(p))"),
    ("!(GSp)",  False, "FS(!(p))"),
    ("!(Xp)",   False, "X(!(p))"),
    ("!(pUq)",  False, "(!(p)) R (!(q))"),
    ("!(pRq)",  False, "(!(p)) U (!(q))"),
    # nested boolean + temporal
    ("!(p&Fq)",    False, "(!(p)) | (G(!(q)))"),
    ("!(p|Gq)",    False, "(!(p)) & (F(!(q)))"),
    ("!(FS(p&q))", False, "GS((!(p)) | (!(q)))"),
    ("!(GS(p|q))", False, "FS((!(p)) & (!(q)))"),
    ("!((pUq)&Fr)",  False, "((!(p)) R (!(q))) | (G(!(r)))"),
    ("!((pRq)|GSr)", False, "((!(p)) U (!(q))) & (FS(!(r)))"),
    # double / triple negation
    ("!!p",  False, "p"),
    ("!!!p", False, "!(p)"),
    # more nested
    ("!((p&q)|(r&s))", False, "((!(p)) | (!(q))) & ((!(r)) | (!(s)))"),
    ("!((p|q)&(r|s))", False, "((!(p)) & (!(q))) | ((!(r)) & (!(s)))"),
    ("!(F(pUq))",      False, "G((!(p)) R (!(q)))"),
    ("!(G(pRq))",      False, "F((!(p)) U (!(q)))"),
    ("!(FS(pUq))",     False, "GS((!(p)) R (!(q)))"),
    ("!(GS(pRq))",     False, "FS((!(p)) U (!(q)))"),
    # negate=True on complex formulas
    ("(p&q)|Fr",     True, "((!(p)) | (!(q))) & (G(!(r)))"),
    ("(p|q)&Gr",     True, "((!(p)) & (!(q))) | (F(!(r)))"),
    ("(pUq)&(rRs)",  True, "((!(p)) R (!(q))) | ((!(r)) U (!(s)))"),
    ("FS(p&Gq)",     True, "GS((!(p)) | (F(!(q))))"),
    ("GS(p|Fq)",     True, "FS((!(p)) & (G(!(q))))"),
]


@pytest.mark.parametrize("formula_string,negate,expected", PUSH_NEGATION_TESTS)
def test_push_negations(parser, formula_string, negate, expected):
    formula = parser.parse_string(formula_string)
    result = formula.push_negations(negate)
    if result is not None:
        result.father = None
    assert str(result) == expected
