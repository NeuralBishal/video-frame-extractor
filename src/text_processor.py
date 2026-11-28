"""
Text Processing Module - Structuring & Simplification
"""
import re

def structure_transcript(transcript_text, segments=None):
    """Structure the transcript into sections with topics (Intelligent Parse)"""
    
    # Default fallback structure
    structured = {
        'title': 'Video Analysis',
        'sections': [],
        'key_points': [],
        'summary': '',
        'flowchart': 'Start -> Process -> End'
    }
    
    # Try to parse the AI formatted output
    current_section = None
    in_flowchart = False
    
    lines = transcript_text.split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        if line.startswith('TITLE:'):
            structured['title'] = line.replace('TITLE:', '').strip()
            
        elif line.startswith('SUMMARY:'):
            structured['summary'] = line.replace('SUMMARY:', '').strip()
            
        elif line.startswith('FLOWCHART:'):
            in_flowchart = True
            structured['flowchart'] = ''
            
        elif line.startswith('SECTION'):
            in_flowchart = False
            # Start a new section
            section_title = line.split(':', 1)[1].strip() if ':' in line else line
            if current_section:
                structured['sections'].append(current_section)
            current_section = {'title': section_title, 'points': []}
            
        elif line.startswith('-') and current_section is not None:
            # Add bullet point to current section
            point = line.lstrip('- ').strip()
            current_section['points'].append(point)
            # Add to key points if it's short/impactful
            if len(point) < 100:
                structured['key_points'].append(point)
                
        elif in_flowchart and ('->' in line or '-->' in line):
            # Capture flowchart syntax
            structured['flowchart'] += line + '\n'
                
    # Add the last section
    if current_section:
        structured['sections'].append(current_section)
        
    # Fallback if AI didn't output the format correctly 
    # (e.g. if fallback Google Translate was used or prompt failed)
    if not structured['sections']:
        sentences = re.split(r'(?<=[.!?])\s+', transcript_text)
        structured['title'] = 'Video Transcript Summary'
        structured['summary'] = ' '.join(sentences[:3]) + "..."
        current_section = {'title': 'Content Overview', 'points': []}
        
        for sentence in sentences:
            if len(sentence) > 20 and len(sentence) < 300:
                current_section['points'].append(sentence)
            if len(current_section['points']) >= 5:
                structured['sections'].append(current_section)
                current_section = {'title': f'Content Part {len(structured["sections"]) + 1}', 'points': []}
                
        if current_section['points']:
            structured['sections'].append(current_section)

    # Limit sections and points so it fits nicely on slides/pages
    structured['sections'] = structured['sections'][:8]
    structured['key_points'] = structured['key_points'][:5]

    return structured

def simplify_english(text):
    """Simplify complex English to plain language"""
    replacements = {
        'utilize': 'use', 'demonstrate': 'show', 'implement': 'do',
        'consequently': 'so', 'nevertheless': 'but', 'furthermore': 'also',
        'significant': 'big', 'approximately': 'about', 'establish': 'set up',
        'obtain': 'get', 'determine': 'find', 'evaluate': 'check',
        'analyze': 'study', 'therefore': 'so', 'thus': 'so', 'hence': 'so'
    }
    
    for complex_word, simple_word in replacements.items():
        text = text.replace(complex_word, simple_word)
        text = text.replace(complex_word.capitalize(), simple_word.capitalize())
    
    return text

def simplify_segments(segments):
    """Simplify text in all segments"""
    simplified = []
    for seg in segments:
        simplified.append({
            'start': seg['start'],
            'end': seg['end'],
            'text': simplify_english(seg['text'])
        })
    return simplified