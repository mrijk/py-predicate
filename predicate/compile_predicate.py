"""Compile predicates to native Python callables for faster evaluation."""

import ast
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from functools import singledispatch
from typing import Any, override

from predicate.all_predicate import AllPredicate
from predicate.always_false_predicate import AlwaysFalsePredicate
from predicate.always_true_predicate import AlwaysTruePredicate
from predicate.and_predicate import AndPredicate
from predicate.any_predicate import AnyPredicate
from predicate.comp_predicate import CompPredicate
from predicate.count_predicate import CountPredicate
from predicate.eq_predicate import EqPredicate
from predicate.frozenset_of_predicate import FrozenSetOfPredicate
from predicate.ge_predicate import GePredicate
from predicate.gt_predicate import GtPredicate
from predicate.has_key_predicate import HasKeyPredicate
from predicate.has_length_predicate import HasLengthPredicate
from predicate.in_predicate import InPredicate
from predicate.is_close_predicate import IsClosePredicate
from predicate.is_falsy_predicate import IsFalsyPredicate
from predicate.is_instance_predicate import IsInstancePredicate
from predicate.is_none_predicate import IsNonePredicate
from predicate.is_not_none_predicate import IsNotNonePredicate
from predicate.is_truthy_predicate import IsTruthyPredicate
from predicate.le_predicate import LePredicate
from predicate.list_of_predicate import ListOfPredicate
from predicate.lt_predicate import LtPredicate
from predicate.named_predicate import NamedPredicate
from predicate.ne_predicate import NePredicate
from predicate.not_in_predicate import NotInPredicate
from predicate.not_predicate import NotPredicate
from predicate.or_predicate import OrPredicate
from predicate.predicate import Explanation, Predicate
from predicate.range_predicate import GeLePredicate, GeLtPredicate, GtLePredicate, GtLtPredicate
from predicate.result import Error, Ok, Result
from predicate.set_of_predicate import SetOfPredicate
from predicate.tuple_of_predicate import TupleOfPredicate
from predicate.xor_predicate import XorPredicate


class NotCompilableError(Exception):
    """Raised when a predicate cannot be compiled to a native callable."""


type AstResult = Result[ast.expr, NotCompilableError]


@dataclass
class CompiledPredicate[T](Predicate[T]):
    """A predicate that delegates evaluation to a compiled native callable.

    Preserves full introspection (repr, count, explain_failure, contains) via
    the wrapped predicate. Only __call__ is replaced with the compiled fast path.
    """

    predicate: Predicate[T]
    fn: Callable[[T], bool] = field(compare=False, repr=False)

    def __call__(self, x: T) -> bool:
        return self.fn(x)

    @override
    @property
    def children(self) -> Iterator[Predicate[Any]]:
        yield self.predicate

    def __repr__(self) -> str:
        return repr(self.predicate)

    @override
    @property
    def count(self) -> int:
        return self.predicate.count

    @override
    def explain_failure(self, x: T) -> Explanation:
        return self.predicate.explain_failure(x)

    @override
    @property
    def klass(self) -> type:
        return self.predicate.klass


def _name(id: str) -> ast.Name:
    return ast.Name(id=id, ctx=ast.Load())


def _x() -> ast.Name:
    return _name("x")


def _const(v: Any) -> ast.Constant:
    return ast.Constant(value=v)


def _cmp(ops: list[ast.cmpop], comparators: list[ast.expr]) -> ast.Compare:
    return ast.Compare(left=_x(), ops=ops, comparators=comparators)


def _delegate(predicate: Predicate[Any], namespace: dict[str, Any]) -> ast.Call:
    key = f"_p{len(namespace)}"
    namespace[key] = predicate
    return ast.Call(func=_name(key), args=[_x()], keywords=[])


@singledispatch
def _to_ast(predicate: Predicate[Any], namespace: Mapping[str, Any]) -> AstResult:
    return Error(NotCompilableError(f"Cannot compile predicate of type {type(predicate).__name__}"))


def _simple(cls: type) -> Callable[[Callable[..., ast.expr]], Callable[..., ast.expr]]:
    """Register a handler that cannot fail: its ast.expr is wrapped in Ok."""

    def decorator(f: Callable[..., ast.expr]) -> Callable[..., ast.expr]:
        _to_ast.register(cls, lambda predicate, namespace: Ok(f(predicate, namespace)))
        return f

    return decorator


@_simple(AlwaysTruePredicate)
def _(predicate: AlwaysTruePredicate, namespace: dict[str, Any]) -> ast.expr:
    return _const(True)


@_simple(AlwaysFalsePredicate)
def _(predicate: AlwaysFalsePredicate, namespace: dict[str, Any]) -> ast.expr:
    return _const(False)


@_simple(NamedPredicate)
def _(predicate: NamedPredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    return _const(predicate.v)


@_simple(EqPredicate)
def _(predicate: EqPredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    return _cmp([ast.Eq()], [_const(predicate.v)])


@_simple(NePredicate)
def _(predicate: NePredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    return _cmp([ast.NotEq()], [_const(predicate.v)])


@_simple(GtPredicate)
def _(predicate: GtPredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    return _cmp([ast.Gt()], [_const(predicate.v)])


@_simple(GePredicate)
def _(predicate: GePredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    return _cmp([ast.GtE()], [_const(predicate.v)])


@_simple(LtPredicate)
def _(predicate: LtPredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    return _cmp([ast.Lt()], [_const(predicate.v)])


@_simple(LePredicate)
def _(predicate: LePredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    return _cmp([ast.LtE()], [_const(predicate.v)])


@_simple(IsNonePredicate)
def _(predicate: IsNonePredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    return _cmp([ast.Is()], [_const(None)])


@_simple(IsNotNonePredicate)
def _(predicate: IsNotNonePredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    return _cmp([ast.IsNot()], [_const(None)])


@_simple(IsTruthyPredicate)
def _(predicate: IsTruthyPredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    return ast.Call(func=_name("bool"), args=[_x()], keywords=[])


@_simple(IsFalsyPredicate)
def _(predicate: IsFalsyPredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    return ast.UnaryOp(
        op=ast.Not(),
        operand=ast.Call(func=_name("bool"), args=[_x()], keywords=[]),
    )


@_to_ast.register(InPredicate)
def _(predicate: InPredicate[Any], namespace: dict[str, Any]) -> AstResult:
    if not isinstance(predicate.v, Iterable):
        return Error(NotCompilableError(f"Cannot compile InPredicate with non-iterable value {predicate.v!r}"))
    key = f"_s{len(namespace)}"
    namespace[key] = frozenset(predicate.v)
    return Ok(_cmp([ast.In()], [_name(key)]))


@_to_ast.register(NotInPredicate)
def _(predicate: NotInPredicate[Any], namespace: dict[str, Any]) -> AstResult:
    if not isinstance(predicate.v, Iterable):
        return Error(NotCompilableError(f"Cannot compile NotInPredicate with non-iterable value {predicate.v!r}"))
    key = f"_s{len(namespace)}"
    namespace[key] = frozenset(predicate.v)
    return Ok(_cmp([ast.NotIn()], [_name(key)]))


@_simple(HasKeyPredicate)
def _(predicate: HasKeyPredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    return _any_all_ast(predicate.key_p, "any", namespace)


@_simple(HasLengthPredicate)
def _(predicate: HasLengthPredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    # _length_p(sum(1 for _ in x))
    length_key = f"_p{len(namespace)}"
    namespace[length_key] = try_compile_predicate(predicate.length_p)
    count_expr = ast.Call(
        func=_name("sum"),
        args=[
            ast.GeneratorExp(
                elt=_const(1),
                generators=[
                    ast.comprehension(
                        target=ast.Name(id="_", ctx=ast.Store()),
                        iter=_x(),
                        ifs=[],
                        is_async=0,
                    )
                ],
            )
        ],
        keywords=[],
    )
    return ast.Call(func=_name(length_key), args=[count_expr], keywords=[])


@_simple(GeLePredicate)
def _(predicate: GeLePredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    return ast.Compare(
        left=_const(predicate.lower), ops=[ast.LtE(), ast.LtE()], comparators=[_x(), _const(predicate.upper)]
    )


@_simple(GeLtPredicate)
def _(predicate: GeLtPredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    return ast.Compare(
        left=_const(predicate.lower), ops=[ast.LtE(), ast.Lt()], comparators=[_x(), _const(predicate.upper)]
    )


@_simple(GtLePredicate)
def _(predicate: GtLePredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    return ast.Compare(
        left=_const(predicate.lower), ops=[ast.Lt(), ast.LtE()], comparators=[_x(), _const(predicate.upper)]
    )


@_simple(GtLtPredicate)
def _(predicate: GtLtPredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    return ast.Compare(
        left=_const(predicate.lower), ops=[ast.Lt(), ast.Lt()], comparators=[_x(), _const(predicate.upper)]
    )


@_simple(IsInstancePredicate)
def _(predicate: IsInstancePredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    # Delegate to preserve special bool/int and generic-type semantics.
    return _delegate(predicate, namespace)


@_to_ast.register(AndPredicate)
def _(predicate: AndPredicate[Any], namespace: dict[str, Any]) -> AstResult:
    return _to_ast(predicate.left, namespace).and_then(
        lambda left: _to_ast(predicate.right, namespace).map(
            lambda right: ast.BoolOp(op=ast.And(), values=[left, right])
        )
    )


@_to_ast.register(OrPredicate)
def _(predicate: OrPredicate[Any], namespace: dict[str, Any]) -> AstResult:
    return _to_ast(predicate.left, namespace).and_then(
        lambda left: _to_ast(predicate.right, namespace).map(
            lambda right: ast.BoolOp(op=ast.Or(), values=[left, right])
        )
    )


@_to_ast.register(NotPredicate)
def _(predicate: NotPredicate[Any], namespace: dict[str, Any]) -> AstResult:
    return _to_ast(predicate.predicate, namespace).map(lambda operand: ast.UnaryOp(op=ast.Not(), operand=operand))


@_to_ast.register(XorPredicate)
def _(predicate: XorPredicate[Any], namespace: dict[str, Any]) -> AstResult:
    # bool(left_expr) ^ bool(right_expr)
    def as_bool(e: ast.expr) -> ast.expr:
        return ast.Call(func=_name("bool"), args=[e], keywords=[])

    return _to_ast(predicate.left, namespace).and_then(
        lambda left: _to_ast(predicate.right, namespace).map(
            lambda right: ast.BinOp(left=as_bool(left), op=ast.BitXor(), right=as_bool(right))
        )
    )


@_simple(AllPredicate)
def _(predicate: AllPredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    return _any_all_ast(predicate.predicate, "all", namespace)


def _fn_or_predicate(predicate: Predicate[Any]) -> Callable[[Any], bool]:
    match compile_predicate(predicate):
        case Ok(compiled):
            return compiled.fn
        case _:
            return predicate


def _any_all_ast(inner: Predicate[Any], fn_name: str, namespace: dict[str, Any]) -> ast.expr:
    inner_fn = _fn_or_predicate(inner)

    inner_key = f"_p{len(namespace)}"
    namespace[inner_key] = inner_fn

    loop_var = "_e"
    gen = ast.GeneratorExp(
        elt=ast.Call(
            func=_name(inner_key),
            args=[_name(loop_var)],
            keywords=[],
        ),
        generators=[
            ast.comprehension(
                target=ast.Name(id=loop_var, ctx=ast.Store()),
                iter=_x(),
                ifs=[],
                is_async=0,
            )
        ],
    )
    return ast.Call(func=_name(fn_name), args=[gen], keywords=[])


@_simple(AnyPredicate)
def _(predicate: AnyPredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    return _any_all_ast(predicate.predicate, "any", namespace)


def _isinstance_and_all_ast(inner: Predicate[Any], type_name: str, namespace: dict[str, Any]) -> ast.expr:
    isinstance_check = ast.Call(
        func=_name("isinstance"),
        args=[_x(), _name(type_name)],
        keywords=[],
    )
    all_check = _any_all_ast(inner, "all", namespace)
    return ast.BoolOp(op=ast.And(), values=[isinstance_check, all_check])


@_simple(ListOfPredicate)
def _(predicate: ListOfPredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    return _isinstance_and_all_ast(predicate.predicate, "list", namespace)


@_simple(SetOfPredicate)
def _(predicate: SetOfPredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    return _isinstance_and_all_ast(predicate.predicate, "set", namespace)


@_simple(FrozenSetOfPredicate)
def _(predicate: FrozenSetOfPredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    return _isinstance_and_all_ast(predicate.predicate, "frozenset", namespace)


@_simple(IsClosePredicate)
def _(predicate: IsClosePredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    import math

    namespace["_isclose"] = math.isclose
    return ast.Call(
        func=_name("_isclose"),
        args=[_x(), _const(predicate.target)],
        keywords=[
            ast.keyword(arg="rel_tol", value=_const(predicate.rel_tol)),
            ast.keyword(arg="abs_tol", value=_const(predicate.abs_tol)),
        ],
    )


@_simple(CompPredicate)
def _(predicate: CompPredicate[Any, Any], namespace: dict[str, Any]) -> ast.expr:
    inner_fn = _fn_or_predicate(predicate.predicate)
    fn_key = f"_fn{len(namespace)}"
    namespace[fn_key] = predicate.fn
    p_key = f"_p{len(namespace)}"
    namespace[p_key] = inner_fn
    return ast.Call(
        func=_name(p_key),
        args=[ast.Call(func=_name(fn_key), args=[_x()], keywords=[])],
        keywords=[],
    )


@_simple(CountPredicate)
def _(predicate: CountPredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    # sum(1 for _e in x if _filter_p(_e))  — replaces ilen(...) with no extra dependency
    loop_var = "_e"
    filter_key = f"_p{len(namespace)}"
    namespace[filter_key] = try_compile_predicate(predicate.predicate)
    length_key = f"_p{len(namespace)}"
    namespace[length_key] = try_compile_predicate(predicate.length_p)
    count_expr = ast.Call(
        func=_name("sum"),
        args=[
            ast.GeneratorExp(
                elt=_const(1),
                generators=[
                    ast.comprehension(
                        target=ast.Name(id=loop_var, ctx=ast.Store()),
                        iter=_x(),
                        ifs=[ast.Call(func=_name(filter_key), args=[_name(loop_var)], keywords=[])],
                        is_async=0,
                    )
                ],
            )
        ],
        keywords=[],
    )
    return ast.Call(func=_name(length_key), args=[count_expr], keywords=[])


@_simple(TupleOfPredicate)
def _(predicate: TupleOfPredicate[Any], namespace: dict[str, Any]) -> ast.expr:
    n = len(predicate.predicates)
    len_check = ast.Compare(
        left=ast.Call(func=_name("len"), args=[_x()], keywords=[]),
        ops=[ast.Eq()],
        comparators=[_const(n)],
    )
    isinstance_check = ast.Call(func=_name("isinstance"), args=[_x(), _name("tuple")], keywords=[])
    if n == 0:
        return ast.BoolOp(op=ast.And(), values=[isinstance_check, len_check])

    def element_check(i: int, p: Predicate[Any]) -> ast.expr:
        key = f"_p{len(namespace)}"
        namespace[key] = try_compile_predicate(p)
        return ast.Call(
            func=_name(key),
            args=[ast.Subscript(value=_x(), slice=_const(i), ctx=ast.Load())],
            keywords=[],
        )

    element_checks = [element_check(i, p) for i, p in enumerate(predicate.predicates)]
    return ast.BoolOp(op=ast.And(), values=[isinstance_check, len_check, *element_checks])


def compile_predicate[T](predicate: Predicate[T]) -> Result[CompiledPredicate[T], NotCompilableError]:
    """Compile a predicate to a native callable for faster evaluation.

    Returns an Error holding a NotCompilableError for unsupported predicate types (fn_p, regex_p, etc.).
    """
    namespace: dict[str, Any] = {}
    return _to_ast(predicate, namespace).map(lambda body: _compile(predicate, body, namespace))


def _compile[T](predicate: Predicate[T], body: ast.expr, namespace: dict[str, Any]) -> CompiledPredicate[T]:

    lambda_ast = ast.Expression(
        body=ast.Lambda(
            args=ast.arguments(
                posonlyargs=[],
                args=[ast.arg(arg="x")],
                vararg=None,
                kwonlyargs=[],
                kw_defaults=[],
                kwarg=None,
                defaults=[],
            ),
            body=body,
        )
    )
    ast.fix_missing_locations(lambda_ast)
    fn = eval(compile(lambda_ast, "<compiled_predicate>", "eval"), namespace)  # noqa: S307
    return CompiledPredicate(predicate=predicate, fn=fn)


def try_compile_predicate[T](predicate: Predicate[T]) -> Predicate[T]:
    """Compile a predicate if possible, otherwise return the original unchanged."""
    match compile_predicate(predicate):
        case Ok(compiled):
            return compiled
        case _:
            return predicate
