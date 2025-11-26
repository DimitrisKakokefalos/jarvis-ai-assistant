from pathlib import Path
from typing import Optional, List, Dict, Any
import re


class DocumentProcessor:
    """
    Advanced document processing capabilities
    Supports PDF, DOCX, images (OCR), and text files
    """
    
    def __init__(self):
        self.supported_formats = ['.pdf', '.docx', '.doc', '.txt', '.png', '.jpg', '.jpeg']
        
        # Check available libraries
        self.pdf_available = self._check_pdf()
        self.docx_available = self._check_docx()
        self.ocr_available = self._check_ocr()
        self.ai_available = self._check_ai()
        
    def _check_pdf(self) -> bool:
        """Check if PDF processing is available"""
        try:
            import PyPDF2
            return True
        except ImportError:
            return False
    
    def _check_docx(self) -> bool:
        """Check if DOCX processing is available"""
        try:
            import docx
            return True
        except ImportError:
            return False
    
    def _check_ocr(self) -> bool:
        """Check if OCR is available"""
        try:
            import pytesseract
            from PIL import Image
            return True
        except ImportError:
            return False
    
    def _check_ai(self) -> bool:
        """Check if AI (Ollama) is available"""
        try:
            import ollama
            return True
        except ImportError:
            return False
    
    # ═══════════════════════════════════════════════════════════════
    # TEXT EXTRACTION
    # ═══════════════════════════════════════════════════════════════
    
    def extract_text(self, file_path: str) -> tuple[bool, Optional[str], Optional[str]]:
        """
        Extract text from various document formats
        Returns: (success, text, error)
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            return False, None, f"File not found: {file_path}"
        
        extension = file_path.suffix.lower()
        
        try:
            if extension == '.pdf':
                return self._extract_pdf(file_path)
            elif extension in ['.docx', '.doc']:
                return self._extract_docx(file_path)
            elif extension == '.txt':
                return self._extract_txt(file_path)
            elif extension in ['.png', '.jpg', '.jpeg']:
                return self._extract_image_ocr(file_path)
            else:
                return False, None, f"Unsupported format: {extension}"
        
        except Exception as e:
            return False, None, f"Extraction error: {str(e)}"
    
    def _extract_pdf(self, file_path: Path) -> tuple[bool, Optional[str], Optional[str]]:
        """Extract text from PDF"""
        if not self.pdf_available:
            return False, None, "PyPDF2 not installed. Run: pip install PyPDF2"
        
        try:
            import PyPDF2
            
            text = ""
            with open(file_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                num_pages = len(reader.pages)
                
                for page_num in range(num_pages):
                    page = reader.pages[page_num]
                    text += page.extract_text() + "\n"
            
            return True, text.strip(), None
            
        except Exception as e:
            return False, None, f"PDF extraction failed: {e}"
    
    def _extract_docx(self, file_path: Path) -> tuple[bool, Optional[str], Optional[str]]:
        """Extract text from DOCX"""
        if not self.docx_available:
            return False, None, "python-docx not installed. Run: pip install python-docx"
        
        try:
            import docx
            
            doc = docx.Document(file_path)
            text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
            
            return True, text.strip(), None
            
        except Exception as e:
            return False, None, f"DOCX extraction failed: {e}"
    
    def _extract_txt(self, file_path: Path) -> tuple[bool, Optional[str], Optional[str]]:
        """Extract text from TXT file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                text = file.read()
            return True, text.strip(), None
        except UnicodeDecodeError:
            # Try with different encoding
            try:
                with open(file_path, 'r', encoding='latin-1') as file:
                    text = file.read()
                return True, text.strip(), None
            except Exception as e:
                return False, None, f"Text extraction failed: {e}"
        except Exception as e:
            return False, None, f"Text extraction failed: {e}"
    
    def _extract_image_ocr(self, file_path: Path) -> tuple[bool, Optional[str], Optional[str]]:
        """Extract text from image using OCR"""
        if not self.ocr_available:
            return False, None, "OCR not available. Run: pip install pytesseract pillow"
        
        try:
            import pytesseract
            from PIL import Image
            
            image = Image.open(file_path)
            text = pytesseract.image_to_string(image)
            
            return True, text.strip(), None
            
        except Exception as e:
            return False, None, f"OCR failed: {e}"
    
    # ═══════════════════════════════════════════════════════════════
    # DOCUMENT SUMMARIZATION
    # ═══════════════════════════════════════════════════════════════
    
    def summarize(self, text: str, max_length: int = 500) -> tuple[bool, Optional[str], Optional[str]]:
        """
        Summarize text using AI
        Returns: (success, summary, error)
        """
        if not text or len(text.strip()) < 50:
            return False, None, "Text too short to summarize"
        
        if not self.ai_available:
            # Fallback to basic summarization
            return self._basic_summarize(text, max_length)
        
        try:
            import ollama
            
            prompt = f"""Summarize the following text in a clear and concise way. 
Keep the summary under {max_length} characters.

Text:
{text[:5000]}  

Summary:"""
            
            response = ollama.chat(
                model='llama3.2:3b',
                messages=[{'role': 'user', 'content': prompt}]
            )
            
            summary = response['message']['content'].strip()
            return True, summary, None
            
        except Exception as e:
            return False, None, f"AI summarization failed: {e}"
    
    def _basic_summarize(self, text: str, max_length: int = 500) -> tuple[bool, Optional[str], Optional[str]]:
        """Basic rule-based summarization (no AI)"""
        try:
            # Split into sentences
            sentences = re.split(r'[.!?]+', text)
            sentences = [s.strip() for s in sentences if len(s.strip()) > 10]
            
            if not sentences:
                return False, None, "No valid sentences found"
            
            # Take first few sentences up to max_length
            summary = ""
            for sentence in sentences[:5]:
                if len(summary) + len(sentence) > max_length:
                    break
                summary += sentence + ". "
            
            return True, summary.strip(), None
            
        except Exception as e:
            return False, None, f"Basic summarization failed: {e}"
    
    def summarize_file(self, file_path: str, max_length: int = 500) -> tuple[bool, Optional[str], Optional[str]]:
        """Extract and summarize document"""
        # Extract text
        success, text, error = self.extract_text(file_path)
        if not success:
            return False, None, error
        
        # Summarize
        return self.summarize(text, max_length)
    
    # ═══════════════════════════════════════════════════════════════
    # DOCUMENT ANALYSIS
    # ═══════════════════════════════════════════════════════════════
    
    def analyze_document(self, file_path: str) -> Dict[str, Any]:
        """Get detailed document analysis"""
        file_path = Path(file_path)
        
        analysis = {
            "file_name": file_path.name,
            "file_size": file_path.stat().st_size if file_path.exists() else 0,
            "format": file_path.suffix.lower(),
            "exists": file_path.exists(),
            "text_extracted": False,
            "word_count": 0,
            "char_count": 0,
            "page_count": 0,
            "summary": None,
            "error": None
        }
        
        if not file_path.exists():
            analysis["error"] = "File not found"
            return analysis
        
        # Extract text
        success, text, error = self.extract_text(str(file_path))
        
        if success and text:
            analysis["text_extracted"] = True
            analysis["word_count"] = len(text.split())
            analysis["char_count"] = len(text)
            
            # Get page count for PDF
            if file_path.suffix.lower() == '.pdf' and self.pdf_available:
                try:
                    import PyPDF2
                    with open(file_path, 'rb') as f:
                        reader = PyPDF2.PdfReader(f)
                        analysis["page_count"] = len(reader.pages)
                except:
                    pass
            
            # Generate summary
            sum_success, summary, sum_error = self.summarize(text, max_length=300)
            if sum_success:
                analysis["summary"] = summary
        else:
            analysis["error"] = error
        
        return analysis
    
    # ═══════════════════════════════════════════════════════════════
    # DOCUMENT SEARCH
    # ═══════════════════════════════════════════════════════════════
    
    def search_in_document(self, file_path: str, query: str, 
                          context_lines: int = 2) -> tuple[bool, List[Dict], Optional[str]]:
        """
        Search for text in document and return matches with context
        Returns: (success, matches, error)
        """
        # Extract text
        success, text, error = self.extract_text(file_path)
        if not success:
            return False, [], error
        
        try:
            query = query.lower()
            lines = text.split('\n')
            matches = []
            
            for i, line in enumerate(lines):
                if query in line.lower():
                    # Get context
                    start = max(0, i - context_lines)
                    end = min(len(lines), i + context_lines + 1)
                    
                    context = '\n'.join(lines[start:end])
                    
                    matches.append({
                        "line_number": i + 1,
                        "line": line.strip(),
                        "context": context,
                        "preview": line.strip()[:100]
                    })
            
            return True, matches, None
            
        except Exception as e:
            return False, [], f"Search failed: {e}"
    
    # ═══════════════════════════════════════════════════════════════
    # DOCUMENT CONVERSION
    # ═══════════════════════════════════════════════════════════════
    
    def convert_to_txt(self, file_path: str, output_path: Optional[str] = None) -> tuple[bool, Optional[str], Optional[str]]:
        """Convert document to plain text file"""
        # Extract text
        success, text, error = self.extract_text(file_path)
        if not success:
            return False, None, error
        
        try:
            # Determine output path
            if output_path is None:
                input_path = Path(file_path)
                output_path = input_path.with_suffix('.txt')
            
            # Save text
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(text)
            
            return True, str(output_path), None
            
        except Exception as e:
            return False, None, f"Conversion failed: {e}"
    
    # ═══════════════════════════════════════════════════════════════
    # AI-POWERED DOCUMENT Q&A
    # ═══════════════════════════════════════════════════════════════
    
    def ask_about_document(self, file_path: str, question: str) -> tuple[bool, Optional[str], Optional[str]]:
        """
        Ask questions about a document using AI
        Returns: (success, answer, error)
        """
        if not self.ai_available:
            return False, None, "AI not available. Install ollama."
        
        # Extract text
        success, text, error = self.extract_text(file_path)
        if not success:
            return False, None, error
        
        try:
            import ollama
            
            # Truncate text if too long
            max_text_length = 4000
            if len(text) > max_text_length:
                text = text[:max_text_length] + "..."
            
            prompt = f"""Based on the following document, answer this question:

Question: {question}

Document content:
{text}

Answer:"""
            
            response = ollama.chat(
                model='llama3.2:3b',
                messages=[{'role': 'user', 'content': prompt}]
            )
            
            answer = response['message']['content'].strip()
            return True, answer, None
            
        except Exception as e:
            return False, None, f"Document Q&A failed: {e}"
    
    # ═══════════════════════════════════════════════════════════════
    # UTILITY FUNCTIONS
    # ═══════════════════════════════════════════════════════════════
    
    def get_capabilities(self) -> Dict[str, bool]:
        """Get available capabilities"""
        return {
            "pdf_reading": self.pdf_available,
            "docx_reading": self.docx_available,
            "ocr": self.ocr_available,
            "ai_summarization": self.ai_available,
            "text_reading": True
        }
    
    def format_analysis(self, analysis: Dict[str, Any]) -> str:
        """Format document analysis for display"""
        output = f"📄 DOCUMENT ANALYSIS: {analysis['file_name']}\n"
        output += "═" * 60 + "\n\n"
        
        if analysis["error"]:
            output += f"❌ Error: {analysis['error']}\n"
            return output
        
        # File info
        size_kb = analysis["file_size"] / 1024
        output += f"Size: {size_kb:.2f} KB\n"
        output += f"Format: {analysis['format']}\n"
        
        if analysis["text_extracted"]:
            output += f"Words: {analysis['word_count']:,}\n"
            output += f"Characters: {analysis['char_count']:,}\n"
            
            if analysis["page_count"] > 0:
                output += f"Pages: {analysis['page_count']}\n"
            
            if analysis["summary"]:
                output += f"\n📝 Summary:\n{analysis['summary']}\n"
        else:
            output += "\n⚠️ Text extraction failed\n"
        
        return output


# ═══════════════════════════════════════════════════════════════
# STANDALONE TEST
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 60)
    print("📄 JARVIS DOCUMENT PROCESSOR - TEST")
    print("=" * 60)
    
    processor = DocumentProcessor()
    
    # Show capabilities
    print("\n🔍 Available Capabilities:")
    caps = processor.get_capabilities()
    for feature, available in caps.items():
        status = "✓" if available else "✗"
        print(f"  {status} {feature}")
    
    print("\n" + "=" * 60)
    print("📝 To test document processing:")
    print("=" * 60)
    print("""
# Extract text from PDF:
success, text, error = processor.extract_text("document.pdf")

# Summarize a document:
success, summary, error = processor.summarize_file("document.pdf")

# Analyze a document:
analysis = processor.analyze_document("document.pdf")
print(processor.format_analysis(analysis))

# Search in document:
success, matches, error = processor.search_in_document("document.pdf", "keyword")

# Ask questions:
success, answer, error = processor.ask_about_document("document.pdf", "What is this about?")
    """)
    