from pathlib import Path
from datetime import datetime
import uuid

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_RIGHT, TA_CENTER
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


MEDIA_DIR = Path("media")
INVOICE_DIR = MEDIA_DIR / "invoices"
INVOICE_DIR.mkdir(parents=True, exist_ok=True)

PAGE_WIDTH, PAGE_HEIGHT = A4

BLACK = colors.HexColor("#08090B")
RED = colors.HexColor("#B91C1C")
TEXT = colors.HexColor("#17191D")
MUTED = colors.HexColor("#68707C")
BORDER = colors.HexColor("#D8DCE2")
GREEN = colors.HexColor("#15803D")
WHITE = colors.white


def draw_skull(c, x, y, size, alpha=1):
    c.saveState()
    try:
        c.setFillAlpha(alpha)
        c.setStrokeAlpha(alpha)
    except AttributeError:
        pass

    w = size * 0.62
    h = size * 0.62
    left = x - w / 2
    bottom = y - h / 2

    c.setFillColor(colors.HexColor("#EEEEEE"))
    c.roundRect(left, bottom + size * 0.08, w, h, size * 0.10, fill=1, stroke=0)

    c.setFillColor(BLACK)
    eye_w = size * 0.16
    eye_h = size * 0.12
    eye_y = bottom + h * 0.56

    c.ellipse(
        x - size * 0.20, eye_y,
        x - size * 0.20 + eye_w, eye_y + eye_h,
        fill=1, stroke=0
    )
    c.ellipse(
        x + size * 0.04, eye_y,
        x + size * 0.04 + eye_w, eye_y + eye_h,
        fill=1, stroke=0
    )

    nose = c.beginPath()
    nose.moveTo(x, bottom + h * 0.47)
    nose.lineTo(x - size * 0.055, bottom + h * 0.33)
    nose.lineTo(x + size * 0.055, bottom + h * 0.33)
    nose.close()
    c.drawPath(nose, fill=1, stroke=0)

    jaw_w = size * 0.30
    jaw_h = size * 0.23
    c.setFillColor(colors.HexColor("#EEEEEE"))
    c.rect(x - jaw_w / 2, bottom - size * 0.12, jaw_w, jaw_h, fill=1, stroke=0)

    c.setFillColor(BLACK)
    for offset in (-0.12, -0.06, 0, 0.06, 0.12):
        c.rect(
            x + size * offset - size * 0.016,
            bottom - size * 0.04,
            size * 0.030,
            jaw_h * 0.62,
            fill=1,
            stroke=0
        )

    c.restoreState()


def draw_page(c, doc):
    c.saveState()

    c.setFillColor(BLACK)
    c.rect(0, PAGE_HEIGHT - 49 * mm, PAGE_WIDTH, 49 * mm, fill=1, stroke=0)

    c.setFillColor(RED)
    c.rect(0, PAGE_HEIGHT - 51 * mm, 82 * mm, 2 * mm, fill=1, stroke=0)

    draw_skull(c, 21 * mm, PAGE_HEIGHT - 23 * mm, 27 * mm)

    c.setFillColor(WHITE)
    c.setFont("Helvetica-Bold", 25)
    c.drawString(39 * mm, PAGE_HEIGHT - 24 * mm, "Blog")

    c.setFillColor(RED)
    c.drawString(61 * mm, PAGE_HEIGHT - 24 * mm, "Ways")

    c.setFillColor(WHITE)
    c.setFont("Helvetica", 7.5)
    c.drawString(39 * mm, PAGE_HEIGHT - 30 * mm, "BLOG MANAGEMENT SYSTEM")

    c.setFont("Helvetica-Bold", 21)
    c.drawRightString(PAGE_WIDTH - 16 * mm, PAGE_HEIGHT - 20 * mm, "SUBSCRIPTION")
    c.drawRightString(PAGE_WIDTH - 16 * mm, PAGE_HEIGHT - 29 * mm, "INVOICE")

    c.setStrokeColor(RED)
    c.setLineWidth(1.5)
    c.line(
        PAGE_WIDTH - 62 * mm,
        PAGE_HEIGHT - 33 * mm,
        PAGE_WIDTH - 16 * mm,
        PAGE_HEIGHT - 33 * mm
    )

    c.saveState()
    try:
        c.setFillAlpha(0.055)
    except AttributeError:
        pass
    draw_skull(c, PAGE_WIDTH / 2, PAGE_HEIGHT * 0.46, 145 * mm, alpha=0.8)
    c.restoreState()

    c.setFillColor(BLACK)
    c.rect(0, 0, PAGE_WIDTH, 31 * mm, fill=1, stroke=0)

    c.setFillColor(RED)
    c.rect(0, 31 * mm, PAGE_WIDTH, 1.5 * mm, fill=1, stroke=0)

    c.setFillColor(WHITE)
    c.setFont("Helvetica-Bold", 8)
    c.drawCentredString(PAGE_WIDTH / 2, 19 * mm, "BLOGWAYS  •  BLOG MANAGEMENT SYSTEM")

    c.setFillColor(colors.HexColor("#AEB4BD"))
    c.setFont("Helvetica", 6.8)
    c.drawCentredString(PAGE_WIDTH / 2, 14 * mm, "This is a computer-generated invoice.")

    c.restoreState()


def money(value):
    return f"Rs. {float(value):,.2f}"


def date_text(value):
    return value.strftime("%d %b %Y") if isinstance(value, datetime) else str(value)


def generate_invoice(
    username: str,
    plan_name: str,
    price,
    start_date: datetime,
    end_date: datetime,
    transaction_id: str,
):
    invoice_id = f"INV-{datetime.now().year}-{uuid.uuid4().hex[:8].upper()}"
    filename = f"{invoice_id}.pdf"
    output = INVOICE_DIR / filename

    body = ParagraphStyle(
        "body",
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        textColor=TEXT,
    )

    small = ParagraphStyle(
        "small",
        fontName="Helvetica",
        fontSize=7.5,
        leading=10,
        textColor=MUTED,
    )

    label = ParagraphStyle(
        "label",
        fontName="Helvetica-Bold",
        fontSize=7.5,
        leading=10,
        textColor=RED,
    )

    title = ParagraphStyle(
        "title",
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor=TEXT,
    )

    right = ParagraphStyle(
        "right",
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        alignment=TA_RIGHT,
        textColor=TEXT,
    )

    center = ParagraphStyle(
        "center",
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        alignment=TA_CENTER,
        textColor=TEXT,
    )

    doc = SimpleDocTemplate(
        str(output),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=55 * mm,
        bottomMargin=38 * mm,
        title=f"BlogWays Subscription Invoice {invoice_id}",
        author="BlogWays",
    )

    story = []

    invoice_info = Table(
        [[
            Paragraph(
                f"<b>Invoice No.</b><br/><font color='#B91C1C' size='13'><b>{invoice_id}</b></font>",
                body
            ),
            Paragraph(
                f"<b>Invoice Date</b> : {date_text(start_date)}<br/>"
                f"<b>Due Date</b> : {date_text(end_date)}<br/>"
                f"<b>Status</b> : <font color='#15803D'><b>✓ PAID</b></font><br/>"
                f"<b>Payment Date</b> : {date_text(start_date)}",
                right
            )
        ]],
        colWidths=[70 * mm, 105 * mm],
    )

    invoice_info.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.8, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]))

    story += [invoice_info, Spacer(1, 7 * mm)]

    customer = [
        Paragraph("BILLED TO", label),
        Spacer(1, 2 * mm),
        Paragraph(username, title),
        Paragraph("Subscription customer", small),
    ]

    transaction = [
        Paragraph("TRANSACTION ID", label),
        Paragraph(f"<b>{transaction_id}</b>", body),
        Spacer(1, 2 * mm),
        Paragraph("PAYMENT STATUS", label),
        Paragraph("<font color='#15803D'><b>✓ PAYMENT SUCCESSFUL</b></font>", body),
    ]

    top = Table([[customer, transaction]], colWidths=[86 * mm, 89 * mm])
    top.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))

    story += [top, Spacer(1, 6 * mm)]

    plan_box = Table(
        [[
            Paragraph(
                f"<font color='#B91C1C'><b>SUBSCRIPTION PLAN</b></font><br/>"
                f"<font size='18'><b>{plan_name.upper()}</b></font><br/>"
                f"<font color='#68707C'>Monthly Subscription</font>",
                body
            ),
            Paragraph(
                f"<font color='#B91C1C'><b>BILLING PERIOD</b></font><br/>"
                f"<b>{date_text(start_date)}</b><br/>to <b>{date_text(end_date)}</b>",
                body
            )
        ]],
        colWidths=[86 * mm, 89 * mm],
    )

    plan_box.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.8, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 11),
        ("RIGHTPADDING", (0, 0), (-1, -1), 11),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("LINEBEFORE", (1, 0), (1, 0), 0.6, BORDER),
    ]))

    story += [plan_box, Spacer(1, 6 * mm)]

    items = Table(
        [
            [
                Paragraph("<b>DESCRIPTION</b>", body),
                Paragraph("<b>QTY</b>", center),
                Paragraph("<b>UNIT PRICE</b>", right),
                Paragraph("<b>AMOUNT</b>", right),
            ],
            [
                Paragraph(
                    f"<b>{plan_name} Subscription</b><br/>"
                    f"<font color='#68707C'>Access to the features included in your plan.</font>",
                    body
                ),
                Paragraph("1", center),
                Paragraph(money(price), right),
                Paragraph(f"<b>{money(price)}</b>", right),
            ]
        ],
        colWidths=[86 * mm, 19 * mm, 34 * mm, 36 * mm],
    )

    items.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BLACK),
        ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
        ("BOX", (0, 0), (-1, -1), 0.8, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))

    story += [items, Spacer(1, 6 * mm)]

    totals = Table(
        [[
            Paragraph(
                f"<font color='#B91C1C'><b>TRANSACTION DETAILS</b></font><br/><br/>"
                f"<b>Transaction ID</b><br/>{transaction_id}<br/><br/>"
                f"<b>Payment Method</b><br/>Online Payment<br/><br/>"
                f"<b>Payment Status</b><br/>"
                f"<font color='#15803D'><b>✓ PAYMENT SUCCESSFUL</b></font>",
                body
            ),
            Paragraph(
                f"Subtotal <b>{money(price)}</b><br/><br/>"
                f"Tax (0%) <b>Rs. 0.00</b><br/><br/>"
                f"<font color='#B91C1C' size='14'><b>TOTAL</b></font> "
                f"<font color='#B91C1C' size='14'><b>{money(price)}</b></font>",
                right
            )
        ]],
        colWidths=[86 * mm, 89 * mm],
    )

    totals.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.8, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))

    story += [
        totals,
        Spacer(1, 7 * mm),
        Paragraph(
            "<b>Thank you for choosing BlogWays!</b> "
            "We appreciate your trust in our platform.",
            center
        ),
    ]

    doc.build(story, onFirstPage=draw_page)

    return f"/media/invoices/{filename}"