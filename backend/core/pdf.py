from html import escape
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


INK = colors.HexColor('#17272b')
TEAL = colors.HexColor('#173a40')
GOLD = colors.HexColor('#d6a829')
PALE = colors.HexColor('#f6f7f5')
MUTED = colors.HexColor('#68777a')


def _paragraph(value, style):
    text = escape(str(value or '')).replace('\n', '<br/>')
    return Paragraph(text or '&nbsp;', style)


def _markup(value, style):
    return Paragraph(value, style)


def _money(value):
    return f'Rs {value:,.2f}'


def build_quote_pdf(quote):
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=17 * mm,
        bottomMargin=18 * mm,
        title=f'AleeLights quote {quote.quote_number}',
        author='AleeLights',
    )
    base = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'AleeTitle',
        parent=base['Title'],
        fontName='Helvetica-Bold',
        fontSize=23,
        leading=27,
        textColor=TEAL,
        alignment=0,
        spaceAfter=2,
    )
    subtitle_style = ParagraphStyle(
        'AleeSubtitle',
        parent=base['Normal'],
        fontSize=9,
        leading=13,
        textColor=MUTED,
    )
    section_style = ParagraphStyle(
        'AleeSection',
        parent=base['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=14,
        textColor=TEAL,
        spaceBefore=13,
        spaceAfter=7,
    )
    body_style = ParagraphStyle(
        'AleeBody',
        parent=base['Normal'],
        fontSize=9,
        leading=13,
        textColor=INK,
    )
    small_style = ParagraphStyle(
        'AleeSmall',
        parent=body_style,
        fontSize=8,
        leading=11,
        textColor=MUTED,
    )
    right_style = ParagraphStyle('AleeRight', parent=body_style, alignment=TA_RIGHT)
    center_style = ParagraphStyle('AleeCenter', parent=body_style, alignment=TA_CENTER)

    inquiry = quote.inquiry
    story = []
    heading = Table(
        [[
            [
                _paragraph('AleeLights', title_style),
                _paragraph('PREMIUM LIGHT DECORATION RENTALS', subtitle_style),
            ],
            [
                _paragraph('QUOTATION', ParagraphStyle(
                    'QuoteHeading',
                    parent=title_style,
                    fontSize=15,
                    leading=18,
                    alignment=TA_RIGHT,
                )),
                _paragraph(quote.quote_number, right_style),
                _paragraph(f'Prepared {quote.created_at:%b %d, %Y}', small_style),
            ],
        ]],
        colWidths=[93 * mm, 81 * mm],
    )
    heading.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
        ('LINEBELOW', (0, 0), (-1, -1), 1.4, GOLD),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
    ]))
    story.extend([heading, Spacer(1, 8)])

    story.append(_paragraph('Prepared for', section_style))
    customer_table = Table(
        [[
            _markup(
                f'<b>{escape(inquiry.full_name)}</b><br/>'
                f'{escape(inquiry.email)}<br/>{escape(inquiry.phone)}',
                body_style,
            ),
            _paragraph(
                f'<b>Valid until</b><br/>{quote.valid_until:%b %d, %Y}',
                right_style,
            ),
        ]],
        colWidths=[120 * mm, 54 * mm],
    )
    customer_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), PALE),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#e5e8e5')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 9),
    ]))
    story.append(customer_table)

    story.append(_paragraph('Event details', section_style))
    event_rows = [
        [
            _markup('<b>Event type</b>', small_style),
            _markup('<b>Event date</b>', small_style),
            _markup('<b>Duration</b>', small_style),
        ],
        [
            _paragraph(inquiry.get_event_type_display(), body_style),
            _paragraph(inquiry.event_date.strftime('%b %d, %Y'), body_style),
            _paragraph(inquiry.get_rental_duration_display(), body_style),
        ],
        [
            _markup('<b>Event location / address</b>', small_style),
            '',
            '',
        ],
        [
            _paragraph(quote.event_location or 'To be confirmed', body_style),
            '',
            '',
        ],
    ]
    event_table = Table(event_rows, colWidths=[58 * mm, 58 * mm, 58 * mm])
    event_table.setStyle(TableStyle([
        ('SPAN', (0, 2), (-1, 2)),
        ('SPAN', (0, 3), (-1, 3)),
        ('BACKGROUND', (0, 0), (-1, 0), PALE),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#e5e8e5')),
        ('INNERGRID', (0, 0), (-1, 1), 0.35, colors.HexColor('#e5e8e5')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 7),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
    ]))
    story.append(event_table)

    story.append(_paragraph('Recommended package', section_style))
    item_style = ParagraphStyle('AleeItem', parent=body_style, fontSize=8.5, leading=12)
    rows = [[
        _markup('<b>Package / service</b>', small_style),
        _markup('<b>Qty</b>', center_style),
        _markup('<b>Unit price</b>', right_style),
        _markup('<b>Amount</b>', right_style),
    ]]
    for item in quote.items.all():
        description = f'<b>{escape(item.name)}</b>'
        if item.description:
            description += '<br/>' + escape(item.description).replace('\n', '<br/>')
        rows.append([
            Paragraph(description, item_style),
            _paragraph(f'{item.quantity:g}', center_style),
            _paragraph(_money(item.unit_price), right_style),
            _paragraph(_money(item.line_total), right_style),
        ])

    items_table = Table(rows, colWidths=[82 * mm, 18 * mm, 36 * mm, 38 * mm], repeatRows=1)
    items_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), TEAL),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, PALE]),
        ('LINEBELOW', (0, 0), (-1, 0), 0.7, GOLD),
        ('LINEBELOW', (0, 1), (-1, -1), 0.3, colors.HexColor('#e5e8e5')),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(items_table)

    totals = [
        [_paragraph('Subtotal', body_style), _paragraph(_money(quote.subtotal), right_style)],
    ]
    if quote.discount_amount:
        totals.append([
            _paragraph('Discount', body_style),
            _paragraph(f'- {_money(quote.discount_amount)}', right_style),
        ])
    if quote.tax_rate:
        totals.append([
            _paragraph(f'Tax ({quote.tax_rate:g}%)', body_style),
            _paragraph(_money(quote.tax_amount), right_style),
        ])
    totals.append([
        _markup('<b>Total (PKR)</b>', ParagraphStyle(
            'AleeTotal',
            parent=body_style,
            fontName='Helvetica-Bold',
            fontSize=12,
            textColor=TEAL,
        )),
        _markup(f'<b>{_money(quote.total)}</b>', ParagraphStyle(
            'AleeTotalRight',
            parent=right_style,
            fontName='Helvetica-Bold',
            fontSize=12,
            textColor=TEAL,
        )),
    ])
    totals_table = Table(totals, colWidths=[44 * mm, 44 * mm], hAlign='RIGHT')
    totals_table.setStyle(TableStyle([
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('LINEABOVE', (0, -1), (-1, -1), 1, GOLD),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.extend([Spacer(1, 9), totals_table])

    if quote.terms:
        story.append(_paragraph('Notes & terms', section_style))
        story.append(_paragraph(quote.terms, body_style))
    story.extend([
        Spacer(1, 18),
        _paragraph('Thank you for considering AleeLights for your special event.', center_style),
        _paragraph('+92 302 5329536 · aleelights786@gmail.com · Bahria Town, Lahore', center_style),
    ])

    def draw_footer(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor('#e5e8e5'))
        canvas.line(doc.leftMargin, 13 * mm, A4[0] - doc.rightMargin, 13 * mm)
        canvas.setFont('Helvetica', 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawString(doc.leftMargin, 9 * mm, 'AleeLights · Premium Light Decoration Rentals')
        canvas.drawRightString(A4[0] - doc.rightMargin, 9 * mm, f'Page {doc.page}')
        canvas.restoreState()

    document.build(story, onFirstPage=draw_footer, onLaterPages=draw_footer)
    buffer.seek(0)
    return buffer
