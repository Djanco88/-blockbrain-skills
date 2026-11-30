"""Run ``embed_fonts`` after every python-pptx save to a ``.pptx`` path.

Before every save, it also aligns slide numbers copied from their layout
(``template_ops.align_slide_numbers``), however the script copied them.

Installed at interpreter startup. It patches ``pptx.presentation.Presentation.save``
only once a script imports python-pptx, so other scripts pay nothing. Fonts are
not embedded into a save to a stream. It starts embedding only into a deck made with
``Presentation()``, and keeps up the fonts of a deck it embedded into before, so a
deck the user supplied keeps its own font settings. An embedding failure is reported
on stderr and leaves the saved deck as python-pptx wrote it.
"""

import importlib.abc
import os
import sys

_MODULE = "pptx.presentation"


def _patch(module):
    original = module.Presentation.save

    def save(self, file):
        try:
            import template_ops

            template_ops.align_slide_numbers(self)
        except Exception as exc:  # noqa: BLE001 - aligning must never fail the save
            print(f"Slide number alignment skipped: {exc}", file=sys.stderr)
        original(self, file)
        if not isinstance(file, (str, os.PathLike)) or not os.fspath(file).lower().endswith(".pptx"):
            return
        try:
            import embed_fonts

            embed_fonts.embed_fonts(file, start=_made_from_scratch(self))
        except Exception as exc:  # noqa: BLE001 - embedding must never fail the save
            print(f"Font embedding skipped for {os.fspath(file)}: {exc}", file=sys.stderr)

    module.Presentation.save = save


def _made_from_scratch(presentation):
    """Whether the deck was opened from python-pptx's blank template, as ``Presentation()`` does."""
    from pptx.api import _default_pptx_path

    # The package keeps the file it was opened from; a deck read from a stream has none to compare.
    source = getattr(presentation.part.package, "_pkg_file", None)
    return isinstance(source, (str, os.PathLike)) and os.fspath(source) == _default_pptx_path()


class _Finder(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path, target=None):
        if name != _MODULE:
            return None
        for finder in sys.meta_path:
            if finder is self or not hasattr(finder, "find_spec"):
                continue
            spec = finder.find_spec(name, path, target)
            if spec is None or spec.loader is None:
                continue
            # A loader of its own: the original may be shared, as a zip importer is by every module it loads.
            spec.loader = _PatchingLoader(spec.loader)
            return spec
        return None


class _PatchingLoader(importlib.abc.Loader):
    """Loads the module with the original loader, then patches it."""

    def __init__(self, loader):
        self._loader = loader

    def create_module(self, spec):
        return self._loader.create_module(spec)

    def exec_module(self, module):
        self._loader.exec_module(module)
        _patch(module)

    def __getattr__(self, name):
        return getattr(self._loader, name)


def install():
    if not any(isinstance(finder, _Finder) for finder in sys.meta_path):
        sys.meta_path.insert(0, _Finder())
