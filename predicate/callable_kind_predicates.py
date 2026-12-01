import inspect
from typing import Any, Final

from predicate.function_predicate import fn_p
from predicate.is_async_predicate import is_async_p
from predicate.predicate import Predicate

is_coroutine_function_p: Final[Predicate[Any]] = is_async_p
"""Alias of is_async_p."""

is_generator_function_p: Final[Predicate[Any]] = fn_p(inspect.isgeneratorfunction)
"""Return True for a generator function (def with yield), otherwise False."""

is_async_generator_p: Final[Predicate[Any]] = fn_p(inspect.isasyncgenfunction)
"""Return True for an async generator function (async def with yield), otherwise False."""

is_method_p: Final[Predicate[Any]] = fn_p(inspect.ismethod)
"""Return True for a bound method (instance or class method), otherwise False."""

is_class_method_p: Final[Predicate[Any]] = fn_p(lambda x: inspect.ismethod(x) and inspect.isclass(x.__self__))
"""Return True for a method bound to a class, otherwise False."""

# ponytail: only the raw descriptor (e.g. C.__dict__["f"]); C.f is a plain function and can't be told apart
is_static_method_p: Final[Predicate[Any]] = fn_p(lambda x: isinstance(x, staticmethod))
"""Return True for a staticmethod object, otherwise False."""

is_builtin_p: Final[Predicate[Any]] = fn_p(inspect.isbuiltin)
"""Return True for a built-in function, e.g. len, otherwise False."""

is_class_p: Final[Predicate[Any]] = fn_p(inspect.isclass)
"""Return True for a class, otherwise False."""

is_decorated_p: Final[Predicate[Any]] = fn_p(lambda x: hasattr(x, "__wrapped__"))
"""Return True for a callable wrapped with functools.wraps (has __wrapped__), otherwise False."""
