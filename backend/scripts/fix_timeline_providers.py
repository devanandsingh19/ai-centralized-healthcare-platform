"""Fix timeline providers: eliminate mock fallbacks and fix attribute errors."""
import re
from pathlib import Path

path = Path("app/services/timeline/providers.py")
text = path.read_text(encoding="utf-8")

# Fix 1: record.ordering_doctor_id -> record.doctor_id
text = text.replace("record.ordering_doctor_id", "record.doctor_id")

# Fix 2: record.result_number -> record.report_number
text = text.replace("record.result_number", "record.report_number")

# Fix 3: doc.file_name -> getattr(doc, 'title', 'Medical Document')
text = text.replace("doc.file_name", "getattr(doc, 'title', 'Medical Document')")

# Fix 4: remove 'if not events:' fake fallback blocks
cleaned = re.sub(r"\n        if not events:.*?(?=\n        return events)", "", text, flags=re.DOTALL)

path.write_text(cleaned, encoding="utf-8")
print("providers.py cleaned and updated successfully!")
