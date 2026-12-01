"""Hook the model's own loop to count iterations and (optionally) abort it.

VoxCPM2's generation loop is `for i in tqdm(range(max_len))` (read from the released package source, 2.0.3).
We replace the module's `tqdm` for the duration of one call with a wrapper that reports each iteration and raises
`Cancelled` between iterations when asked to stop. Nothing else about the model is touched.

TESTED on the real model (user's Colab, T4 and an L4, n=1 each): "stop now" stopped 0.15 s after the click, GPU memory was unchanged
and the next generation worked (notebooks: B in colab_acceptance, X3 in colab_consistency2).
"""
from contextlib import contextmanager


class Cancelled(Exception):
    pass


@contextmanager
def hook_tqdm(module, on_iter, should_cancel=lambda: False, attr="tqdm"):
    original = getattr(module, attr)

    def wrapper(iterable=None, *args, **kwargs):
        source = iterable

        def gen():
            for n, item in enumerate(source, 1):
                if should_cancel():
                    raise Cancelled()
                on_iter(n)
                yield item
        return gen()

    setattr(module, attr, wrapper)
    try:
        yield
    finally:
        setattr(module, attr, original)
