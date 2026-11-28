"""
Document Generation Module - PDF & PPTX
"""
import streamlit as st
import time
import os
import glob
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from xml.sax.saxutils import escape

def generate_pdf(structured_content, output_path="transcript.pdf"):
    """Generate a PDF from structured content (Supports all languages)"""
    try:
        # --- FONT REGISTRATION ---
        font_name = 'Helvetica'
        bold_font = 'Helvetica-Bold'
        
        # Search dynamically for the font file
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        regular_search = os.path.join(base_dir, 'assets', 'fonts', 'NotoSans-Regular.ttf')
        
        # If not found there, check the working directory
        if not os.path.exists(regular_search):
            regular_search = os.path.join(os.getcwd(), 'assets', 'fonts', 'NotoSans-Regular.ttf')
            
        bold_search = regular_search.replace('Regular', 'Bold')

        print(f"DEBUG: Looking for font at {regular_search}")
        
        if os.path.exists(regular_search):
            print("DEBUG: Found Regular Font!")
            pdfmetrics.registerFont(TTFont('NotoSans', regular_search))
            font_name = 'NotoSans'
            
            if os.path.exists(bold_search):
                pdfmetrics.registerFont(TTFont('NotoSans-Bold', bold_search))
                bold_font = 'NotoSans-Bold'
            else:
                bold_font = 'NotoSans'
        else:
            print("DEBUG: Font NOT FOUND. Falling back to Helvetica.")
            st.warning("⚠️ NotoSans font not found in container. Falling back to Helvetica.")

        # --- DOCUMENT SETUP ---
        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            rightMargin=50,
            leftMargin=50,
            topMargin=50,
            bottomMargin=50
        )
        
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'CustomTitle', parent=styles['Heading1'], fontName=bold_font,
            fontSize=22, textColor=colors.HexColor('#2c3e50'),
            alignment=TA_CENTER, spaceAfter=30
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading', parent=styles['Heading2'], fontName=bold_font,
            fontSize=16, textColor=colors.HexColor('#34495e'),
            spaceBefore=20, spaceAfter=10
        )
        
        body_style = ParagraphStyle(
            'CustomBody', parent=styles['Normal'], fontName=font_name,
            fontSize=11, alignment=TA_JUSTIFY, spaceAfter=6, leading=16
        )
        
        key_point_style = ParagraphStyle(
            'KeyPoint', parent=styles['Normal'], fontName=font_name,
            fontSize=11, textColor=colors.HexColor('#8e44ad'),
            leftIndent=20, bulletIndent=10, spaceAfter=4, leading=16
        )
        
        story = []
        
        # Build the content (Using escape() to prevent XML parsing errors with special characters)
        title = escape(structured_content.get('title', 'Video Transcript'))
        story.append(Paragraph(title, title_style))
        story.append(Spacer(1, 12))
        
        if structured_content.get('summary'):
            summary_text = escape(structured_content['summary'])
            story.append(Paragraph('Summary', heading_style))
            story.append(Paragraph(summary_text, body_style))
            story.append(Spacer(1, 12))
        
        if structured_content.get('key_points'):
            story.append(Paragraph('Key Points', heading_style))
            for point in structured_content['key_points'][:10]:
                story.append(Paragraph(f'• {escape(point)}', key_point_style))
            story.append(Spacer(1, 12))
        
        for section in structured_content.get('sections', []):
            sec_title = escape(section["title"])
            story.append(Paragraph(sec_title, heading_style))
            for point in section['points']:
                story.append(Paragraph(escape(point), body_style))
            story.append(Spacer(1, 8))
        
        doc.build(story)
        return output_path
        
    except Exception as e:
        st.error(f"PDF generation failed: {str(e)}")
        return None

def generate_pptx(structured_content, output_path="transcript.pptx"):
    # ... (Keep your PPTX function exactly as it was) ...
    try:
        from pptx import Presentation
        from pptx.util import Pt
        
        prs = Presentation()
        
        # Title slide
        title_slide = prs.slides.add_slide(prs.slide_layouts[0])
        title_slide.shapes.title.text = structured_content.get('title', 'Video Transcript')
        if len(title_slide.placeholders) > 1:
            subtitle = title_slide.placeholders[1]
            subtitle.text = f"Generated by Video Frame Extractor Pro\n{time.strftime('%B %d, %Y')}"
        
        # Summary slide
        if structured_content.get('summary'):
            summary_slide = prs.slides.add_slide(prs.slide_layouts[1])
            summary_slide.shapes.title.text = "Summary"
            content = summary_slide.placeholders[1]
            content.text_frame.text = structured_content['summary']
        
        # Key Points slide
        if structured_content.get('key_points'):
            key_slide = prs.slides.add_slide(prs.slide_layouts[1])
            key_slide.shapes.title.text = "Key Points"
            content = key_slide.placeholders[1]
            text_frame = content.text_frame
            text_frame.text = ""
            for point in structured_content['key_points'][:8]:
                p = text_frame.add_paragraph()
                p.text = point
                p.level = 0
                p.font.size = Pt(18)
                p.space_after = Pt(6)
        
        # Content slides
        for section in structured_content.get('sections', []):
            if not section['points']: continue
            slide = prs.slides.add_slide(prs.slide_layouts[1])
            slide.shapes.title.text = section['title']
            content = slide.placeholders[1]
            text_frame = content.text_frame
            text_frame.text = ""
            for point in section['points'][:5]:
                p = text_frame.add_paragraph()
                p.text = point
                p.level = 0
                p.font.size = Pt(16)
                p.space_after = Pt(4)
        
        prs.save(output_path)
        return output_path
    except Exception as e:
        st.error(f"PPTX generation failed: {str(e)}")
        return None