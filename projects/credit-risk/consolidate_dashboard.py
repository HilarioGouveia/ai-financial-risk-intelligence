"""Promote the locally validated T12.2-C dashboard to the official app.py."""
from pathlib import Path
from datetime import datetime, timezone
import ast
import shutil
import sys


def consolidate(project: Path) -> tuple[Path, Path | None]:
    dashboard = project / 'dashboard'
    source = dashboard / 't122c_app.py'
    target = dashboard / 'app.py'
    if not source.is_file():
        raise FileNotFoundError(f'T12.2-C source missing: {source}')
    code = source.read_text(encoding='utf-8')
    ast.parse(code, filename=str(source))
    required = ('st.navigation(', 'CreditRiskAnalystAgent', 'report_view(', 'st.altair_chart(', 'st.session_state')
    if not all(part in code for part in required):
        raise ValueError('Source does not match expected T12.2-C dashboard')
    if target.is_file() and target.read_bytes() == source.read_bytes():
        return target, None
    backup = None
    if target.is_file():
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
        backup = dashboard / f'app_pre_t122c_{stamp}.py.bak'
        shutil.copy2(target, backup)
    shutil.copy2(source, target)
    return target, backup


if __name__ == '__main__':
    root = Path(__file__).resolve().parent
    # Installed in projects/credit-risk/, not the repository root.
    try:
        target, backup = consolidate(root)
    except (FileNotFoundError, ValueError, SyntaxError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        raise SystemExit(1)
    print(f'Official dashboard: {target}')
    print(f'Previous version backup: {backup or "none needed"}')
