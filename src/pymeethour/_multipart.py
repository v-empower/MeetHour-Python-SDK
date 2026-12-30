"""multipart/form-data encoding for endpoints with file fields."""

import contextlib
import io
import mimetypes
import os
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple

DEFAULT_FILENAME = "upload"

# Python's built-in table only, so the guess is the same on every OS (the
# module-level functions also read the Windows registry and /etc/mime.types).
_MIME_TYPES = mimetypes.MimeTypes()


def has_file(file_fields: Iterable[str], body: Mapping[str, Any]) -> bool:
    """True if any of the endpoint's file fields carries a value."""
    return any(body.get(name) is not None for name in file_fields)


def form_fields(body: Mapping[str, Any], skip: Iterable[str] = ()) -> List[Tuple[str, str]]:
    """Flatten ``body`` into form fields, nested values in bracket notation.

    ``{"questions": [{"label": "Role"}]}`` becomes ``[("questions[0][label]", "Role")]``.
    Booleans are sent as ``"1"``/``"0"``; ``None`` and empty lists/dicts as an empty
    value, which the API reads as null.
    """
    skipped = set(skip)
    out: List[Tuple[str, str]] = []
    for key, value in body.items():
        if key not in skipped:
            _flatten(str(key), value, out)
    return out


def _flatten(key: str, value: Any, out: List[Tuple[str, str]]) -> None:
    if isinstance(value, Mapping):
        if not value:
            out.append((key, ""))
        for k, v in value.items():
            _flatten("{}[{}]".format(key, k), v, out)
    elif isinstance(value, (list, tuple)):
        if not value:
            out.append((key, ""))
        for i, v in enumerate(value):
            _flatten("{}[{}]".format(key, i), v, out)
    elif value is None:
        out.append((key, ""))
    elif isinstance(value, bool):
        out.append((key, "1" if value else "0"))
    else:
        out.append((key, str(value)))


def _guess_type(filename: str) -> str:
    return _MIME_TYPES.guess_type(filename)[0] or "application/octet-stream"


@contextlib.contextmanager
def file_parts(
    file_fields: Iterable[str],
    body: Mapping[str, Any],
    positions: Optional[Dict[int, int]] = None,
):
    """Yield the ``files`` list for ``requests`` and close any file opened here.

    A value may be a path (``str`` or ``os.PathLike``), an open binary file or other
    stream, ``bytes``, or a ``(filename, content[, content_type])`` tuple.
    ``positions`` remembers where caller-supplied streams started, so a retry
    (after a token refresh) sends them again from the same place.
    """
    positions = {} if positions is None else positions
    with contextlib.ExitStack() as stack:
        parts: List[Tuple[str, Tuple[Any, ...]]] = []
        for name in file_fields:
            value = body.get(name)
            if value is None:
                continue
            parts.append((name, _file_tuple(value, stack, positions)))
        yield parts


def _file_tuple(value: Any, stack: contextlib.ExitStack, positions: Dict[int, int]) -> Tuple[Any, ...]:
    if isinstance(value, tuple):
        if len(value) == 2:
            filename, content = value
            return (filename, _content(content, stack, positions), _guess_type(str(filename)))
        filename, content, content_type = value[:3]
        return (filename, _content(content, stack, positions), content_type)
    if isinstance(value, (bytes, bytearray)):
        return (DEFAULT_FILENAME, io.BytesIO(bytes(value)), "application/octet-stream")
    if isinstance(value, (str, os.PathLike)):
        path = os.fspath(value)
        handle = stack.enter_context(open(path, "rb"))
        return (os.path.basename(path), handle, _guess_type(path))
    if hasattr(value, "read"):
        _rewind(value, positions)
        filename = os.path.basename(str(getattr(value, "name", "") or DEFAULT_FILENAME))
        return (filename, value, _guess_type(filename))
    raise TypeError(
        "A file field takes a path, an open binary file, bytes or a (filename, content) "
        "tuple; got {}".format(type(value).__name__)
    )


def _content(content: Any, stack: contextlib.ExitStack, positions: Dict[int, int]) -> Any:
    if isinstance(content, (bytes, bytearray)):
        return io.BytesIO(bytes(content))
    if isinstance(content, (str, os.PathLike)):
        return stack.enter_context(open(os.fspath(content), "rb"))
    _rewind(content, positions)
    return content


def _rewind(stream: Any, positions: Dict[int, int]) -> None:
    key = id(stream)
    try:
        if key in positions:
            stream.seek(positions[key])
        else:
            positions[key] = stream.tell()
    except (AttributeError, OSError, ValueError):
        pass  # not seekable: sent as it is


__all__: List[str] = ["has_file", "form_fields", "file_parts"]
