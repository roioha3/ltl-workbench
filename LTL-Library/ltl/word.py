from abc import ABC, abstractmethod
import re


class Word(ABC):
    def __init__(self):
        super().__init__()

    @abstractmethod
    def __str__(self):
        pass


class TransfiniteWord(Word):
    def __init__(self):
        super().__init__()

    @abstractmethod
    def _is_finite_word(self):
        pass

    @abstractmethod
    def convert_to_finite(self):
        pass

    @abstractmethod
    def _is_omega_word(self):
        pass

    def accepts_by(self, automaton) -> bool:
        return automaton.accepts(self)

    @abstractmethod
    def __str__(self):
        pass


class Letter(TransfiniteWord):
    def __init__(self, letter: set):
        super().__init__()
        self.letter = letter

    def _is_finite_word(self):
        return True

    def convert_to_finite(self):
        return FiniteWord([self.letter])

    def _is_omega_word(self):
        return False

    def __str__(self):
        return str(self.letter)


class Concatination(TransfiniteWord):
    def __init__(self, left_word: TransfiniteWord, right_word: TransfiniteWord):
        super().__init__()
        self.left_word = left_word
        self.right_word = right_word

    def _is_finite_word(self):
        return self.left_word._is_finite_word() and self.right_word._is_finite_word()

    def convert_to_finite(self):
        if not self._is_finite_word():
            raise ValueError("The word is not finite.")

        return FiniteWord(
            self.left_word.convert_to_finite().word
            + self.right_word.convert_to_finite().word
        )

    def _is_omega_word(self):
        return self.left_word._is_finite_word() and self.right_word._is_omega_word()

    def __str__(self):
        return f"{self.left_word}·{self.right_word}"


class Omega(TransfiniteWord):
    def __init__(self, word: TransfiniteWord):
        super().__init__()
        self.word = word

    def _is_finite_word(self):
        return False

    def convert_to_finite(self):
        raise ValueError('The word is not finite.')

    def _is_omega_word(self):
        return self.word._is_finite_word()

    def __str__(self):
        return f"({self.word})^ω"


class FiniteWord(Word):
    def __init__(self, word: list[set]):
        self.word = word

    def to_omega_reduction_word(self, alive_ap: str = "alive_reduction_ap") -> "OmegaWord":
        prefix = FiniteWord([
            set(letter) | {alive_ap}
            for letter in self.word
        ])

        period = FiniteWord([set()])

        return OmegaWord(prefix=prefix, period=period)

    def _is_finite_word(self):
        return True

    def convert_to_finite(self):
        return self

    def _is_omega_word(self):
        return False

    def to_transfinite_word(self) -> TransfiniteWord:
        if not self.word:
            raise ValueError("Cannot convert empty FiniteWord to TransfiniteWord.")

        current: TransfiniteWord = Letter(set(self.word[0]))

        for letter in self.word[1:]:
            current = Concatination(current, Letter(set(letter)))

        return current

    def __str__(self):
        return "".join(str(l) for l in self.word)


class OmegaWord(Word):
    def __init__(self, prefix: FiniteWord, period: FiniteWord):
        super().__init__()
        if not period.word:
            raise ValueError("Period of an omega word cannot be empty.")
        self.prefix = prefix
        self.period = period

    def to_spot_string(self, atomic_propositions: set[str] | None = None) -> str:
        word_aps: set[str] = set()
        for letter in self.prefix.word:
            word_aps |= letter
        for letter in self.period.word:
            word_aps |= letter

        all_aps_sorted = sorted(word_aps | (atomic_propositions or set()))

        if not all_aps_sorted:
            raise ValueError(
                "Cannot convert to spot word: no atomic propositions found. "
                "Pass atomic_propositions to specify the alphabet."
            )

        def letter_to_formula(letter: set[str]) -> str:
            return " & ".join(ap if ap in letter else f"!{ap}" for ap in all_aps_sorted)

        cycle_str = "; ".join(letter_to_formula(l) for l in self.period.word)

        if self.prefix.word:
            prefix_str = "; ".join(letter_to_formula(l) for l in self.prefix.word)
            return f"{prefix_str}; cycle{{{cycle_str}}}"
        else:
            return f"cycle{{{cycle_str}}}"

    def to_spot(self, atomic_propositions: set[str] | None = None):
        import spot
        return spot.parse_word(self.to_spot_string(atomic_propositions))

    def __str__(self):
        return f"{self.prefix}; cycle{{{self.period}}}"


class WordParser:
    def __init__(self):
        pass

    def parse_string(self, input_string):
        tokens = self.tokenize(input_string)
        if self._detect_syntax_error_in_tokens(tokens):
            raise SyntaxError('input not valid!')
        return self.parse_tokens(tokens)

    def parse_tokens(self, tokens):
        current_word = None
        while len(tokens) >= 2:
            if tokens[1] == '^ω' or tokens[1] == '^omega':
                word = Omega(self.parse_tokens(tokens[0] if isinstance(tokens[0], list) else [tokens[0]]))
                current_word = Concatination(current_word, word) if current_word else word
                tokens = tokens[2:]
            elif isinstance(tokens[0], set):
                word = Letter(tokens[0])
                current_word = Concatination(current_word, word) if current_word else word
                tokens = tokens[1:]
            elif isinstance(tokens[0], list):
                word = self.parse_tokens(tokens[0])
                current_word = Concatination(current_word, word) if current_word else word
                tokens = tokens[1:]
            else:
                raise SyntaxError(f'letter {tokens[0]} is not valid')
        if tokens and isinstance(tokens[0], set):
            current_word = Concatination(current_word, Letter(tokens[0])) if current_word else Letter(tokens[0])
        elif tokens and isinstance(tokens[0], list):
            word = self.parse_tokens(tokens[0])
            current_word = Concatination(current_word, word) if current_word else word
        elif tokens and not isinstance(tokens[0], set):
            raise SyntaxError(f'letter {tokens[0]} is not valid')
        return current_word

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

    def _detect_syntax_error_in_tokens(self, tokens):
        if tokens:
            for token in tokens:
                if isinstance(token, set):
                    if self._detect_syntax_error_in_set(token):
                        return True
                elif isinstance(token, list):
                    if not token or self._detect_syntax_error_in_tokens(token):
                        return True
                elif token != '^omega' and token != '^ω':
                    return True
            return False
        else:
            return True

    def _detect_syntax_error_in_set(self, s: set):
        for x in s:
            if not x or not x[0].islower():
                return True
            if not all(c.islower() or c.isdigit() or c == '_' for c in x[1:]):
                return True
        return False

    def _split_string(self, s):
        result = []
        while s:
            if (m := re.search(r'^\{[^}]*\}', s)):
                content = m.group()
                result.append(self._convert_string_to_set(content))
                s = s[len(content):]
            elif s[0] == '(':
                result.append('(')
                s = s[1:]
            elif s[0] == ')':
                result.append(')')
                s = s[1:]
            elif s.startswith('^omega'):
                result.append('^omega')
                s = s[6:]
            elif s.startswith('^ω'):
                result.append('^ω')
                s = s[2:]
            else:
                raise SyntaxError("Input not valid!")
        return result

    def _convert_string_to_set(self, s: str):
        s = s[1:-1]
        result = []
        buffer = ''
        for x in s:
            if x == ',' and buffer:
                result.append(buffer)
                buffer = ''
            elif not x.isalpha() or x.islower():
                buffer += x
            else:
                raise SyntaxError(f'The character {x} is not valid')
        if buffer:
            result.append(buffer)
        return set(result)
