import pytest
from ltl.word import WordParser


@pytest.fixture
def parser():
    return WordParser()


VALID_INPUTS = [
    "{a}", "{b}", "{ab}", "{a,b}", "{p,q}", "{x,y,z}", "{abc,def}", "{a,bc,def}",
    "{a}^omega", "{a}^ω", "{b}^omega", "{b}^ω", "{a,b}^omega", "{p,q}^ω",
    "({a})", "({b})", "({a,b})", "({a})^omega", "({a})^ω", "({a,b})^omega",
    "{a}{b}", "{a}{b}{c}", "{a,b}{c,d}", "{p}{q}{r}{s}",
    "{a}{b}^omega", "{a}{b}^ω",
    "{a}({b})", "{a}({b})^omega",
    "{a}({b}{c})", "{a}({b}{c})^omega", "{a}({b}{c})^ω",
    "({a}{b})", "({a}{b})^omega", "({a}{b})^ω",
    "({a}{b}{c})^omega", "({a,b}{c,d})^omega",
    "(({a}))", "((({a})))", "(({a}{b}))", "((({a}{b})))^omega",
    "({a}^omega)^omega", "({a}^ω)^ω",
    "{a}({b}^omega)^omega", "{a,b}({a,b,c}^omega)^omega",
    "({a,b}{c})^ω",
    "{x}({y})({z})", "{x}({y})({z})^ω",
    "({x})({y})({z})", "({x})(({y}))({z})",
    "({x}{y})({z})", "({x}{y})({z})^omega", "({x}{y})(({z})^omega)",
]

INVALID_INPUTS = [
    "", "abc", "^omega", "^ω", ")", "(", "()", ")( ",
    "{A}", "{a,B}",
    "{!}", "{a,!}",
    "{a}x", "x{a}",
    "{a})", "({a}", "({a}))", "(({a})",
    "{a}^omeg", "{a}^^omega",
]


@pytest.mark.parametrize("input_string", VALID_INPUTS)
def test_parse_valid(parser, input_string):
    parser.parse_string(input_string)


@pytest.mark.parametrize("input_string", INVALID_INPUTS)
def test_parse_invalid(parser, input_string):
    with pytest.raises(Exception):
        parser.parse_string(input_string)
