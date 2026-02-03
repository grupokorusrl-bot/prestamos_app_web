import re
import os
import base64
import httpx
from typing import Optional, Dict, Tuple
from io import BytesIO

# Optional imports for different OCR providers
try:
    from google.cloud import vision
    GOOGLE_VISION_AVAILABLE = True
except ImportError:
    GOOGLE_VISION_AVAILABLE = False

try:
    import boto3
    AWS_TEXTRACT_AVAILABLE = True
except ImportError:
    AWS_TEXTRACT_AVAILABLE = False

try:
    import pytesseract
    from PIL import Image
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False


class OCRService:
    """
    Service for extracting cedula numbers from ID card images.
    Supports multiple OCR providers with automatic fallback.
    """

    # Dominican cedula patterns
    CEDULA_PATTERNS = [
        r'\b(\d{3})-?(\d{7})-?(\d)\b',      # 001-0000000-0 or 00100000000
        r'\b(\d{3})\s*(\d{7})\s*(\d)\b',     # With spaces
        r'\bCED(?:ULA)?[:\s]*(\d{3})-?(\d{7})-?(\d)\b',  # Preceded by CEDULA
    ]

    # Provider preference order
    PROVIDERS = ['google_vision', 'aws_textract', 'tesseract']

    def __init__(self, provider: Optional[str] = None):
        """
        Initialize OCR service with preferred provider.

        Args:
            provider: Specific provider to use, or None for auto-selection
        """
        self.provider = provider or os.getenv('OCR_PROVIDER', 'auto')
        self._init_provider()

    def _init_provider(self):
        """Initialize the selected OCR provider"""
        if self.provider == 'auto':
            # Auto-select based on availability
            if GOOGLE_VISION_AVAILABLE:
                self.provider = 'google_vision'
            elif AWS_TEXTRACT_AVAILABLE:
                self.provider = 'aws_textract'
            elif TESSERACT_AVAILABLE:
                self.provider = 'tesseract'
            else:
                self.provider = 'none'

        # Initialize specific provider
        if self.provider == 'google_vision' and GOOGLE_VISION_AVAILABLE:
            self.vision_client = vision.ImageAnnotatorClient()
        elif self.provider == 'aws_textract' and AWS_TEXTRACT_AVAILABLE:
            self.textract_client = boto3.client('textract')

    async def extract_cedula_from_url(self, image_url: str) -> Dict:
        """
        Extract cedula from an image URL.

        Args:
            image_url: URL of the image to process

        Returns:
            Dict with cedula, confidence, raw_text, and provider used
        """
        try:
            # Download the image
            async with httpx.AsyncClient() as client:
                response = await client.get(image_url, timeout=30.0)
                response.raise_for_status()
                image_bytes = response.content

            return await self.extract_cedula_from_bytes(image_bytes)

        except Exception as e:
            return {
                "success": False,
                "cedula": None,
                "confidence": 0,
                "error": f"Failed to download image: {str(e)}",
                "provider": self.provider
            }

    async def extract_cedula_from_bytes(self, image_bytes: bytes) -> Dict:
        """
        Extract cedula from image bytes.

        Args:
            image_bytes: Raw image data

        Returns:
            Dict with cedula, confidence, raw_text, and provider used
        """
        # Try primary provider
        result = await self._extract_with_provider(image_bytes, self.provider)

        # If failed, try fallback providers
        if not result.get('success') and self.provider != 'tesseract':
            for fallback in self.PROVIDERS:
                if fallback != self.provider:
                    result = await self._extract_with_provider(image_bytes, fallback)
                    if result.get('success'):
                        break

        return result

    async def _extract_with_provider(self, image_bytes: bytes, provider: str) -> Dict:
        """Extract text using specific provider"""
        try:
            if provider == 'google_vision' and GOOGLE_VISION_AVAILABLE:
                return await self._extract_google_vision(image_bytes)
            elif provider == 'aws_textract' and AWS_TEXTRACT_AVAILABLE:
                return await self._extract_aws_textract(image_bytes)
            elif provider == 'tesseract' and TESSERACT_AVAILABLE:
                return await self._extract_tesseract(image_bytes)
            else:
                return {
                    "success": False,
                    "cedula": None,
                    "confidence": 0,
                    "error": f"Provider {provider} not available",
                    "provider": provider
                }
        except Exception as e:
            return {
                "success": False,
                "cedula": None,
                "confidence": 0,
                "error": str(e),
                "provider": provider
            }

    async def _extract_google_vision(self, image_bytes: bytes) -> Dict:
        """Extract using Google Cloud Vision"""
        image = vision.Image(content=image_bytes)
        response = self.vision_client.text_detection(image=image)

        if response.error.message:
            raise Exception(response.error.message)

        texts = response.text_annotations
        if not texts:
            return {
                "success": False,
                "cedula": None,
                "confidence": 0,
                "raw_text": "",
                "error": "No text detected",
                "provider": "google_vision"
            }

        raw_text = texts[0].description
        cedula, confidence = self._find_cedula_in_text(raw_text)

        return {
            "success": cedula is not None,
            "cedula": cedula,
            "confidence": confidence,
            "raw_text": raw_text[:500],  # Limit stored text
            "provider": "google_vision"
        }

    async def _extract_aws_textract(self, image_bytes: bytes) -> Dict:
        """Extract using AWS Textract"""
        response = self.textract_client.detect_document_text(
            Document={'Bytes': image_bytes}
        )

        # Combine all detected text
        lines = []
        for block in response['Blocks']:
            if block['BlockType'] == 'LINE':
                lines.append(block['Text'])

        raw_text = '\n'.join(lines)
        cedula, confidence = self._find_cedula_in_text(raw_text)

        return {
            "success": cedula is not None,
            "cedula": cedula,
            "confidence": confidence,
            "raw_text": raw_text[:500],
            "provider": "aws_textract"
        }

    async def _extract_tesseract(self, image_bytes: bytes) -> Dict:
        """Extract using local Tesseract OCR"""
        # Open image with PIL
        image = Image.open(BytesIO(image_bytes))

        # Convert to RGB if necessary
        if image.mode != 'RGB':
            image = image.convert('RGB')

        # Extract text
        raw_text = pytesseract.image_to_string(image, lang='spa')
        cedula, confidence = self._find_cedula_in_text(raw_text)

        # Tesseract confidence is lower by default
        if confidence > 0:
            confidence = max(0.6, confidence * 0.8)

        return {
            "success": cedula is not None,
            "cedula": cedula,
            "confidence": confidence,
            "raw_text": raw_text[:500],
            "provider": "tesseract"
        }

    def _find_cedula_in_text(self, text: str) -> Tuple[Optional[str], float]:
        """
        Find cedula number in extracted text.

        Returns:
            Tuple of (cedula, confidence_score)
        """
        if not text:
            return None, 0

        # Clean text
        text = text.upper()

        # Try each pattern
        for pattern in self.CEDULA_PATTERNS:
            matches = re.findall(pattern, text)
            for match in matches:
                if isinstance(match, tuple):
                    cedula = f"{match[0]}-{match[1]}-{match[2]}"
                else:
                    cedula = self._normalize_cedula(match)

                # Validate cedula
                if self._validate_cedula(cedula):
                    # Higher confidence if found with explicit label
                    confidence = 0.95 if 'CEDULA' in text else 0.85
                    return cedula, confidence

        return None, 0

    def _normalize_cedula(self, cedula: str) -> str:
        """Normalize cedula to standard format: XXX-XXXXXXX-X"""
        # Remove non-digits
        digits = re.sub(r'\D', '', cedula)

        if len(digits) == 11:
            return f"{digits[:3]}-{digits[3:10]}-{digits[10]}"

        return cedula

    def _validate_cedula(self, cedula: str) -> bool:
        """
        Validate Dominican cedula using Luhn algorithm variant.

        Args:
            cedula: Cedula in format XXX-XXXXXXX-X

        Returns:
            True if valid, False otherwise
        """
        # Extract digits only
        digits = re.sub(r'\D', '', cedula)

        if len(digits) != 11:
            return False

        # Dominican cedula validation (simplified)
        # First 3 digits represent municipality (001-350 approximately)
        municipality = int(digits[:3])
        if municipality < 1 or municipality > 350:
            return False

        # Luhn-like check digit validation
        weights = [1, 2, 1, 2, 1, 2, 1, 2, 1, 2]
        total = 0

        for i, digit in enumerate(digits[:10]):
            product = int(digit) * weights[i]
            total += product if product < 10 else product - 9

        check_digit = (10 - (total % 10)) % 10

        return check_digit == int(digits[10])

    @staticmethod
    def extract_name_from_text(raw_text: str) -> Optional[str]:
        """
        Try to extract the person's name from OCR text.

        Args:
            raw_text: Full OCR text from ID card

        Returns:
            Extracted name or None
        """
        if not raw_text:
            return None

        lines = raw_text.upper().split('\n')

        # Look for name patterns
        for i, line in enumerate(lines):
            # Skip lines with cedula numbers
            if re.search(r'\d{3}-?\d{7}-?\d', line):
                continue

            # Look for name indicators
            if any(indicator in line for indicator in ['NOMBRE', 'NAMES', 'APELLIDO']):
                # Name is usually on next line or after colon
                if ':' in line:
                    name = line.split(':')[1].strip()
                    if len(name) > 2:
                        return name
                elif i + 1 < len(lines):
                    next_line = lines[i + 1].strip()
                    if len(next_line) > 2 and not re.search(r'\d{3}', next_line):
                        return next_line

        return None
