"""Only the new cloud stage uses this module. Switch to the public directory
after the new edition passes checks; keep previous renders out of the build."""
from pathlib import Path as P
root=P(__file__).resolve().parents[5]/'delivery'
draft=root/'.cloud05'
live=root/'05_翻身掠地'
dest=draft if (draft/'.cloud-build').exists() else live
