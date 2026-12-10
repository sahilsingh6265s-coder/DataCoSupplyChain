from pathlib import Path
import json
p=Path(__file__).parent
data=json.loads((p/"results.json").read_text())
(p/"dashboard.html").write_text((p/"dashboard_template.html").read_text().replace("__DATA__",json.dumps(data)),encoding="utf-8")
