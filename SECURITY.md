# Security boundaries

Use trusted local builds and keep Python, Qt, Pillow and system libraries patched. Imported files are not sandboxed. The loader restricts image decoders, rejects multiple frames and limits images to 16,384 pixels per side and 64 million pixels total. Clipboard handling has separate limits; Qt may decode data before application checks. Processing several large images can exhaust memory.

See [privacy guarantees and exceptions](PRIVACY.md) and [recovery validation](docs/recovery.md). There is no SVG or ZIP project import. Bundles are not signed. A Python advisory scan does not cover every bundled native component.

Report reproducible security problems privately to the repository owner with the version, platform and synthetic inputs. No public security contact or disclosure service has been configured. Never attach real secrets or private images.
