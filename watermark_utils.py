"""
Watermark Utility
Adds watermarks to PDF files
"""

import io
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.colors import Color
from PIL import Image


def create_watermark_pdf(
    watermark_text: str = "QR Code Generated",
    qr_image_bytes: bytes = None,
    position: str = "bottom-right"
) -> io.BytesIO:
    """
    Create a PDF with watermark text and optional QR code image.
    
    Args:
        watermark_text: Text to display as watermark
        qr_image_bytes: Optional QR code image bytes to embed
        position: Position of watermark ('bottom-right', 'bottom-left', 'top-right', 'top-left')
    
    Returns:
        BytesIO object containing the watermark PDF
    """
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    
    # Position calculations
    margin = 30
    qr_size = 60
    
    if position == "bottom-right":
        x = width - margin - qr_size
        y = margin
    elif position == "bottom-left":
        x = margin
        y = margin
    elif position == "top-right":
        x = width - margin - qr_size
        y = height - margin - qr_size
    else:  # top-left
        x = margin
        y = height - margin - qr_size
    
    # Add QR code if provided
    if qr_image_bytes:
        # Save QR image temporarily
        qr_img = Image.open(io.BytesIO(qr_image_bytes))
        qr_img = qr_img.resize((qr_size, qr_size), Image.Resampling.LANCZOS)
        
        # Convert to RGB if necessary
        if qr_img.mode == 'RGBA':
            background = Image.new('RGB', qr_img.size, (255, 255, 255))
            background.paste(qr_img, mask=qr_img.split()[3])
            qr_img = background
        
        # Save to temp buffer for reportlab
        img_buffer = io.BytesIO()
        qr_img.save(img_buffer, format='PNG')
        img_buffer.seek(0)
        
        # Draw QR code
        from reportlab.lib.utils import ImageReader
        c.drawImage(ImageReader(img_buffer), x, y, width=qr_size, height=qr_size)
    
    # Add watermark text below/above QR code
    c.setFont("Helvetica", 6)
    c.setFillColor(Color(0.5, 0.5, 0.5, alpha=0.7))
    
    if "bottom" in position:
        text_y = y + qr_size + 5
    else:
        text_y = y - 10
    
    c.drawString(x, text_y, watermark_text)
    
    c.save()
    buffer.seek(0)
    return buffer


def add_watermark_to_pdf(
    pdf_bytes: bytes,
    watermark_text: str = "QR Code Generated",
    qr_image_bytes: bytes = None,
    position: str = "bottom-right",
    all_pages: bool = False
) -> bytes:
    """
    Add a watermark to an existing PDF.
    
    Args:
        pdf_bytes: Original PDF file bytes
        watermark_text: Text for watermark
        qr_image_bytes: QR code image bytes to embed
        position: Position of watermark
        all_pages: If True, add to all pages; if False, only first page
    
    Returns:
        Watermarked PDF as bytes
    """
    # Create watermark PDF
    watermark_buffer = create_watermark_pdf(watermark_text, qr_image_bytes, position)
    watermark_pdf = PdfReader(watermark_buffer)
    watermark_page = watermark_pdf.pages[0]
    
    # Read original PDF
    original_pdf = PdfReader(io.BytesIO(pdf_bytes))
    output_pdf = PdfWriter()
    
    # Add watermark to pages
    for i, page in enumerate(original_pdf.pages):
        if all_pages or i == 0:
            page.merge_page(watermark_page)
        output_pdf.add_page(page)
    
    # Write to buffer
    output_buffer = io.BytesIO()
    output_pdf.write(output_buffer)
    output_buffer.seek(0)
    
    return output_buffer.getvalue()


def create_simple_text_watermark(
    text: str = "✓ QR Generated",
    opacity: float = 0.3
) -> io.BytesIO:
    """
    Create a simple diagonal text watermark PDF.
    """
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    
    c.saveState()
    c.setFillColor(Color(0.7, 0.7, 0.7, alpha=opacity))
    c.setFont("Helvetica-Bold", 40)
    
    # Rotate and draw text diagonally
    c.translate(width / 2, height / 2)
    c.rotate(45)
    c.drawCentredString(0, 0, text)
    
    c.restoreState()
    c.save()
    buffer.seek(0)
    return buffer

