# StkComp. Copyright (C) 2026 Edoardo Gardelli
# SPDX-License-Identifier: GPL-3.0-only
"""Sostituto minimo, scritto per StkComp, della libreria "proxy_tools" richiesta da pywebview.

L'originale esiste solo come sorgente da eseguire in fase di installazione; qui basta un oggetto
che, a ogni uso, richiama la funzione decorata e passa la richiesta al suo risultato.
"""


class Proxy:
    __slots__ = ("_f",)

    def __init__(self, f):
        object.__setattr__(self, "_f", f)

    def __getattr__(self, n):
        return getattr(object.__getattribute__(self, "_f")(), n)

    def __setattr__(self, n, v):
        setattr(object.__getattribute__(self, "_f")(), n, v)

    @property
    def __class__(self):
        return type(object.__getattribute__(self, "_f")())


def _inoltra(nome):
    def metodo(self, *a, **k):
        return getattr(object.__getattribute__(self, "_f")(), nome)(*a, **k)
    return metodo


for _n in ("__str__ __repr__ __eq__ __ne__ __hash__ __len__ __iter__ __contains__ __getitem__ __setitem__ __delitem__ __call__ "
           "__int__ __float__ __lt__ __le__ __gt__ __ge__ __add__ __radd__ __format__").split():
    setattr(Proxy, _n, _inoltra(_n))
Proxy.__bool__ = lambda self: bool(object.__getattribute__(self, "_f")())


def module_property(f):
    return Proxy(f)
