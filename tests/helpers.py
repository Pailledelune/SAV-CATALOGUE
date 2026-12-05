"""Helpers de conversion Python <-> Lua pour les tests."""


def lua_table(lua, obj):
    """dict/list Python -> table Lua (recursif). Les listes deviennent des tables 1..n."""
    if isinstance(obj, dict):
        t = lua.table()
        for k, v in obj.items():
            t[k] = lua_table(lua, v)
        return t
    if isinstance(obj, (list, tuple)):
        t = lua.table()
        for i, v in enumerate(obj, 1):
            t[i] = lua_table(lua, v)
        return t
    return obj


def py(obj):
    """Table Lua -> dict/list Python (recursif).

    Une table dont les cles sont exactement 1..n devient une list ; toute autre
    table devient un dict. Une table vide devient {} (ambigu avec une liste vide).
    """
    if not hasattr(obj, "keys"):
        return obj
    keys = list(obj.keys())
    if keys and all(isinstance(k, (int, float)) and not isinstance(k, bool) for k in keys):
        ints = sorted(int(k) for k in keys)
        if ints == list(range(1, len(keys) + 1)) and all(k == int(k) for k in keys):
            return [py(obj[i]) for i in ints]
    return {k: py(obj[k]) for k in keys}
