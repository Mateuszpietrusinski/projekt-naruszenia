"""WeasyPrint + Jinja2 PDF renderer.

Concrete :class:`PdfRenderer` implementation. Two-step pipeline:

1. Render the Jinja2 template ``uodo_draft.html.j2`` against the
   :class:`UodoDraftDocument` instance to produce an HTML string.
2. Offload the synchronous WeasyPrint call to a thread via
   :func:`asyncio.to_thread` so the FastAPI event loop is not blocked.

WeasyPrint 64.x returns the PDF as ``bytes`` when no ``target=`` keyword
argument is supplied — the renderer asserts that contract by returning
the raw return value. The Jinja2 environment is constructed once at
wiring time (a :class:`FileSystemLoader` pointing at this module's
sibling ``templates/`` directory) and passed in via the dataclass.

Module-level helper :func:`make_template_environment` returns a fresh
environment with the slice's template directory and HTML autoescape
enabled — used by both the production wiring and the integration tests.
"""

from __future__ import annotations

import asyncio
import importlib
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

import jinja2

from naruszenia.slices.export.domain.value_objects import UodoDraftDocument

if TYPE_CHECKING:  # pragma: no cover — type-checking only
    import weasyprint as _weasyprint_module  # noqa: F401

__all__ = ["WeasyprintPdfRenderer", "make_template_environment"]


_TEMPLATE_FILENAME = "uodo_draft.html.j2"


def make_template_environment() -> jinja2.Environment:
    """Return a fresh :class:`jinja2.Environment` loading slice templates.

    Uses a :class:`jinja2.FileSystemLoader` rooted at this module's
    sibling ``templates/`` directory and enables HTML/J2 autoescaping so
    any user-supplied free-text fields in the snapshot are HTML-escaped
    before reaching WeasyPrint. ``auto_reload`` is disabled — templates
    are static and shipped with the slice.

    Returns:
        A configured :class:`jinja2.Environment` ready for
        :meth:`jinja2.Environment.get_template`.
    """
    templates_dir = Path(__file__).resolve().parent / "templates"
    return jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(templates_dir)),
        autoescape=jinja2.select_autoescape(["html", "j2"]),
        auto_reload=False,
        keep_trailing_newline=True,
    )


def _render_pdf_sync(html: str) -> bytes:
    """Run the synchronous WeasyPrint HTML→PDF pipeline.

    Factored out so :meth:`WeasyprintPdfRenderer.render` can dispatch this
    blocking call via :func:`asyncio.to_thread`. WeasyPrint is imported
    lazily so the module remains importable on dev machines that have not
    yet installed the ``pango`` / ``cairo`` system libraries — the failure
    surfaces on the first real render call, not at app boot.

    Args:
        html: Fully-rendered HTML string with inlined CSS.

    Returns:
        The raw PDF bytes produced by WeasyPrint.
    """
    weasyprint = importlib.import_module("weasyprint")
    pdf = weasyprint.HTML(string=html).write_pdf()
    if pdf is None:  # pragma: no cover — WeasyPrint contract; defensive
        return b""
    return bytes(pdf)


@dataclass(frozen=True)
class WeasyprintPdfRenderer:
    """:class:`PdfRenderer` adapter built on WeasyPrint + Jinja2.

    Composed (not inherited): holds a :class:`jinja2.Environment` and
    exposes a single async :meth:`render` method. The template name is a
    module-level constant — the renderer always uses
    ``uodo_draft.html.j2`` and never accepts a template name from the
    caller.
    """

    template_env: jinja2.Environment

    async def render(self, document: UodoDraftDocument) -> bytes:
        """Render the UODO draft for ``document`` and return PDF bytes.

        Renders the Jinja2 template synchronously (very fast — pure
        string templating) and offloads the WeasyPrint call to a thread
        so the event loop remains responsive while CSS layout runs.

        Args:
            document: Fully-populated :class:`UodoDraftDocument`.

        Returns:
            The PDF bytes (typically a few KB; bounded by one incident).
        """
        template = self.template_env.get_template(_TEMPLATE_FILENAME)
        html = template.render(document=document)
        return await asyncio.to_thread(_render_pdf_sync, html)
