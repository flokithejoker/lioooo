from __future__ import annotations

import base64
import logging
import shutil
from pathlib import Path
from typing import Any

from services.doc2order.llm import resolve_provider_client


logger = logging.getLogger(__name__)


class Parser:
    def __init__(
        self,
        *,
        model: str,
        client: Any | None = None,
        provider: str = "openai",
    ) -> None:
        self.provider = provider
        self.model = model
        self.client = resolve_provider_client(provider=provider, client=client)

    def parse(self, pdf_path: str | Path, *, approach: str | None = None) -> str:
        selected = approach or self.provider
        handlers = {
            "openai": self.openai_parse,
            "mistral": self.mistral_document_ai_parse,
            "mistral_document_ai": self.mistral_document_ai_parse,
            "mistral_pixtral": self.mistral_pixtral_parse,
            "tesseract": self.tesseract_parse,
        }
        handler = handlers.get(selected)
        if handler is None:
            raise NotImplementedError(f"Approach '{selected}' is not implemented yet.")
        if selected != "tesseract" and self.client is None:
            raise RuntimeError(f"No client configured for approach '{selected}'.")

        path = Path(pdf_path).expanduser()
        logger.info("Parsing PDF with approach=%s path=%s", selected, path)
        result = handler(path)
        logger.info("Parsed PDF with approach=%s path=%s chars=%d", selected, path, len(result))
        return result

    def openai_parse(self, pdf_path: str | Path) -> str:
        path = Path(pdf_path).expanduser()
        if not path.is_file():
            raise FileNotFoundError(f"PDF not found: {path}")
        if self.client is None:
            raise RuntimeError("No client configured for OpenAI parsing.")

        pdf_base64 = base64.b64encode(path.read_bytes()).decode("ascii")
        response = self.client.responses.create(
            model=self.model,
            input=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_text",
                            "text": "Extract all readable content from this PDF and return plain text only.",
                        },
                        {
                            "type": "input_file",
                            "filename": path.name,
                            "file_data": f"data:application/pdf;base64,{pdf_base64}",
                        },
                    ],
                }
            ],
        )
        text = (getattr(response, "output_text", "") or "").strip()
        if not text:
            raise RuntimeError("Model returned empty output.")
        return text

    def mistral_document_ai_parse(self, pdf_path: str | Path) -> str:
        path = Path(pdf_path).expanduser()
        if not path.is_file():
            raise FileNotFoundError(f"PDF not found: {path}")
        if self.client is None:
            raise RuntimeError("No client configured for Mistral Document AI parsing.")

        pdf_base64 = base64.b64encode(path.read_bytes()).decode("ascii")
        response = self.client.ocr.process(
            model="mistral-ocr-latest",
            document={
                "type": "document_url",
                "document_url": f"data:application/pdf;base64,{pdf_base64}",
            },
            include_image_base64=False,
        )

        pages = getattr(response, "pages", None)
        if pages is None and isinstance(response, dict):
            pages = response.get("pages")

        parts: list[str] = []
        for page in pages or []:
            markdown = page.get("markdown", "") if isinstance(page, dict) else getattr(page, "markdown", "")
            markdown = markdown.strip()
            if markdown:
                parts.append(markdown)

        text = "\n\n".join(parts).strip()
        if not text:
            raise RuntimeError("Mistral OCR returned empty output.")
        return text

    def mistral_pixtral_parse(self, pdf_path: str | Path) -> str:
        path = Path(pdf_path).expanduser()
        if not path.is_file():
            raise FileNotFoundError(f"PDF not found: {path}")
        if self.client is None:
            raise RuntimeError("No client configured for Mistral Pixtral parsing.")

        pdf_base64 = base64.b64encode(path.read_bytes()).decode("ascii")
        response = self.client.chat.complete(
            model=self.model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": "Extract all readable content from this PDF and return plain text only.",
                        },
                        {
                            "type": "document_url",
                            "document_url": f"data:application/pdf;base64,{pdf_base64}",
                        },
                    ],
                }
            ],
        )

        content = response.choices[0].message.content
        if isinstance(content, str):
            text = content.strip()
        else:
            text_parts: list[str] = []
            for chunk in content or []:
                chunk_text = chunk.get("text", "") if isinstance(chunk, dict) else getattr(chunk, "text", "")
                chunk_text = str(chunk_text).strip()
                if chunk_text:
                    text_parts.append(chunk_text)
            text = "\n".join(text_parts).strip()

        if not text:
            raise RuntimeError("Mistral Pixtral returned empty output.")
        return text

    @staticmethod
    def tesseract_parse(
        pdf_path: str | Path,
        *,
        dpi: int = 300,
        lang: str = "eng",
        psm: int | None = None,
        oem: int | None = None,
    ) -> str:
        path = Path(pdf_path).expanduser()
        if not path.is_file():
            raise FileNotFoundError(f"PDF not found: {path}")

        try:
            import pypdfium2 as pdfium
            import pytesseract
        except ImportError as exc:
            raise RuntimeError("Tesseract OCR parsing requires `pypdfium2` and `pytesseract`.") from exc

        if shutil.which("tesseract") is None:
            raise RuntimeError("Tesseract binary not found on PATH.")

        scale = dpi / 72.0
        doc = pdfium.PdfDocument(str(path))
        pages_text: list[str] = []
        config_parts: list[str] = []
        if psm is not None:
            config_parts.extend(["--psm", str(psm)])
        if oem is not None:
            config_parts.extend(["--oem", str(oem)])
        config = " ".join(config_parts)

        try:
            for index in range(len(doc)):
                page = doc.get_page(index)
                try:
                    bitmap = page.render(scale=scale)
                    try:
                        image = bitmap.to_pil().convert("L")
                    finally:
                        bitmap.close()
                finally:
                    page.close()

                try:
                    page_text = pytesseract.image_to_string(image, lang=lang, config=config).strip()
                finally:
                    image.close()
                if page_text:
                    pages_text.append(page_text)
        finally:
            doc.close()

        text = "\n\n".join(pages_text).strip()
        if not text:
            raise RuntimeError("Tesseract returned empty output.")
        return text
