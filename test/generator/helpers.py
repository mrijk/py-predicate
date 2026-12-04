from predicate import is_bool_p, is_datetime_p, is_float_p, is_int_p, is_str_p


def combinations_of_2():
    predicates = [is_bool_p, is_float_p, is_int_p, is_str_p, is_datetime_p]
    return [(p1, p2) for p1 in predicates for p2 in predicates if p1 != p2]
