"""
Document Generation Module - PDF & PPTX
"""
import markdown2
from xhtml2pdf import pisa
import graphviz
from io import BytesIO
import streamlit as st
import time
import os
import base64
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from xml.sax.saxutils import escape

def generate_pdf(structured_content, output_path="transcript.pdf"):
    try:
        # Get absolute font path for xhtml2pdf
        current_dir = os.path.dirname(os.path.abspath(__file__))
        regular_font_path = os.path.join(current_dir, 'fonts', 'NotoSans-Regular.ttf').replace('\\', '/')
        bold_font_path = os.path.join(current_dir, 'fonts', 'NotoSans-Bold.ttf').replace('\\', '/')

        # 1. Generate Flowchart Image using Graphviz
        flowchart_data = structured_content.get('flowchart', 'Start -> Process -> End')
        dot = graphviz.Digraph(comment='Flowchart')
        dot.attr(rankdir='LR', bgcolor='transparent')
        dot.attr('node', style='filled', fillcolor='#e8f4f8', color='#3498db', fontname='Helvetica')
        dot.attr('edge', color='#3498db')
        
        # Parse the lines (e.g., "Node1 -> Node2")
        for line in flowchart_data.split('\n'):
            if '->' in line:
                parts = line.split('->')
                if len(parts) >= 2:
                    a = parts[0].strip().replace('"', '')
                    b = parts[1].strip().replace('"', '')
                    dot.edge(a, b)
                elif len(parts) == 1 and parts[0].strip():
                    dot.node(parts[0].strip().replace('"', ''))
                    
        flowchart_path = "flowchart.png"
        try:
            dot.render(flowchart_path.replace('.png', ''), format='png', cleanup=True)
        except Exception as e:
            st.warning(f"Could not generate flowchart: {e}")
            flowchart_path = None

        # 2. Build HTML for the PDF
        title = structured_content.get('title', 'Video Analysis')
        summary = structured_content.get('summary', '')
        
        html_content = f"""
        <html>
        <head>
            <style>
                @font-face {{
                    font-family: 'NotoSans';
                    src: url('{regular_font_path}');
                }}
                @font-face {{
                    font-family: 'NotoSans';
                    font-weight: bold;
                    src: url('{bold_font_path}');
                }}
                @page {{ margin: 2cm; }}
                body {{ font-family: 'NotoSans', sans-serif; color: #333; line-height: 1.6; }}
                h1 {{ color: #2c3e50; text-align: center; border-bottom: 2px solid #3498db; padding-bottom: 10px; }}
                h2 {{ color: #34495e; margin-top: 20px; background-color: #ecf0f1; padding: 8px; border-radius: 4px; }}
                .summary-box {{ background-color: #e8f4f8; padding: 15px; border-left: 5px solid #3498db; margin-bottom: 20px; font-style: italic; }}
                ul {{ margin-top: 5px; }}
                li {{ margin-bottom: 8px; }}
                .flowchart {{ text-align: center; margin-top: 30px; }}
            </style>
        </head>
        <body>
            <h1>{title}</h1>
            <div class="summary-box">
                <strong>Executive Summary:</strong><br/>{summary}
            </div>
        """
        
        for sec in structured_content.get('sections', []):
            html_content += f"<h2>{sec['title']}</h2><ul>"
            for pt in sec['points']:
                html_content += f"<li>{pt}</li>"
            html_content += "</ul>"
            
        # Add flowchart if generated
        if flowchart_path and os.path.exists(flowchart_path):
            with open(flowchart_path, "rb") as img_file:
                b64_string = base64.b64encode(img_file.read()).decode('utf-8')
            html_content += f"""
            <div class="flowchart">
                <h2>Process Flow</h2>
                <img src="data:image/png;base64,{b64_string}" style="max-width: 100%;" />
            </div>
            """
            
        html_content += "</body></html>"

        # 3. Convert HTML to PDF using xhtml2pdf
        with open(output_path, "wb") as pdf_file:
            pisa_status = pisa.CreatePDF(html_content, dest=pdf_file)
            
        if pisa_status.err:
            st.error("PDF generation encountered errors.")
            return None
            
        if flowchart_path and os.path.exists(flowchart_path):
            os.remove(flowchart_path)
            
        return output_path
        
    except Exception as e:
        st.error(f"PDF generation failed: {str(e)}")
        return None

def generate_pptx(structured_content, output_path="transcript.pptx"):
    """Generate a PPTX presentation from structured content"""
    try:
        from pptx import Presentation
        from pptx.util import Pt, Inches # <-- ADDED INCHES HERE
        
        prs = Presentation()
        
        def clean_text(text):
            return text.replace('**', '').replace('*', '') if text else ""

        # Title slide
        title_slide = prs.slides.add_slide(prs.slide_layouts[0])
        title_slide.shapes.title.text = clean_text(structured_content.get('title', 'Video Transcript'))
        if len(title_slide.placeholders) > 1:
            subtitle = title_slide.placeholders[1]
            subtitle.text = f"Generated by Video Frame Extractor Pro\n{time.strftime('%B %d, %Y')}"
        
        # Summary slide
        if structured_content.get('summary'):
            summary_slide = prs.slides.add_slide(prs.slide_layouts[1])
            summary_slide.shapes.title.text = "Summary"
            content = summary_slide.placeholders[1]
            content.text_frame.text = clean_text(structured_content['summary'])
        
        # Key Points slide
        if structured_content.get('key_points'):
            key_slide = prs.slides.add_slide(prs.slide_layouts[1])
            key_slide.shapes.title.text = "Key Points"
            content = key_slide.placeholders[1]
            text_frame = content.text_frame
            text_frame.text = ""
            for point in structured_content['key_points'][:8]:
                p = text_frame.add_paragraph()
                p.text = clean_text(point)
                p.level = 0
                p.font.size = Pt(18)
                p.space_after = Pt(6)
        
        # Content slides
        for section in structured_content.get('sections', []):
            if not section['points']: continue
            slide = prs.slides.add_slide(prs.slide_layouts[1])
            slide.shapes.title.text = clean_text(section['title'])
            content = slide.placeholders[1]
            text_frame = content.text_frame
            text_frame.text = ""
            for point in section['points'][:5]:
                p = text_frame.add_paragraph()
                p.text = clean_text(point)
                p.level = 0
                p.font.size = Pt(16)
                p.space_after = Pt(4)

        # Add flowchart slide
        flowchart_data = structured_content.get('flowchart', 'Start -> Process -> End')
        dot = graphviz.Digraph(comment='Flowchart')
        dot.attr(rankdir='LR', bgcolor='transparent')
        dot.attr('node', style='filled', fillcolor='#e8f4f8', color='#3498db', fontname='Helvetica')
        dot.attr('edge', color='#3498db')
        
        for line in flowchart_data.split('\n'):
            if '->' in line:
                parts = line.split('->')
                if len(parts) >= 2:
                    dot.edge(parts[0].strip().replace('"', ''), parts[1].strip().replace('"', ''))
                elif len(parts) == 1 and parts[0].strip():
                    dot.node(parts[0].strip().replace('"', ''))
        
        flowchart_path = "flowchart_pptx.png"
        try:
            dot.render(flowchart_path.replace('.png', ''), format='png', cleanup=True)
            
            slide = prs.slides.add_slide(prs.slide_layouts[5]) # Title only layout
            slide.shapes.title.text = "Process Flow"
            # Center the image approximately
            slide.shapes.add_picture(flowchart_path, Inches(1.5), Inches(2), width=Inches(7))
            
            os.remove(flowchart_path)
        except Exception as e:
            print(f"Could not add flowchart to PPTX: {e}")
            
        prs.save(output_path)
        return output_path
    except Exception as e:
        st.error(f"PPTX generation failed: {str(e)}")
        return None