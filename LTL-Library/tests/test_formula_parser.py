import pytest
from ltl.formula import FormulaParser


@pytest.fixture
def parser():
    return FormulaParser()


VALID_TESTS = [
    # basic
    ("p", "p"),
    ("Fp", "F(p)"),
    ("FSq", "FS(q)"),
    ("GXp", "G(X(p))"),
    ("GSXp", "GS(X(p))"),
    ("!p", "!(p)"),
    ("p&r", "(p) & (r)"),
    ("p|q", "(p) | (q)"),
    ("pUq", "(p) U (q)"),
    ("pRq", "(p) R (q)"),
    ("p&r|q", "((p) & (r)) | (q)"),
    ("Fp&Gq", "(F(p)) & (G(q))"),
    ("Fp|Xq", "(F(p)) | (X(q))"),
    ("Fp&GSq", "(F(p)) & (GS(q))"),
    ("pUFr", "(p) U (F(r))"),
    ("pRFq", "(p) R (F(q))"),
    ("!p&q", "(!(p)) & (q)"),
    # fully parenthesized
    ("(p&r)", "(p) & (r)"),
    ("((p&r)|q)", "((p) & (r)) | (q)"),
    ("(pU(Fq))", "(p) U (F(q))"),
    ("(pR(Fq))", "(p) R (F(q))"),
    ("((FS(p))&(G(q)))", "(FS(p)) & (G(q))"),
    ("((GS(p))&(F(q)))", "(GS(p)) & (F(q))"),
    ("((p|q)&r)", "((p) | (q)) & (r)"),
    ("(!(p)&(Xq))", "(!(p)) & (X(q))"),
    ("((F(p))U(G(q)))", "(F(p)) U (G(q))"),
    ("((F(p))R(G(q)))", "(F(p)) R (G(q))"),
    ("(((p&r)|q)&t)", "(((p) & (r)) | (q)) & (t)"),
    ("((p&(FSq))|((Gr)&(Xt)))", "((p) & (FS(q))) | ((G(r)) & (X(t)))"),
    ("((p&(GSq))|((Gr)&(Xt)))", "((p) & (GS(q))) | ((G(r)) & (X(t)))"),
    ("((pR(q))&(rUs))", "((p) R (q)) & ((r) U (s))"),
    # implies
    ("p=>q", "(p) -> (q)"),
    ("p=>Fq", "(p) -> (F(q))"),
    ("Fp=>q", "(F(p)) -> (q)"),
    ("Fp=>Gq", "(F(p)) -> (G(q))"),
    ("FSp=>GSq", "(FS(p)) -> (GS(q))"),
    ("p=>q&r", "(p) -> ((q) & (r))"),
    ("p&q=>r", "((p) & (q)) -> (r)"),
    ("p=>q|r", "(p) -> ((q) | (r))"),
    ("p|q=>r", "((p) | (q)) -> (r)"),
    ("p=>qUr", "(p) -> ((q) U (r))"),
    ("pRq=>s", "((p) R (q)) -> (s)"),
    ("(p=>q)", "(p) -> (q)"),
    ("((p&q)=>(r|s))", "((p) & (q)) -> ((r) | (s))"),
    ("((Fp)=>(Gq))", "(F(p)) -> (G(q))"),
    ("(p=>(q=>r))", "(p) -> ((q) -> (r))"),
    ("((p=>q)=>r)", "((p) -> (q)) -> (r)"),
    ("!p=>q", "(!(p)) -> (q)"),
    ("p=>!q", "(p) -> (!(q))"),
    ("Xp=>Fq", "(X(p)) -> (F(q))"),
    ("GS(p)=>FS(q)", "(GS(p)) -> (FS(q))"),
]

PARSE_ONLY_TESTS = [
    "(FS(p&r)&t)",
    "((FS(p&FSq&r))&t)",
    "((GS(p&q))&t)",
    "(((p&r)|q)U(F(t)))",
    "(((p&r)|q)R(F(t)))",
    "((!(p))|((Xq)&(Gr)))",
    "((F(Fp))&(G(!q)))",
    "((GS(Gp))&(F(!q)))",
    "(((pUq)&(r|s))|Ft)",
    "(((pRq)&(r|s))|Ft)",
    "((pUq)R(F(s)))",
    "((pRq)U(G(s)))",
    "((pRq)U(GS(s)))",
]

INVALID_TESTS = [
    "p&", "&p", "F", "R", "GS", "pR", "Rp",
    "(p&r", "(pRq", "p&&q", "pRRq", "p$q",
    "p=>", "=>p", "p==>q", "p=>=>q", "(p=>q", "p=>q=>",
]


@pytest.mark.parametrize("formula,expected", VALID_TESTS)
def test_parse_valid(parser, formula, expected):
    assert str(parser.parse_string(formula)) == expected


@pytest.mark.parametrize("formula", PARSE_ONLY_TESTS)
def test_parse_complex_no_exception(parser, formula):
    parser.parse_string(formula)


@pytest.mark.parametrize("formula", INVALID_TESTS)
def test_parse_invalid(parser, formula):
    with pytest.raises(Exception):
        parser.parse_string(formula)
