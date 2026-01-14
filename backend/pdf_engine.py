"""
Professional Document Engine for SERAMA ERP
Generates high-quality PDF invoices and quotes with modern design
"""

from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, HRFlowable
from reportlab.lib.units import cm, mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from datetime import datetime
import os


class DocumentConfig:
    """Configuration for document generation"""
    def __init__(self, config_dict: dict = None):
        config = config_dict or {}
        self.company_name = config.get('company_name', 'SERAMA')
        self.company_cif = config.get('company_cif', 'B12345678')
        self.company_address = config.get('company_address', 'Barcelona, España')
        self.company_phone = config.get('company_phone', '+34 600 000 000')
        self.company_email = config.get('company_email', 'info@serama.es')
        self.primary_color = config.get('primary_color', '#1E3A5F')
        self.accent_color = config.get('accent_color', '#2563EB')
        self.show_logo = config.get('show_logo', True)
        self.logo_url = config.get('logo_url', '')
        self.legal_text = config.get('legal_text', 
            'Los trabajos se realizarán conforme a las condiciones indicadas. '
            'Presupuesto válido según plazo indicado. Precios sin IVA salvo indicación contraria.')
        self.payment_info = config.get('payment_info', 
            'Forma de pago: Transferencia bancaria\n'
            'IBAN: ES00 0000 0000 0000 0000 0000\n'
            'Titular: SERAMA Reformas S.L.')
        self.show_iva = config.get('show_iva', True)
        self.show_irpf = config.get('show_irpf', False)
        self.irpf_percent = config.get('irpf_percent', 15)
        self.iva_percent = config.get('iva_percent', 21)


def hex_to_color(hex_color: str):
    """Convert hex color to reportlab color"""
    hex_color = hex_color.lstrip('#')
    r = int(hex_color[0:2], 16) / 255
    g = int(hex_color[2:4], 16) / 255
    b = int(hex_color[4:6], 16) / 255
    return colors.Color(r, g, b)


def create_styles(config: DocumentConfig):
    """Create paragraph styles for the document"""
    primary = hex_to_color(config.primary_color)
    accent = hex_to_color(config.accent_color)
    
    styles = getSampleStyleSheet()
    
    # Company name style
    styles.add(ParagraphStyle(
        'CompanyName',
        parent=styles['Normal'],
        fontSize=24,
        textColor=primary,
        fontName='Helvetica-Bold',
        spaceAfter=2*mm
    ))
    
    # Document title
    styles.add(ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontSize=14,
        textColor=colors.gray,
        fontName='Helvetica',
        spaceAfter=5*mm
    ))
    
    # Section header
    styles.add(ParagraphStyle(
        'SectionHeader',
        parent=styles['Normal'],
        fontSize=11,
        textColor=primary,
        fontName='Helvetica-Bold',
        spaceBefore=8*mm,
        spaceAfter=3*mm
    ))
    
    # Normal text
    styles.add(ParagraphStyle(
        'NormalText',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.black,
        fontName='Helvetica',
        leading=12
    ))
    
    # Small text for footer/legal
    styles.add(ParagraphStyle(
        'SmallText',
        parent=styles['Normal'],
        fontSize=7,
        textColor=colors.gray,
        fontName='Helvetica',
        leading=10
    ))
    
    # Total amount
    styles.add(ParagraphStyle(
        'TotalAmount',
        parent=styles['Normal'],
        fontSize=16,
        textColor=primary,
        fontName='Helvetica-Bold',
        alignment=TA_RIGHT
    ))
    
    # Right aligned text
    styles.add(ParagraphStyle(
        'RightText',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.black,
        fontName='Helvetica',
        alignment=TA_RIGHT
    ))
    
    # Partida header (for quotes)
    styles.add(ParagraphStyle(
        'PartidaHeader',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.white,
        fontName='Helvetica-Bold',
        backColor=primary
    ))
    
    # Subpartida text
    styles.add(ParagraphStyle(
        'SubpartidaText',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.HexColor('#374151'),
        fontName='Helvetica',
        leftIndent=10*mm
    ))
    
    return styles


def generate_factura_pdf(factura: dict, cliente: dict, config: DocumentConfig) -> BytesIO:
    """
    Generate a professional invoice PDF
    
    Args:
        factura: Invoice data dictionary
        cliente: Client data dictionary  
        config: Document configuration
    
    Returns:
        BytesIO buffer containing the PDF
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, 
        pagesize=A4, 
        rightMargin=1.5*cm, 
        leftMargin=1.5*cm, 
        topMargin=1.5*cm, 
        bottomMargin=2*cm
    )
    
    styles = create_styles(config)
    primary_color = hex_to_color(config.primary_color)
    accent_color = hex_to_color(config.accent_color)
    
    elements = []
    
    # ========== HEADER SECTION ==========
    # Company info and Invoice number side by side
    header_data = [
        [
            # Left: Company info
            Paragraph(config.company_name, styles['CompanyName']),
            # Right: Invoice number box
            ''
        ],
        [
            Paragraph(f"{config.company_cif}<br/>{config.company_address}<br/>Tel: {config.company_phone}<br/>{config.company_email}", 
                     styles['NormalText']),
            ''
        ]
    ]
    
    # Create invoice number box
    invoice_box_data = [
        [Paragraph('<b>FACTURA</b>', ParagraphStyle('InvTitle', fontSize=12, textColor=colors.white, alignment=TA_CENTER))],
        [Paragraph(f"<b>{factura.get('numero', 'N/A')}</b>", ParagraphStyle('InvNum', fontSize=14, textColor=primary_color, alignment=TA_CENTER, fontName='Helvetica-Bold'))],
    ]
    invoice_box = Table(invoice_box_data, colWidths=[5*cm])
    invoice_box.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, 0), primary_color),
        ('BACKGROUND', (0, 1), (0, 1), colors.HexColor('#F3F4F6')),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('BOX', (0, 0), (-1, -1), 1, primary_color),
    ]))
    
    header_data[0][1] = invoice_box
    
    header_table = Table(header_data, colWidths=[11*cm, 6*cm])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 8*mm))
    
    # ========== DATES ROW ==========
    dates_data = [[
        Paragraph(f"<b>Fecha emisión:</b> {factura.get('fecha_emision', '')}", styles['NormalText']),
        Paragraph(f"<b>Fecha vencimiento:</b> {factura.get('fecha_vencimiento', '')}", styles['NormalText']),
    ]]
    dates_table = Table(dates_data, colWidths=[8.5*cm, 8.5*cm])
    dates_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F9FAFB')),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E7EB')),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
    ]))
    elements.append(dates_table)
    elements.append(Spacer(1, 6*mm))
    
    # ========== CLIENT INFO ==========
    elements.append(Paragraph('DATOS DEL CLIENTE', styles['SectionHeader']))
    
    cliente_nombre = cliente.get('nombre', 'Cliente') if cliente else 'Cliente'
    cliente_direccion = cliente.get('direccion', '') if cliente else ''
    cliente_telefono = cliente.get('telefono', '') if cliente else ''
    cliente_email = cliente.get('email', '') if cliente else ''
    cliente_nif = cliente.get('nif', '') if cliente else ''
    
    cliente_info = f"<b>{cliente_nombre}</b>"
    if cliente_nif:
        cliente_info += f"<br/>NIF/CIF: {cliente_nif}"
    if cliente_direccion:
        cliente_info += f"<br/>{cliente_direccion}"
    if cliente_telefono:
        cliente_info += f"<br/>Tel: {cliente_telefono}"
    if cliente_email:
        cliente_info += f"<br/>{cliente_email}"
    
    client_box = Table([[Paragraph(cliente_info, styles['NormalText'])]], colWidths=[17*cm])
    client_box.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F9FAFB')),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E7EB')),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
    ]))
    elements.append(client_box)
    elements.append(Spacer(1, 6*mm))
    
    # ========== CONCEPT ==========
    if factura.get('concepto'):
        elements.append(Paragraph('CONCEPTO', styles['SectionHeader']))
        elements.append(Paragraph(factura.get('concepto', ''), styles['NormalText']))
        elements.append(Spacer(1, 4*mm))
    
    # ========== ITEMS TABLE ==========
    elements.append(Paragraph('DETALLE', styles['SectionHeader']))
    
    # Table header
    table_data = [[
        Paragraph('<b>Descripción</b>', ParagraphStyle('TH', fontSize=9, textColor=colors.white)),
        Paragraph('<b>Uds.</b>', ParagraphStyle('TH', fontSize=9, textColor=colors.white, alignment=TA_CENTER)),
        Paragraph('<b>Precio</b>', ParagraphStyle('TH', fontSize=9, textColor=colors.white, alignment=TA_RIGHT)),
        Paragraph('<b>Importe</b>', ParagraphStyle('TH', fontSize=9, textColor=colors.white, alignment=TA_RIGHT)),
    ]]
    
    # Table rows
    items = factura.get('items', [])
    if not items:
        # If no items, create a single row with the total
        items = [{'descripcion': factura.get('concepto', 'Servicios'), 'cantidad': 1, 'precio_unitario': factura.get('subtotal', 0)}]
    
    for item in items:
        cantidad = item.get('cantidad', 1)
        precio = item.get('precio_unitario', 0)
        total_item = cantidad * precio
        table_data.append([
            Paragraph(item.get('descripcion', ''), styles['NormalText']),
            Paragraph(str(cantidad), ParagraphStyle('TD', fontSize=9, alignment=TA_CENTER)),
            Paragraph(f"{precio:,.2f} €", ParagraphStyle('TD', fontSize=9, alignment=TA_RIGHT)),
            Paragraph(f"{total_item:,.2f} €", ParagraphStyle('TD', fontSize=9, alignment=TA_RIGHT, fontName='Helvetica-Bold')),
        ])
    
    items_table = Table(table_data, colWidths=[9*cm, 2*cm, 3*cm, 3*cm])
    items_table.setStyle(TableStyle([
        # Header row
        ('BACKGROUND', (0, 0), (-1, 0), primary_color),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        # All cells
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'CENTER'),
        ('ALIGN', (2, 0), (-1, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        # Alternating row colors
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F9FAFB')]),
        # Grid
        ('LINEBELOW', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E7EB')),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#D1D5DB')),
    ]))
    elements.append(items_table)
    elements.append(Spacer(1, 6*mm))
    
    # ========== TOTALS SECTION ==========
    subtotal = factura.get('subtotal', 0)
    iva_percent = factura.get('iva', config.iva_percent) if config.show_iva else 0
    iva_amount = subtotal * iva_percent / 100 if config.show_iva else 0
    
    irpf_amount = 0
    if config.show_irpf:
        irpf_amount = subtotal * config.irpf_percent / 100
    
    total = subtotal + iva_amount - irpf_amount
    
    totals_data = [
        ['', '', Paragraph('<b>Base Imponible:</b>', styles['RightText']), 
         Paragraph(f"<b>{subtotal:,.2f} €</b>", styles['RightText'])],
    ]
    
    if config.show_iva:
        totals_data.append([
            '', '', 
            Paragraph(f'<b>IVA ({iva_percent}%):</b>', styles['RightText']),
            Paragraph(f"<b>{iva_amount:,.2f} €</b>", styles['RightText'])
        ])
    
    if config.show_irpf:
        totals_data.append([
            '', '',
            Paragraph(f'<b>IRPF (-{config.irpf_percent}%):</b>', styles['RightText']),
            Paragraph(f"<b>-{irpf_amount:,.2f} €</b>", styles['RightText'])
        ])
    
    totals_table = Table(totals_data, colWidths=[9*cm, 2*cm, 3*cm, 3*cm])
    totals_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(totals_table)
    
    # Total final box
    total_box_data = [[
        Paragraph('TOTAL A PAGAR', ParagraphStyle('TotalLabel', fontSize=10, textColor=colors.white, fontName='Helvetica-Bold')),
        Paragraph(f"{total:,.2f} €", ParagraphStyle('TotalValue', fontSize=14, textColor=colors.white, fontName='Helvetica-Bold', alignment=TA_RIGHT))
    ]]
    total_box = Table(total_box_data, colWidths=[10*cm, 7*cm])
    total_box.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), primary_color),
        ('ALIGN', (0, 0), (0, 0), 'LEFT'),
        ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 12),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('LEFTPADDING', (0, 0), (-1, -1), 15),
        ('RIGHTPADDING', (0, 0), (-1, -1), 15),
    ]))
    elements.append(Spacer(1, 4*mm))
    elements.append(total_box)
    
    # ========== PAYMENT INFO ==========
    elements.append(Spacer(1, 10*mm))
    elements.append(Paragraph('INFORMACIÓN DE PAGO', styles['SectionHeader']))
    
    payment_box = Table([[Paragraph(config.payment_info.replace('\n', '<br/>'), styles['NormalText'])]], colWidths=[17*cm])
    payment_box.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#FEF3C7')),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#F59E0B')),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
    ]))
    elements.append(payment_box)
    
    # ========== FOOTER / LEGAL ==========
    elements.append(Spacer(1, 10*mm))
    elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor('#E5E7EB')))
    elements.append(Spacer(1, 3*mm))
    elements.append(Paragraph(config.legal_text, styles['SmallText']))
    
    # Build PDF
    doc.build(elements)
    buffer.seek(0)
    return buffer


def generate_presupuesto_pdf(presupuesto: dict, cliente: dict, config: DocumentConfig) -> BytesIO:
    """
    Generate a professional quote PDF with partidas and subpartidas support
    
    Args:
        presupuesto: Quote data dictionary (supports partidas structure)
        cliente: Client data dictionary
        config: Document configuration
    
    Returns:
        BytesIO buffer containing the PDF
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=1.5*cm,
        leftMargin=1.5*cm,
        topMargin=1.5*cm,
        bottomMargin=2*cm
    )
    
    styles = create_styles(config)
    primary_color = hex_to_color(config.primary_color)
    accent_color = hex_to_color(config.accent_color)
    
    elements = []
    
    # ========== HEADER SECTION ==========
    header_data = [
        [
            Paragraph(config.company_name, styles['CompanyName']),
            ''
        ],
        [
            Paragraph(f"{config.company_cif}<br/>{config.company_address}<br/>Tel: {config.company_phone}<br/>{config.company_email}",
                     styles['NormalText']),
            ''
        ]
    ]
    
    # Quote number box
    quote_box_data = [
        [Paragraph('<b>PRESUPUESTO</b>', ParagraphStyle('QuoteTitle', fontSize=12, textColor=colors.white, alignment=TA_CENTER))],
        [Paragraph(f"<b>{presupuesto.get('numero', 'N/A')}</b>", ParagraphStyle('QuoteNum', fontSize=14, textColor=primary_color, alignment=TA_CENTER, fontName='Helvetica-Bold'))],
    ]
    quote_box = Table(quote_box_data, colWidths=[5*cm])
    quote_box.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, 0), primary_color),
        ('BACKGROUND', (0, 1), (0, 1), colors.HexColor('#F3F4F6')),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('BOX', (0, 0), (-1, -1), 1, primary_color),
    ]))
    
    header_data[0][1] = quote_box
    
    header_table = Table(header_data, colWidths=[11*cm, 6*cm])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 8*mm))
    
    # ========== DATES AND VALIDITY ==========
    created_at = presupuesto.get('created_at', '')
    if isinstance(created_at, str) and len(created_at) >= 10:
        fecha_str = created_at[:10]
    else:
        fecha_str = datetime.now().strftime('%Y-%m-%d')
    
    validez = presupuesto.get('validez_dias', 30)
    
    dates_data = [[
        Paragraph(f"<b>Fecha:</b> {fecha_str}", styles['NormalText']),
        Paragraph(f"<b>Validez:</b> {validez} días", styles['NormalText']),
        Paragraph(f"<b>Versión:</b> {presupuesto.get('version', 1)}", styles['NormalText']),
    ]]
    dates_table = Table(dates_data, colWidths=[6*cm, 5.5*cm, 5.5*cm])
    dates_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F9FAFB')),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E7EB')),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
    ]))
    elements.append(dates_table)
    elements.append(Spacer(1, 6*mm))
    
    # ========== CLIENT INFO ==========
    elements.append(Paragraph('DATOS DEL CLIENTE', styles['SectionHeader']))
    
    cliente_nombre = cliente.get('nombre', 'Cliente') if cliente else 'Cliente'
    cliente_direccion = cliente.get('direccion', '') if cliente else ''
    cliente_telefono = cliente.get('telefono', '') if cliente else ''
    cliente_email = cliente.get('email', '') if cliente else ''
    
    cliente_info = f"<b>{cliente_nombre}</b>"
    if cliente_direccion:
        cliente_info += f"<br/>{cliente_direccion}"
    if cliente_telefono:
        cliente_info += f"<br/>Tel: {cliente_telefono}"
    if cliente_email:
        cliente_info += f"<br/>{cliente_email}"
    
    client_box = Table([[Paragraph(cliente_info, styles['NormalText'])]], colWidths=[17*cm])
    client_box.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F9FAFB')),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E7EB')),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
    ]))
    elements.append(client_box)
    elements.append(Spacer(1, 6*mm))
    
    # ========== PROJECT DESCRIPTION ==========
    elements.append(Paragraph('DESCRIPCIÓN DEL PROYECTO', styles['SectionHeader']))
    elements.append(Paragraph(f"<b>{presupuesto.get('titulo', '')}</b>", styles['NormalText']))
    if presupuesto.get('descripcion'):
        elements.append(Spacer(1, 2*mm))
        elements.append(Paragraph(presupuesto.get('descripcion', ''), styles['NormalText']))
    elements.append(Spacer(1, 6*mm))
    
    # ========== PARTIDAS / ITEMS ==========
    elements.append(Paragraph('DESGLOSE DE TRABAJOS', styles['SectionHeader']))
    
    # Check if we have partidas structure or simple items
    partidas = presupuesto.get('partidas', [])
    items = presupuesto.get('items', [])
    
    grand_total = 0
    
    if partidas and len(partidas) > 0:
        # Advanced structure with partidas
        for idx, partida in enumerate(partidas, 1):
            # Partida header
            partida_header = Table([[
                Paragraph(f"<b>{idx}. {partida.get('nombre', 'Partida')}</b>", 
                         ParagraphStyle('PH', fontSize=10, textColor=colors.white, fontName='Helvetica-Bold'))
            ]], colWidths=[17*cm])
            partida_header.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), primary_color),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ]))
            elements.append(partida_header)
            
            # Subpartidas table
            subpartidas = partida.get('subpartidas', [])
            if subpartidas:
                sub_data = [[
                    Paragraph('<b>Concepto</b>', ParagraphStyle('STH', fontSize=8, textColor=colors.HexColor('#6B7280'))),
                    Paragraph('<b>Ud.</b>', ParagraphStyle('STH', fontSize=8, textColor=colors.HexColor('#6B7280'), alignment=TA_CENTER)),
                    Paragraph('<b>Cant.</b>', ParagraphStyle('STH', fontSize=8, textColor=colors.HexColor('#6B7280'), alignment=TA_CENTER)),
                    Paragraph('<b>Precio</b>', ParagraphStyle('STH', fontSize=8, textColor=colors.HexColor('#6B7280'), alignment=TA_RIGHT)),
                    Paragraph('<b>Importe</b>', ParagraphStyle('STH', fontSize=8, textColor=colors.HexColor('#6B7280'), alignment=TA_RIGHT)),
                ]]
                
                partida_total = 0
                for sub in subpartidas:
                    cantidad = sub.get('cantidad', 1)
                    precio = sub.get('precio_unitario', 0)
                    importe = cantidad * precio
                    partida_total += importe
                    
                    sub_data.append([
                        Paragraph(sub.get('descripcion', ''), styles['NormalText']),
                        Paragraph(sub.get('unidad', 'ud'), ParagraphStyle('STD', fontSize=9, alignment=TA_CENTER)),
                        Paragraph(f"{cantidad:.2f}", ParagraphStyle('STD', fontSize=9, alignment=TA_CENTER)),
                        Paragraph(f"{precio:,.2f} €", ParagraphStyle('STD', fontSize=9, alignment=TA_RIGHT)),
                        Paragraph(f"{importe:,.2f} €", ParagraphStyle('STD', fontSize=9, alignment=TA_RIGHT, fontName='Helvetica-Bold')),
                    ])
                
                grand_total += partida_total
                
                # Subtotal row
                sub_data.append([
                    Paragraph('', styles['NormalText']),
                    Paragraph('', styles['NormalText']),
                    Paragraph('', styles['NormalText']),
                    Paragraph(f'<b>Subtotal {partida.get("nombre", "")}:</b>', ParagraphStyle('SubT', fontSize=9, alignment=TA_RIGHT)),
                    Paragraph(f"<b>{partida_total:,.2f} €</b>", ParagraphStyle('SubT', fontSize=9, alignment=TA_RIGHT, fontName='Helvetica-Bold')),
                ])
                
                sub_table = Table(sub_data, colWidths=[7*cm, 1.5*cm, 2*cm, 3*cm, 3.5*cm])
                sub_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#F3F4F6')),
                    ('ALIGN', (0, 0), (0, -1), 'LEFT'),
                    ('ALIGN', (1, 0), (2, -1), 'CENTER'),
                    ('ALIGN', (3, 0), (-1, -1), 'RIGHT'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('TOPPADDING', (0, 0), (-1, -1), 6),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                    ('LEFTPADDING', (0, 0), (-1, -1), 8),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 8),
                    ('LINEBELOW', (0, 0), (-1, -2), 0.5, colors.HexColor('#E5E7EB')),
                    ('LINEABOVE', (0, -1), (-1, -1), 1, colors.HexColor('#D1D5DB')),
                    ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#F9FAFB')),
                ]))
                elements.append(sub_table)
            
            elements.append(Spacer(1, 4*mm))
    
    elif items and len(items) > 0:
        # Simple items structure (legacy support)
        table_data = [[
            Paragraph('<b>Descripción</b>', ParagraphStyle('TH', fontSize=9, textColor=colors.white)),
            Paragraph('<b>Ud.</b>', ParagraphStyle('TH', fontSize=9, textColor=colors.white, alignment=TA_CENTER)),
            Paragraph('<b>Cant.</b>', ParagraphStyle('TH', fontSize=9, textColor=colors.white, alignment=TA_CENTER)),
            Paragraph('<b>Precio</b>', ParagraphStyle('TH', fontSize=9, textColor=colors.white, alignment=TA_RIGHT)),
            Paragraph('<b>Importe</b>', ParagraphStyle('TH', fontSize=9, textColor=colors.white, alignment=TA_RIGHT)),
        ]]
        
        for item in items:
            cantidad = item.get('cantidad', 1)
            precio = item.get('precio_unitario', 0)
            importe = cantidad * precio
            grand_total += importe
            
            table_data.append([
                Paragraph(item.get('descripcion', ''), styles['NormalText']),
                Paragraph(item.get('unidad', 'ud'), ParagraphStyle('TD', fontSize=9, alignment=TA_CENTER)),
                Paragraph(f"{cantidad:.2f}", ParagraphStyle('TD', fontSize=9, alignment=TA_CENTER)),
                Paragraph(f"{precio:,.2f} €", ParagraphStyle('TD', fontSize=9, alignment=TA_RIGHT)),
                Paragraph(f"{importe:,.2f} €", ParagraphStyle('TD', fontSize=9, alignment=TA_RIGHT, fontName='Helvetica-Bold')),
            ])
        
        items_table = Table(table_data, colWidths=[7*cm, 1.5*cm, 2*cm, 3*cm, 3.5*cm])
        items_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), primary_color),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (2, -1), 'CENTER'),
            ('ALIGN', (3, 0), (-1, -1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F9FAFB')]),
            ('LINEBELOW', (0, 0), (-1, -1), 0.5, colors.HexColor('#E5E7EB')),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#D1D5DB')),
        ]))
        elements.append(items_table)
    
    # Use stored total or calculated total
    if grand_total == 0:
        grand_total = presupuesto.get('subtotal', presupuesto.get('total', 0))
    
    elements.append(Spacer(1, 6*mm))
    
    # ========== TOTALS SECTION ==========
    # Use presupuesto's IVA settings if available, otherwise use config
    subtotal = grand_total
    iva_percent = presupuesto.get('iva_percent', config.iva_percent if config.show_iva else 0)
    iva_amount = presupuesto.get('iva_amount', subtotal * iva_percent / 100) if config.show_iva else 0
    
    irpf_amount = 0
    if config.show_irpf:
        irpf_amount = subtotal * config.irpf_percent / 100
    
    total_final = presupuesto.get('total', subtotal + iva_amount - irpf_amount)
    
    totals_data = [
        ['', '', '', Paragraph('<b>Subtotal:</b>', styles['RightText']),
         Paragraph(f"<b>{subtotal:,.2f} €</b>", styles['RightText'])],
    ]
    
    if config.show_iva:
        totals_data.append([
            '', '', '',
            Paragraph(f'<b>IVA ({iva_percent}%):</b>', styles['RightText']),
            Paragraph(f"<b>{iva_amount:,.2f} €</b>", styles['RightText'])
        ])
    
    if config.show_irpf:
        totals_data.append([
            '', '', '',
            Paragraph(f'<b>IRPF (-{config.irpf_percent}%):</b>', styles['RightText']),
            Paragraph(f"<b>-{irpf_amount:,.2f} €</b>", styles['RightText'])
        ])
    
    totals_table = Table(totals_data, colWidths=[7*cm, 1.5*cm, 2*cm, 3*cm, 3.5*cm])
    totals_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(totals_table)
    
    # Total box
    total_box_data = [[
        Paragraph('TOTAL PRESUPUESTO', ParagraphStyle('TotalLabel', fontSize=10, textColor=colors.white, fontName='Helvetica-Bold')),
        Paragraph(f"{total_final:,.2f} €", ParagraphStyle('TotalValue', fontSize=14, textColor=colors.white, fontName='Helvetica-Bold', alignment=TA_RIGHT))
    ]]
    total_box = Table(total_box_data, colWidths=[10*cm, 7*cm])
    total_box.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), primary_color),
        ('ALIGN', (0, 0), (0, 0), 'LEFT'),
        ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 12),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('LEFTPADDING', (0, 0), (-1, -1), 15),
        ('RIGHTPADDING', (0, 0), (-1, -1), 15),
    ]))
    elements.append(Spacer(1, 4*mm))
    elements.append(total_box)
    
    # ========== NOTES ==========
    if presupuesto.get('notas'):
        elements.append(Spacer(1, 8*mm))
        elements.append(Paragraph('OBSERVACIONES', styles['SectionHeader']))
        elements.append(Paragraph(presupuesto.get('notas', ''), styles['NormalText']))
    
    # ========== FOOTER / LEGAL ==========
    elements.append(Spacer(1, 10*mm))
    elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor('#E5E7EB')))
    elements.append(Spacer(1, 3*mm))
    elements.append(Paragraph(config.legal_text, styles['SmallText']))
    
    # Build PDF
    doc.build(elements)
    buffer.seek(0)
    return buffer
