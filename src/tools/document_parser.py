"""
Document parser for extracting text from various file formats.
"""
import io
from pathlib import Path
from typing import Optional
from loguru import logger


class DocumentParser:
    """Parse PDF, DOCX, and TXT files to extract proposal content."""
    
    def __init__(self):
        """Initialize document parser."""
        pass
    
    def parse_file(self, file_content: bytes, filename: str) -> str:
        """
        Parse file content and extract text.
        
        Args:
            file_content: Raw file bytes
            filename: Original filename to determine type
            
        Returns:
            Extracted text content
        """
        file_ext = Path(filename).suffix.lower()
        
        try:
            if file_ext == '.txt':
                return self._parse_txt(file_content)
            elif file_ext == '.pdf':
                return self._parse_pdf(file_content)
            elif file_ext in ['.doc', '.docx']:
                return self._parse_docx(file_content)
            else:
                raise ValueError(f"Unsupported file type: {file_ext}")
        
        except Exception as e:
            logger.error(f"Error parsing {filename}: {str(e)}")
            raise
    
    def _parse_txt(self, content: bytes) -> str:
        """Parse plain text file."""
        try:
            # Try UTF-8 first, fall back to latin-1
            try:
                return content.decode('utf-8')
            except UnicodeDecodeError:
                return content.decode('latin-1')
        except Exception as e:
            logger.error(f"Error parsing TXT: {e}")
            raise ValueError("Could not decode text file")
    
    def _parse_pdf(self, content: bytes) -> str:
        """Parse PDF file."""
        try:
            import PyPDF2
            
            pdf_file = io.BytesIO(content)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            
            text_content = []
            for page in pdf_reader.pages:
                text_content.append(page.extract_text())
            
            full_text = "\n".join(text_content)
            
            if not full_text.strip():
                raise ValueError("No text could be extracted from PDF")
            
            return full_text
        
        except ImportError:
            raise ValueError("PyPDF2 not installed. Run: pip install PyPDF2")
        except Exception as e:
            logger.error(f"Error parsing PDF: {e}")
            raise ValueError(f"Could not parse PDF: {str(e)}")
    
    def _parse_docx(self, content: bytes) -> str:
        """Parse DOCX file."""
        try:
            from docx import Document
            
            docx_file = io.BytesIO(content)
            doc = Document(docx_file)
            
            text_content = []
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_content.append(paragraph.text)
            
            full_text = "\n".join(text_content)
            
            if not full_text.strip():
                raise ValueError("No text could be extracted from DOCX")
            
            return full_text
        
        except ImportError:
            raise ValueError("python-docx not installed. Run: pip install python-docx")
        except Exception as e:
            logger.error(f"Error parsing DOCX: {e}")
            raise ValueError(f"Could not parse DOCX: {str(e)}")
    
    def summarize_proposal(self, text: str, max_length: int = 2000) -> str:
        """
        Summarize proposal text if it's too long.
        
        Args:
            text: Full proposal text
            max_length: Maximum character length
            
        Returns:
            Summarized or original text
        """
        if len(text) <= max_length:
            return text
        
        # Take first part for context
        return text[:max_length] + "\n\n[Document truncated for processing...]"
