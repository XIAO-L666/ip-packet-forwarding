"""Normalize the Univer DOCX export and make its pagination presentation-safe."""
from pathlib import Path
import sys

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

src = Path(sys.argv[1])
dst = Path(sys.argv[2])
breaks = sys.argv[3] if len(sys.argv) > 3 else 'iv,v'
doc = Document(str(src))

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'

# Univer writes fractional half-points for fractional CSS pt sizes. OOXML's
# integer half-point value is safer for Word while preserving appearance.
for tag in ('sz', 'szCs'):
    for el in doc.element.body.iter(W + tag):
        val = el.get(W + 'val')
        if val is not None and '.' in val:
            el.set(W + 'val', str(int(round(float(val)))))

replacement = '•  P0 基线：主责 10 项、估算 31 h，三周完成。周工时依次为 11 h、13 h、7 h，逐项见第四节。'
replaced = False
for i, p in enumerate(doc.paragraphs):
    text = p.text
    pf = p.paragraph_format
    if text.startswith('•  P0 基线'):
        # This paragraph is one run; keep its bullet font and paragraph style.
        if not p.runs:
            raise RuntimeError('P0 summary paragraph has no run')
        p.runs[0].text = replacement
        for r in p.runs[1:]:
            r.text = ''
        # Keep the summary to one line.
        pf.keep_together = True
        replaced = True
    if text.startswith(('一、', '二、', '三、', '四、', '五、', '六、', '七、',
                        '1.', '2.', '3.', '4.', '6.', '7.')):
        pf.keep_with_next = True
        pf.keep_together = True

if not replaced:
    raise RuntimeError('P0 summary paragraph not found')

# Each major part starts at the top of a printed page. This also keeps the
# review matrix intact and readable instead of carrying orphan rows between pages.
for p in doc.paragraphs:
    if ('iv' in breaks and p.text.startswith('四、三周落地路线图')) or ('v' in breaks and p.text.startswith('五、A 作为复核人的检查清单')):
        p.paragraph_format.page_break_before = True

for table in doc.tables:
    for ri, row in enumerate(table.rows):
        trPr = row._tr.get_or_add_trPr()
        for tag in ('cantSplit',):
            if trPr.find(qn('w:' + tag)) is None:
                trPr.append(OxmlElement('w:' + tag))
        if ri == 0 and trPr.find(qn('w:tblHeader')) is None:
            h = OxmlElement('w:tblHeader')
            h.set(qn('w:val'), 'true')
            trPr.append(h)

# Ensure no further non-integer half-points remain in character styles.
for tag in ('sz', 'szCs'):
    for el in doc.styles.element.iter(W + tag):
        val = el.get(W + 'val')
        if val is not None and '.' in val:
            el.set(W + 'val', str(int(round(float(val)))))

dst.parent.mkdir(parents=True, exist_ok=True)
doc.save(str(dst))
print('Wrote', dst)
