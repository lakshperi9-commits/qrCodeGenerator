"""
QR Code Generator Utility
Generates QR codes for URLs and saves them as images
"""

import qrcode
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.moduledrawers.pil import RoundedModuleDrawer, SquareModuleDrawer
from qrcode.image.styles.colormasks import SolidFillColorMask
from PIL import Image
import io
import base64
from typing import Tuple, Optional, List


def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    """Convert hex color to RGB tuple."""
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


def generate_qr_code(
    data: str,
    size: int = 10,
    border: int = 2,
    fill_color: str = "#1a1a2e",
    back_color: str = "#ffffff",
    style: str = "rounded"
) -> Image.Image:
    """
    Generate a QR code image.
    
    Args:
        data: The data/URL to encode in the QR code
        size: Box size (controls overall size)
        border: Border size in boxes
        fill_color: Color of the QR code modules
        back_color: Background color
        style: 'rounded' or 'square' module style
    
    Returns:
        PIL Image object of the QR code
    """
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=size,
        border=border,
    )
    
    qr.add_data(data)
    qr.make(fit=True)
    
    # Choose module drawer based on style
    if style == "rounded":
        module_drawer = RoundedModuleDrawer()
    else:
        module_drawer = SquareModuleDrawer()
    
    # Convert hex colors to RGB tuples
    front_rgb = hex_to_rgb(fill_color)
    back_rgb = hex_to_rgb(back_color)
    
    # Create the QR code image with styling
    img = qr.make_image(
        image_factory=StyledPilImage,
        module_drawer=module_drawer,
        color_mask=SolidFillColorMask(
            back_color=back_rgb,
            front_color=front_rgb
        )
    )
    
    # Convert StyledPilImage to standard PIL Image for compatibility
    return img.convert('RGB')


def qr_to_base64(img: Image.Image, format: str = "PNG") -> str:
    """
    Convert a PIL Image to base64 string.
    
    Args:
        img: PIL Image object
        format: Image format (PNG, JPEG, etc.)
    
    Returns:
        Base64 encoded string of the image
    """
    buffer = io.BytesIO()
    img.save(buffer, format=format)
    buffer.seek(0)
    img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
    return img_base64


def qr_to_bytes(img: Image.Image, format: str = "PNG") -> bytes:
    """
    Convert a PIL Image to bytes.
    
    Args:
        img: PIL Image object
        format: Image format (PNG, JPEG, etc.)
    
    Returns:
        Bytes of the image
    """
    buffer = io.BytesIO()
    img.save(buffer, format=format)
    buffer.seek(0)
    return buffer.getvalue()


def generate_qr_with_logo(
    data: str,
    logo_path: Optional[str] = None,
    logo_size_ratio: float = 0.3,
    size: int = 10,
    border: int = 2,
    fill_color: str = "#1a1a2e",
    back_color: str = "#ffffff"
) -> Image.Image:
    """
    Generate a QR code with an optional logo in the center.
    
    Args:
        data: The data/URL to encode
        logo_path: Path to logo image (optional)
        logo_size_ratio: Size of logo relative to QR code (0.1 to 0.4)
        size: Box size
        border: Border size
        fill_color: Module color
        back_color: Background color
    
    Returns:
        PIL Image with QR code (and logo if provided)
    """
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=size,
        border=border,
    )
    
    qr.add_data(data)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color=fill_color, back_color=back_color).convert('RGB')
    
    if logo_path:
        try:
            logo = Image.open(logo_path)
            
            # Calculate logo size
            qr_width, qr_height = img.size
            logo_max_size = int(min(qr_width, qr_height) * logo_size_ratio)
            
            # Resize logo maintaining aspect ratio
            logo.thumbnail((logo_max_size, logo_max_size), Image.Resampling.LANCZOS)
            
            # Calculate position to center the logo
            logo_pos = (
                (qr_width - logo.size[0]) // 2,
                (qr_height - logo.size[1]) // 2
            )
            
            # Paste logo onto QR code
            if logo.mode == 'RGBA':
                img.paste(logo, logo_pos, logo)
            else:
                img.paste(logo, logo_pos)
                
        except Exception as e:
            print(f"Could not add logo: {e}")
    
    return img


def create_qr_data_uri(img: Image.Image) -> str:
    """
    Create a data URI for embedding QR code in HTML/Google Sheets.
    
    Args:
        img: PIL Image object
    
    Returns:
        Data URI string
    """
    base64_str = qr_to_base64(img)
    return f"data:image/png;base64,{base64_str}"


def batch_generate_qr_codes(
    urls: List[Tuple[str, str]],
    **qr_options
) -> List[Tuple[str, Image.Image, str]]:
    """
    Generate QR codes for multiple URLs.
    
    Args:
        urls: List of tuples (name, url)
        **qr_options: Options to pass to generate_qr_code
    
    Returns:
        List of tuples (name, image, base64_string)
    """
    results = []
    for name, url in urls:
        img = generate_qr_code(url, **qr_options)
        base64_str = qr_to_base64(img)
        results.append((name, img, base64_str))
    return results
