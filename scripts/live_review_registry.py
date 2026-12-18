"""Independent registry of reviewed public diagnostic candidates, not publication approvals."""
import json
from pathlib import Path

def load_review_streams(root):
    """Only technical registry; final publication registry is never read here."""
    path=Path(root)/"config/pilot_streams.json"
    records=json.loads(path.read_text())["streams"]
    return [row for row in records if row.get("status")=="test_only"]
