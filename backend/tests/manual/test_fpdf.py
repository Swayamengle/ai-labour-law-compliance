import io
from fpdf import FPDF

def sanitize_text(text: str) -> str:
    if not isinstance(text, str):
        return str(text)
    replacements = {
        '“': '"', '”': '"', "‘": "'", "’": "'",
        '–': '-', '—': '-', '…': '...',
        '•': '-', '₹': 'Rs.', '™': 'TM', '©': '(c)', '®': '(R)',
        '§': 'Sec.'
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    # encode to latin-1, replace unknown chars with '?'
    return text.encode('latin-1', 'replace').decode('latin-1')

pdf = FPDF()
pdf.add_page()
pdf.set_font('helvetica', size=12)
try:
    pdf.cell(200, 10, text=sanitize_text('Smart quotes: “hello” ₹100 • item'), new_x='LMARGIN', new_y='NEXT')
    print('SUCCESS')
except Exception as e:
    print('ERROR:', repr(e))
