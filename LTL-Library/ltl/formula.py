from enum import Enum
from abc import ABC, abstractmethod
from .word import FiniteWord, OmegaWord, TransfiniteWord
from .transfinite_semantics import satisfies_transfinite

class LTLParseError(Exception):
    pass

class LTLSyntaxError(LTLParseError):
    pass

class LTLUnexpectedTokenError(LTLParseError):
    pass


class FormulaType(Enum):
    ATOM = 1
    TOP = 2
    BOT = 3
    NOT = 4
    AND = 5
    OR = 6
    IMPLIES = 7
    NEXT = 8
    FUTURE = 9
    STRICT_FUTURE = 10
    GLOBAL = 11
    STRICT_GLOBAL = 12
    UNTIL = 13
    RELEASE = 14


class Formula(ABC):
    def __init__(self, father=None):
        self.father: Formula = father

    def get_atomic_propositions(self) -> set[str]:
        return set()

    def satisfies(self, word) -> bool:
        if isinstance(word, FiniteWord):
            alive_ap = self._fresh_reduction_ap()
            reduced_formula = self.to_finite_reduction_formula(alive_ap)
            reduced_word = word.to_omega_reduction_word(alive_ap)
            return reduced_formula.satisfies(reduced_word)

        if not isinstance(word, OmegaWord):
            raise TypeError("Expected a FiniteWord or an OmegaWord")

        import spot
        aut = spot.translate(self.to_spot_string())
        word_str = word.to_spot_string(
            atomic_propositions=self.get_atomic_propositions()
        )
        spot_word = spot.parse_word(word_str, aut.get_dict())
        return not spot.product(aut, spot_word.as_automaton()).is_empty()

    @abstractmethod
    def is_valid(self):
        pass

    @abstractmethod
    def update_father(self, father):
        pass

    @abstractmethod
    def __str__(self):
        pass

    @abstractmethod
    def to_spot_string(self):
        pass

    @abstractmethod
    def to_finite_reduction_formula(self, alive_ap: str):
        pass

    def satisfies_transfinite(self, word: TransfiniteWord) -> bool:
        return satisfies_transfinite(self, word)

    def push_negations(self, negate: bool):
        pass

    def to_spot(self):
        import spot
        return spot.parse_formula(self.to_spot_string())
    
    def _fresh_reduction_ap(self, base: str = "alive_reduction_ap") -> str:
        """
        Return a fresh AP name that does not already occur in the formula.
        Usually this returns 'alive_reduction_ap'.
        If that already exists, returns 'alive_reduction_ap_1', etc.
        """
        aps = self.get_atomic_propositions()

        if base not in aps:
            return base

        i = 1
        while f"{base}_{i}" in aps:
            i += 1

        return f"{base}_{i}"


    @abstractmethod
    def to_finite_reduction_formula(self, alive_ap: str):
        pass


class BinaryOperator(Formula):
    def __init__(self, left_formula: Formula, right_formula: Formula, father=None):
        super().__init__(father)
        self.left_formula: Formula = left_formula
        self.right_formula: Formula = right_formula

    def update_father(self, father):
        self.father = father
        self.left_formula.update_father(self)
        self.right_formula.update_father(self)

    def is_valid(self):
        return (
            self.left_formula is not None and self.right_formula is not None
            and self.left_formula.is_valid() and self.right_formula.is_valid()
        )

    def get_atomic_propositions(self) -> set[str]:
        return self.left_formula.get_atomic_propositions() | self.right_formula.get_atomic_propositions()


class UnaryOperator(Formula):
    def __init__(self, formula: Formula, father=None):
        super().__init__(father)
        self.formula: Formula = formula

    def update_father(self, father: Formula):
        self.father = father
        self.formula.update_father(self)

    def is_valid(self):
        return self.formula is not None and self.formula.is_valid()

    def get_atomic_propositions(self) -> set[str]:
        return self.formula.get_atomic_propositions()


class Atom(Formula):
    def __init__(self, atomic_proposition, father=None):
        super().__init__(father)
        self.type = FormulaType.ATOM
        self.atomic_proposition = atomic_proposition

    def update_father(self, father):
        self.father = father

    def is_valid(self):
        return isinstance(self.atomic_proposition, str)

    def get_atomic_propositions(self) -> set[str]:
        return {self.atomic_proposition}
    
    def to_finite_reduction_formula(self, alive_ap: str):
        return Atom(self.atomic_proposition)

    def push_negations(self, negate):
        return Not(self) if negate else self

    def to_spot_string(self):
        return str(self.atomic_proposition)

    def __str__(self):
        return str(self.atomic_proposition)


class Not(UnaryOperator):
    def __init__(self, formula, father=None):
        super().__init__(formula, father)
        self.type = FormulaType.NOT

    def to_finite_reduction_formula(self, alive_ap: str):
        return Not(self.formula.to_finite_reduction_formula(alive_ap))

    def push_negations(self, negate):
        return self.formula.push_negations(not negate)

    def to_spot_string(self):
        return f"!({self.formula.to_spot_string()})"

    def __str__(self):
        return f"!({str(self.formula)})"


class And(BinaryOperator):
    def __init__(self, left_formula, right_formula, father=None):
        super().__init__(left_formula, right_formula, father)
        self.type = FormulaType.AND

    def to_finite_reduction_formula(self, alive_ap: str):
        return And(
            self.left_formula.to_finite_reduction_formula(alive_ap),
            self.right_formula.to_finite_reduction_formula(alive_ap)
        )

    def push_negations(self, negate):
        new_left = self.left_formula.push_negations(negate)
        new_right = self.right_formula.push_negations(negate)
        if negate:
            result = Or(new_left, new_right, self.father)
            new_left.father = result
            new_right.father = result
            return result
        else:
            self.left_formula = new_left
            self.right_formula = new_right
            self.left_formula.father = self
            self.right_formula.father = self
            return self

    def to_spot_string(self):
        return f"({self.left_formula.to_spot_string()}) & ({self.right_formula.to_spot_string()})"

    def __str__(self):
        return f"({str(self.left_formula)}) & ({str(self.right_formula)})"


class Or(BinaryOperator):
    def __init__(self, left_formula, right_formula, father=None):
        super().__init__(left_formula, right_formula, father)
        self.type = FormulaType.OR

    def to_finite_reduction_formula(self, alive_ap: str):
        return Or(
            self.left_formula.to_finite_reduction_formula(alive_ap),
            self.right_formula.to_finite_reduction_formula(alive_ap)
        )

    def push_negations(self, negate):
        new_left = self.left_formula.push_negations(negate)
        new_right = self.right_formula.push_negations(negate)
        if negate:
            result = And(new_left, new_right, self.father)
            new_left.father = result
            new_right.father = result
            return result
        else:
            self.left_formula = new_left
            self.right_formula = new_right
            self.left_formula.father = self
            self.right_formula.father = self
            return self

    def to_spot_string(self):
        return f"({self.left_formula.to_spot_string()}) | ({self.right_formula.to_spot_string()})"

    def __str__(self):
        return f"({str(self.left_formula)}) | ({str(self.right_formula)})"


class Implies(BinaryOperator):
    def __init__(self, left_formula, right_formula, father=None):
        super().__init__(left_formula, right_formula, father)
        self.type = FormulaType.IMPLIES

    def to_finite_reduction_formula(self, alive_ap: str):
        return Implies(
            self.left_formula.to_finite_reduction_formula(alive_ap),
            self.right_formula.to_finite_reduction_formula(alive_ap)
        )

    def push_negations(self, negate):
        new_left = self.left_formula.push_negations(False)
        new_right = self.right_formula.push_negations(negate)
        if negate:
            result = And(new_left, new_right, self.father)
            new_left.father = result
            new_right.father = result
            return result
        else:
            self.left_formula = new_left
            self.right_formula = new_right
            self.left_formula.father = self
            self.right_formula.father = self
            return self

    def to_spot_string(self):
        return f"({self.left_formula.to_spot_string()}) -> ({self.right_formula.to_spot_string()})"

    def __str__(self):
        return f"({str(self.left_formula)}) -> ({str(self.right_formula)})"


class Next(UnaryOperator):
    def __init__(self, formula, father=None):
        super().__init__(formula, father)
        self.type = FormulaType.NEXT

    def to_finite_reduction_formula(self, alive_ap: str):
        return Next(
            And(
                Atom(alive_ap),
                self.formula.to_finite_reduction_formula(alive_ap)
            )
        )

    def push_negations(self, negate):
        new_subformula = self.formula.push_negations(negate)
        new_subformula.father = self
        self.formula = new_subformula
        return self

    def to_spot_string(self):
        return f"X({self.formula.to_spot_string()})"

    def __str__(self):
        return f"X({str(self.formula)})"


class Future(UnaryOperator):
    def __init__(self, formula, father=None):
        super().__init__(formula, father)
        self.type = FormulaType.FUTURE

    def to_finite_reduction_formula(self, alive_ap: str):
        return Future(
            And(
                Atom(alive_ap),
                self.formula.to_finite_reduction_formula(alive_ap)
            )
        )

    def push_negations(self, negate):
        new_subformula = self.formula.push_negations(negate)
        if negate:
            result = Global(new_subformula, self.father)
            result.formula.father = result
            return result
        else:
            self.formula = new_subformula
            self.formula.father = self
            return self

    def to_spot_string(self):
        return f"F({self.formula.to_spot_string()})"

    def __str__(self):
        return f"F({str(self.formula)})"


class Strict_Future(UnaryOperator):
    def __init__(self, formula, father=None):
        super().__init__(formula, father)
        self.type = FormulaType.STRICT_FUTURE

    def to_finite_reduction_formula(self, alive_ap: str):
        return Next(
            Future(
                And(
                    Atom(alive_ap),
                    self.formula.to_finite_reduction_formula(alive_ap)
                )
            )
        )

    def push_negations(self, negate):
        new_subformula = self.formula.push_negations(negate)
        if negate:
            result = Strict_Global(new_subformula, self.father)
            result.formula.father = result
            return result
        else:
            self.formula = new_subformula
            self.formula.father = self
            return self

    def to_spot_string(self):
        return f"X(F({self.formula.to_spot_string()}))"

    def __str__(self):
        return f"FS({str(self.formula)})"


class Global(UnaryOperator):
    def __init__(self, formula, father=None):
        super().__init__(formula, father)
        self.type = FormulaType.GLOBAL

    def to_finite_reduction_formula(self, alive_ap: str):
        return Global(
            Implies(
                Atom(alive_ap),
                self.formula.to_finite_reduction_formula(alive_ap)
            )
        )

    def push_negations(self, negate):
        new_subformula = self.formula.push_negations(negate)
        if negate:
            result = Future(new_subformula, self.father)
            result.formula.father = result
            return result
        else:
            self.formula = new_subformula
            self.formula.father = self
            return self

    def to_spot_string(self):
        return f"G({self.formula.to_spot_string()})"

    def __str__(self):
        return f"G({str(self.formula)})"


class Strict_Global(UnaryOperator):
    def __init__(self, formula, father=None):
        super().__init__(formula, father)
        self.type = FormulaType.STRICT_GLOBAL

    def to_finite_reduction_formula(self, alive_ap: str):
        return Next(
            Global(
                Implies(
                    Atom(alive_ap),
                    self.formula.to_finite_reduction_formula(alive_ap)
                )
            )
        )

    def push_negations(self, negate):
        new_subformula = self.formula.push_negations(negate)
        if negate:
            result = Strict_Future(new_subformula, self.father)
            result.formula.father = result
            return result
        else:
            self.formula = new_subformula
            self.formula.father = self
            return self

    def to_spot_string(self):
        return f"X(G({self.formula.to_spot_string()}))"

    def __str__(self):
        return f"GS({str(self.formula)})"


class Until(BinaryOperator):
    def __init__(self, left_formula, right_formula, father=None):
        super().__init__(left_formula, right_formula, father)
        self.type = FormulaType.UNTIL

    def to_finite_reduction_formula(self, alive_ap: str):
        return Until(
            self.left_formula.to_finite_reduction_formula(alive_ap),
            And(
                Atom(alive_ap),
                self.right_formula.to_finite_reduction_formula(alive_ap)
            )
        )

    def push_negations(self, negate):
        new_left = self.left_formula.push_negations(negate)
        new_right = self.right_formula.push_negations(negate)
        if negate:
            result = Release(new_left, new_right, self.father)
            new_left.father = result
            new_right.father = result
            return result
        else:
            self.left_formula = new_left
            self.right_formula = new_right
            self.left_formula.father = self
            self.right_formula.father = self
            return self

    def to_spot_string(self):
        return f"({self.left_formula.to_spot_string()}) U ({self.right_formula.to_spot_string()})"

    def __str__(self):
        return f"({str(self.left_formula)}) U ({str(self.right_formula)})"


class Release(BinaryOperator):
    def __init__(self, left_formula, right_formula, father=None):
        super().__init__(left_formula, right_formula, father)
        self.type = FormulaType.RELEASE

    def to_finite_reduction_formula(self, alive_ap: str):
        # φ R ψ ≡ !(!φ U !ψ)
        return Not(
            Until(
                Not(self.left_formula),
                Not(self.right_formula)
            )
        ).to_finite_reduction_formula(alive_ap)

    def push_negations(self, negate):
        new_left = self.left_formula.push_negations(negate)
        new_right = self.right_formula.push_negations(negate)
        if negate:
            result = Until(new_left, new_right, self.father)
            new_left.father = result
            new_right.father = result
            return result
        else:
            self.left_formula = new_left
            self.right_formula = new_right
            self.left_formula.father = self
            self.right_formula.father = self
            return self

    def to_spot_string(self):
        return f"({self.left_formula.to_spot_string()}) R ({self.right_formula.to_spot_string()})"

    def __str__(self):
        return f"({str(self.left_formula)}) R ({str(self.right_formula)})"


class Top(Formula):
    """Logical constant True (top)."""
    def __init__(self, father=None):
        super().__init__(father)
        self.type = FormulaType.TOP

    def update_father(self, father):
        self.father = father

    def is_valid(self):
        return True

    def get_atomic_propositions(self) -> set[str]:
        return set()

    def to_finite_reduction_formula(self, alive_ap: str):
        return Top()

    def push_negations(self, negate: bool):
        return Bottom() if negate else self

    def to_spot_string(self):
        return "1"

    def __str__(self):
        return "TRUE"


class Bottom(Formula):
    """Logical constant False (bottom)."""
    def __init__(self, father=None):
        super().__init__(father)
        self.type = FormulaType.BOT

    def update_father(self, father):
        self.father = father

    def is_valid(self):
        return True

    def get_atomic_propositions(self) -> set[str]:
        return set()

    def to_finite_reduction_formula(self, alive_ap: str):
        return Bottom()

    def push_negations(self, negate: bool):
        return Top() if negate else self

    def to_spot_string(self):
        return "0"

    def __str__(self):
        return "FALSE"


class FormulaParser:
    def __init__(self):
        pass

    def tokenize(self, input_string):
        input_string = self._split_string(input_string)
        current_index = 0
        open_parentheses_indices = []
        while current_index < len(input_string):
            if input_string[current_index] == ')':
                i = open_parentheses_indices.pop()
                j = current_index
                sub = input_string[i + 1:j]
                del input_string[i:j + 1]
                input_string.insert(i, sub)
                current_index = i + 1
            else:
                if input_string[current_index] == '(':
                    open_parentheses_indices.append(current_index)
                current_index += 1
        return input_string

    def parse_tokens(self, token_list):
        def parse_unary(i, j):
            if i >= j:
                raise ValueError(f"Input is not valid i > j: {i} >= {j}")
            elif isinstance(token_list[i], list):
                return self.parse_tokens(token_list[i])
            elif token_list[i] == 'F':
                return Future(parse_unary(i + 1, j))
            elif token_list[i] == 'FS':
                return Strict_Future(parse_unary(i + 1, j))
            elif token_list[i] == 'G':
                return Global(parse_unary(i + 1, j))
            elif token_list[i] == 'GS':
                return Strict_Global(parse_unary(i + 1, j))
            elif token_list[i] == 'X':
                return Next(parse_unary(i + 1, j))
            elif token_list[i] == '!':
                return Not(parse_unary(i + 1, j))
            elif token_list[i] == 'TRUE':
                return Top()
            elif token_list[i] == 'FALSE':
                return Bottom()
            elif isinstance(token_list[i], str) and token_list[i].islower():
                return Atom(token_list[i])
            else:
                raise SyntaxError(f'the char {token_list[i]} is not valid')

        rel = self._last_index_from_level(token_list, ('=>', '|', '&', {'R', 'U'}))
        if rel == -1:
            return parse_unary(0, len(token_list))
        elif token_list[rel] == '=>':
            return Implies(self.parse_tokens(token_list[:rel]), self.parse_tokens(token_list[rel + 1:]))
        elif token_list[rel] == '|':
            return Or(self.parse_tokens(token_list[:rel]), self.parse_tokens(token_list[rel + 1:]))
        elif token_list[rel] == '&':
            return And(self.parse_tokens(token_list[:rel]), self.parse_tokens(token_list[rel + 1:]))
        elif token_list[rel] == 'R':
            return Release(self.parse_tokens(token_list[:rel]), self.parse_tokens(token_list[rel + 1:]))
        elif token_list[rel] == 'U':
            return Until(self.parse_tokens(token_list[:rel]), self.parse_tokens(token_list[rel + 1:]))

    def parse_string(self, input_string):
        clean = input_string.replace(' ', '')
        tokens = self.tokenize(clean)
        formula = self.parse_tokens(tokens)
        if not formula.is_valid():
            raise SyntaxError('Formula not valid')
        formula.update_father(None)
        return formula

    def _split_string(self, s):
        result = []
        buffer_lower = ""
        while s:
            if s[0].islower() or (buffer_lower and (s[0] == '_' or s[0].isdigit())):
                buffer_lower += s[0]
                s = s[1:]
            else:
                if buffer_lower:
                    result.append(buffer_lower)
                    buffer_lower = ""
                elif s.startswith('FALSE'):
                    result.append('FALSE')
                    s = s[5:]
                    continue
                elif s.startswith('TRUE'):
                    result.append('TRUE')
                    s = s[4:]
                    continue
                if s.startswith('FS'):
                    result.append('FS')
                    s = s[2:]
                elif s.startswith('GS'):
                    result.append('GS')
                    s = s[2:]
                elif s.startswith('=>'):
                    result.append('=>')
                    s = s[2:]
                elif s[0] in {'R', 'U', 'F', 'G', 'X', '&', '|', '!', '(', ')'}:
                    result.append(s[0])
                    s = s[1:]
                else:
                    raise LTLSyntaxError(f"Invalid character '{s[0]}' at position")
        if buffer_lower:
            result.append(buffer_lower)
        return result

    def _last_index_from_set(self, lst, s: set[str]):
        index = -1
        for i, x in enumerate(lst):
            if not isinstance(x, list) and x in s:
                index = i
        return index

    def _last_index_from_level(self, lst, t: tuple):
        for x in t:
            result = self._last_index_from_set(lst, x) if isinstance(x, set) else self._last_index_from_set(lst, {x})
            if result != -1:
                return result
        return -1
