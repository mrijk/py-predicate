from typing import Any

from lark import Lark, Token, Transformer, UnexpectedEOF, v_args

from predicate import always_false_p, always_true_p, ge_p, le_p
from predicate.implies import Implies
from predicate.named_predicate import NamedPredicate
from predicate.predicate import Predicate

grammar = Lark(
    """
    predicate: expression | variable | ge_p | le_p

    ge_p: "ge_p" "(" value ")"
    le_p: "le_p" "(" value ")"

    value: NUMBER
    variable: WORD

    ?expression: grouped_expression | or_expression | and_expression | xor_expression | not_expression
                | implies_expression | false | true

    false: "false"
    true: "true"
    grouped_expression: "(" predicate ")"
    or_expression: predicate "|" predicate
    and_expression: predicate "&" predicate
    xor_expression: predicate "^" predicate
    not_expression: "~" predicate
    implies_expression: predicate "=>" predicate

    %import common.WORD
    %import common.NUMBER
    %ignore " "           // Disregard spaces in text
""",
    start="predicate",
)


@v_args(inline=True)  # the children of a rule are passed as arguments instead of as one list
class _PredicateTransformer(Transformer[Token, Predicate[Any]]):
    def predicate(self, predicate: Predicate[Any]) -> Predicate[Any]:
        return predicate

    def value(self, number: Token) -> int:
        return int(number.value)

    def and_expression(self, left: Predicate[Any], right: Predicate[Any]) -> Predicate[Any]:
        return left & right

    def false(self) -> Predicate[Any]:
        return always_false_p

    def ge_p(self, v: int) -> Predicate[Any]:
        return ge_p(v=v)

    def le_p(self, v: int) -> Predicate[Any]:
        return le_p(v=v)

    def grouped_expression(self, predicate: Predicate[Any]) -> Predicate[Any]:
        return predicate

    def implies_expression(self, left: Predicate[Any], right: Predicate[Any]) -> Implies[Any]:
        return Implies(left=left, right=right)

    def not_expression(self, predicate: Predicate[Any]) -> Predicate[Any]:
        return ~predicate

    def or_expression(self, left: Predicate[Any], right: Predicate[Any]) -> Predicate[Any]:
        return left | right

    def true(self) -> Predicate[Any]:
        return always_true_p

    def variable(self, name: Token) -> Predicate[Any]:
        return NamedPredicate(name=str(name))

    def xor_expression(self, left: Predicate[Any], right: Predicate[Any]) -> Predicate[Any]:
        return left ^ right


def parse_expression(expression: str) -> Predicate[Any] | None:
    try:
        predicate_tree = grammar.parse(expression)
    except UnexpectedEOF:
        return None

    return _PredicateTransformer().transform(predicate_tree)
