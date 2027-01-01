from docx import Document

d = Document('A岗专属工作细则与流程大纲.docx')
print('paras', len(d.paragraphs), 'tables', len(d.tables), 'sections', len(d.sections))
for i, par in enumerate(d.paragraphs):
    t = par.text
    if not t:
        continue
    r = par.runs[0] if par.runs else None
    sz = r._r.rPr.find('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}sz') if r is not None and r._r.rPr is not None else None
    fs = float(sz.get('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val')) / 2 if sz is not None else None
    if len(t) < 62 or (fs is not None and fs >= 11) or t.startswith('•  P0 基线'):
        pf = par.paragraph_format
        print(i, '|', (t[:58] + '…') if len(t) > 58 else t,
              '| fs', fs, 'bold', r.bold if r else None,
              'keep', pf.keep_with_next, 'pbb', pf.page_break_before)
print('TABLES')
for ti, tb in enumerate(d.tables):
    print(ti, 'rows', len(tb.rows), 'cols', len(tb.columns), 'first',
          tb.cell(0, 0).text, 'last', tb.cell(len(tb.rows) - 1, 0).text)
    for ri in [0, 1, len(tb.rows) - 1]:
        row = tb.rows[ri]
        trPr = row._tr.trPr
        print(' row', ri, 'height', row.height.pt if row.height else None,
              'rule', row.height_rule, 'cantSplit', trPr is not None and trPr.find('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}cantSplit') is not None)
        cell = row.cells[0]
        for pp in cell.paragraphs[:1]:
            print('   space before/after', pp.paragraph_format.space_before.pt if pp.paragraph_format.space_before else None,
                  pp.paragraph_format.space_after.pt if pp.paragraph_format.space_after else None,
                  'line', pp.paragraph_format.line_spacing)
