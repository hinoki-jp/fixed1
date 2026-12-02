"""Pinned Unicode EGC segmentation adapter for the isolated ECP-MC research core."""
from __future__ import annotations
from importlib import metadata

EGC_UNICODE_VERSION = "18.0.0"
EGC_UAX29_REVISION = "49"
EGC_PACKAGE = "regex"
EGC_PACKAGE_VERSION = "2026.11.30"
EGC_POLICY_ID = "UAX29-49-UNICODE-18.0.0-regex-2026.11.30"

class GraphemeSegmentationError(RuntimeError):
    pass

def _regex_module():
    try:
        import regex
    except ImportError as exc:
        raise GraphemeSegmentationError(
            "EGC segmentation requires the isolated research dependency "
            f"{EGC_PACKAGE}=={EGC_PACKAGE_VERSION}; install the research requirements."
        ) from exc
    try:
        installed = metadata.version(EGC_PACKAGE)
    except metadata.PackageNotFoundError as exc:
        raise GraphemeSegmentationError("regex package metadata is unavailable") from exc
    if installed != EGC_PACKAGE_VERSION:
        raise GraphemeSegmentationError(
            f"Unverified EGC package version {installed}; expected exactly {EGC_PACKAGE_VERSION}"
        )
    return regex

def segment_graphemes(text: str) -> list[str]:
    """Split into Unicode EGCs without normalization or source rewriting."""
    if not isinstance(text, str):
        raise TypeError("text must be str")
    regex = _regex_module()
    clusters = regex.findall(r"\\X", text)
    if "".join(clusters) != text:
        raise GraphemeSegmentationError("segmentation did not preserve the exact source string")
    return clusters
