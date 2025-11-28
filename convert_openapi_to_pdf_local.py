#!/usr/bin/env python3
"""
OpenAPI YAML to PDF Converter (Local Version)
Converts OpenAPI 3.0 specification to a well-formatted PDF document

사용법:
    pip install pyyaml reportlab
    python convert_openapi_to_pdf_local.py <input.yaml> <output.pdf>

예시:
    python convert_openapi_to_pdf_local.py ps_moa_api_spec.yaml api_doc.pdf
"""

import sys
import os
import yaml
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
import platform


def setup_korean_font():
    """Setup Korean font for reportlab based on OS"""
    
    system = platform.system()
    
    # OS별 폰트 경로
    if system == 'Windows':
        font_candidates = [
            (r'C:\Windows\Fonts\malgun.ttf', 'MalgunGothic', None),
            (r'C:\Windows\Fonts\NanumGothic.ttf', 'NanumGothic', None),
            (r'C:\Windows\Fonts\gulim.ttc', 'Gulim', 0),
        ]
    elif system == 'Darwin':  # macOS
        font_candidates = [
            ('/System/Library/Fonts/AppleSDGothicNeo.ttc', 'AppleSDGothicNeo', 0),
            ('/Library/Fonts/NanumGothic.ttf', 'NanumGothic', None),
            ('/System/Library/Fonts/Supplemental/AppleGothic.ttf', 'AppleGothic', None),
        ]
    else:  # Linux
        font_candidates = [
            ('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', 'NotoSansCJKkr', 2),
            ('/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc', 'NotoSansCJKkr', 2),
            ('/usr/share/fonts/truetype/nanum/NanumGothic.ttf', 'NanumGothic', None),
            ('/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc', 'NotoSansCJKkr', 2),
        ]
    
    # Try CID font first (works without font file)
    try:
        pdfmetrics.registerFont(UnicodeCIDFont('HYSMyeongJo-Medium'))
        print("Using CID font: HYSMyeongJo-Medium")
        return 'HYSMyeongJo-Medium'
    except Exception as e:
        print(f"CID font not available: {e}")
    
    # Try OS-specific fonts
    for font_path, font_name, subfont_index in font_candidates:
        if os.path.exists(font_path):
            try:
                if subfont_index is not None and font_path.endswith('.ttc'):
                    pdfmetrics.registerFont(TTFont(font_name, font_path, subfontIndex=subfont_index))
                else:
                    pdfmetrics.registerFont(TTFont(font_name, font_path))
                print(f"Using font: {font_name} from {font_path}")
                return font_name
            except Exception as e:
                print(f"Failed to register {font_path}: {e}")
                continue
    
    print("Warning: No Korean font found. Using Helvetica (한글이 깨질 수 있습니다)")
    print("한글 폰트 설치 방법:")
    if system == 'Windows':
        print("  - 맑은 고딕 또는 나눔고딕이 기본 설치되어 있어야 합니다")
    elif system == 'Darwin':
        print("  - brew install font-nanum-gothic")
    else:
        print("  - sudo apt install fonts-noto-cjk")
    
    return 'Helvetica'


KOREAN_FONT = None  # Will be set in main()


def create_styles():
    """Create custom paragraph styles"""
    styles = getSampleStyleSheet()
    
    styles.add(ParagraphStyle(
        name='KoreanTitle',
        fontName=KOREAN_FONT,
        fontSize=24,
        leading=30,
        alignment=TA_CENTER,
        spaceAfter=20,
        textColor=colors.HexColor('#1a365d')
    ))
    
    styles.add(ParagraphStyle(
        name='KoreanHeading1',
        fontName=KOREAN_FONT,
        fontSize=16,
        leading=20,
        spaceBefore=20,
        spaceAfter=10,
        textColor=colors.HexColor('#2c5282'),
    ))
    
    styles.add(ParagraphStyle(
        name='KoreanHeading2',
        fontName=KOREAN_FONT,
        fontSize=13,
        leading=16,
        spaceBefore=15,
        spaceAfter=8,
        textColor=colors.HexColor('#2d3748'),
    ))
    
    styles.add(ParagraphStyle(
        name='KoreanHeading3',
        fontName=KOREAN_FONT,
        fontSize=11,
        leading=14,
        spaceBefore=10,
        spaceAfter=6,
        textColor=colors.HexColor('#4a5568'),
    ))
    
    styles.add(ParagraphStyle(
        name='KoreanNormal',
        fontName=KOREAN_FONT,
        fontSize=9,
        leading=12,
        spaceBefore=3,
        spaceAfter=3,
    ))
    
    return styles


def get_method_color(method):
    """Get color for HTTP method"""
    colors_map = {
        'get': '#38a169',
        'post': '#3182ce',
        'put': '#dd6b20',
        'delete': '#e53e3e',
        'patch': '#805ad5',
        'options': '#718096',
        'head': '#718096',
    }
    return colors_map.get(method.lower(), '#718096')


def safe_text(text):
    """Make text safe for reportlab"""
    if text is None:
        return ''
    text = str(text)
    text = text.replace('&', '&amp;')
    text = text.replace('<', '&lt;')
    text = text.replace('>', '&gt;')
    text = text.replace('\x08', '')
    text = text.replace('\b', '')
    return text


def extract_schema_properties(schema, indent=0):
    """Extract properties from schema definition"""
    props = []
    if not schema or not isinstance(schema, dict):
        return props
    
    if 'properties' in schema:
        for prop_name, prop_def in schema.get('properties', {}).items():
            prop_type = prop_def.get('type', 'object')
            nullable = prop_def.get('nullable', False)
            format_type = prop_def.get('format', '')
            
            type_str = prop_type
            if format_type:
                type_str += f' ({format_type})'
            if nullable:
                type_str += ' (nullable)'
            
            props.append({
                'name': prop_name,
                'type': type_str,
                'indent': indent
            })
            
            if prop_type == 'object' and 'properties' in prop_def:
                props.extend(extract_schema_properties(prop_def, indent + 1))
            elif prop_type == 'array' and 'items' in prop_def:
                items = prop_def['items']
                if isinstance(items, dict) and 'properties' in items:
                    props.extend(extract_schema_properties(items, indent + 1))
    
    return props


def create_properties_table(properties, styles):
    """Create a table for schema properties"""
    if not properties:
        return None
    
    data = [['Property', 'Type']]
    for prop in properties:
        indent = '  ' * prop['indent']
        data.append([
            Paragraph(f"{indent}{safe_text(prop['name'])}", styles['KoreanNormal']),
            Paragraph(safe_text(prop['type']), styles['KoreanNormal'])
        ])
    
    table = Table(data, colWidths=[100*mm, 70*mm])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#edf2f7')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#2d3748')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), KOREAN_FONT),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('TOPPADDING', (0, 0), (-1, 0), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    
    return table


def create_parameters_table(parameters, styles):
    """Create a table for API parameters"""
    if not parameters:
        return None
    
    data = [['Name', 'In', 'Required', 'Type', 'Description']]
    for param in parameters:
        name = param.get('name', '')
        location = param.get('in', '')
        required = 'Yes' if param.get('required', False) else 'No'
        schema = param.get('schema', {})
        param_type = schema.get('type', '') if isinstance(schema, dict) else ''
        description = param.get('description', '')
        
        data.append([
            Paragraph(safe_text(name), styles['KoreanNormal']),
            Paragraph(safe_text(location), styles['KoreanNormal']),
            Paragraph(required, styles['KoreanNormal']),
            Paragraph(safe_text(param_type), styles['KoreanNormal']),
            Paragraph(safe_text(description), styles['KoreanNormal'])
        ])
    
    table = Table(data, colWidths=[35*mm, 20*mm, 18*mm, 25*mm, 72*mm])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#edf2f7')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#2d3748')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), KOREAN_FONT),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('TOPPADDING', (0, 0), (-1, 0), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    
    return table


def convert_openapi_to_pdf(yaml_path, output_path):
    """Main conversion function"""
    
    print(f"Loading {yaml_path}...")
    with open(yaml_path, 'r', encoding='utf-8') as f:
        spec = yaml.safe_load(f)
    
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=15*mm,
        leftMargin=15*mm,
        topMargin=15*mm,
        bottomMargin=15*mm
    )
    
    styles = create_styles()
    story = []
    
    # Title Page
    info = spec.get('info', {})
    title = info.get('title', 'API Documentation')
    version = info.get('version', '1.0.0')
    description = info.get('description', '')
    
    story.append(Spacer(1, 50*mm))
    story.append(Paragraph(safe_text(title), styles['KoreanTitle']))
    story.append(Spacer(1, 10*mm))
    story.append(Paragraph(f"Version: {safe_text(version)}", styles['KoreanNormal']))
    story.append(Spacer(1, 5*mm))
    
    if description:
        desc_lines = description.split('\n')
        for line in desc_lines[:10]:
            line = line.strip()
            if line.startswith('#'):
                line = line.lstrip('#').strip()
                story.append(Paragraph(safe_text(line), styles['KoreanHeading2']))
            elif line.startswith('-'):
                story.append(Paragraph(f"• {safe_text(line[1:].strip())}", styles['KoreanNormal']))
            elif line:
                story.append(Paragraph(safe_text(line), styles['KoreanNormal']))
    
    # Servers
    servers = spec.get('servers', [])
    if servers:
        story.append(Spacer(1, 10*mm))
        story.append(Paragraph("Servers", styles['KoreanHeading2']))
        for server in servers:
            url = server.get('url', '')
            story.append(Paragraph(f"• {safe_text(url)}", styles['KoreanNormal']))
    
    story.append(PageBreak())
    
    # Collect endpoints by tag
    paths = spec.get('paths', {})
    endpoints_by_tag = {}
    
    for path, path_item in paths.items():
        for method in ['get', 'post', 'put', 'delete', 'patch', 'options', 'head']:
            if method in path_item:
                operation = path_item[method]
                tags = operation.get('tags', ['Untagged'])
                summary = operation.get('summary', '')
                
                for tag in tags:
                    if tag not in endpoints_by_tag:
                        endpoints_by_tag[tag] = []
                    endpoints_by_tag[tag].append({
                        'path': path,
                        'method': method.upper(),
                        'summary': summary,
                        'operation': operation,
                        'path_item': path_item
                    })
    
    sorted_tags = sorted(endpoints_by_tag.keys())
    
    # Table of Contents
    story.append(Paragraph("목차 (Table of Contents)", styles['KoreanTitle']))
    story.append(Spacer(1, 10*mm))
    
    for tag in sorted_tags:
        endpoints = endpoints_by_tag[tag]
        story.append(Paragraph(f"■ {safe_text(tag)} ({len(endpoints)} endpoints)", styles['KoreanHeading3']))
    
    story.append(PageBreak())
    
    # API Endpoints
    endpoint_count = 0
    for tag in sorted_tags:
        endpoints = endpoints_by_tag[tag]
        
        story.append(Paragraph(f"[{safe_text(tag)}]", styles['KoreanHeading1']))
        story.append(Spacer(1, 5*mm))
        
        for ep in endpoints:
            endpoint_count += 1
            path = ep['path']
            method = ep['method']
            operation = ep['operation']
            path_item = ep['path_item']
            
            summary = operation.get('summary', 'No summary')
            description = operation.get('description', '')
            
            method_color = get_method_color(method)
            
            endpoint_elements = []
            
            method_text = f'<font color="white" backColor="{method_color}">&nbsp;{method}&nbsp;</font>'
            endpoint_elements.append(
                Paragraph(f"{method_text} <font color='#2d3748'>{safe_text(path)}</font>", styles['KoreanHeading2'])
            )
            
            if summary:
                endpoint_elements.append(
                    Paragraph(f"<b>Summary:</b> {safe_text(summary)}", styles['KoreanNormal'])
                )
            
            if description:
                desc_short = description[:300] + '...' if len(description) > 300 else description
                endpoint_elements.append(
                    Paragraph(f"<b>Description:</b> {safe_text(desc_short)}", styles['KoreanNormal'])
                )
            
            # Parameters
            parameters = operation.get('parameters', []) + path_item.get('parameters', [])
            if parameters:
                endpoint_elements.append(Spacer(1, 3*mm))
                endpoint_elements.append(Paragraph("<b>Parameters:</b>", styles['KoreanNormal']))
                params_table = create_parameters_table(parameters, styles)
                if params_table:
                    endpoint_elements.append(params_table)
            
            # Request Body
            request_body = operation.get('requestBody', {})
            if request_body:
                content = request_body.get('content', {})
                for content_type, content_def in content.items():
                    schema = content_def.get('schema', {})
                    props = extract_schema_properties(schema)
                    if props:
                        endpoint_elements.append(Spacer(1, 3*mm))
                        endpoint_elements.append(Paragraph(f"<b>Request Body ({safe_text(content_type)}):</b>", styles['KoreanNormal']))
                        props_table = create_properties_table(props, styles)
                        if props_table:
                            endpoint_elements.append(props_table)
            
            # Responses
            responses = operation.get('responses', {})
            if responses:
                endpoint_elements.append(Spacer(1, 3*mm))
                endpoint_elements.append(Paragraph("<b>Responses:</b>", styles['KoreanNormal']))
                
                for status_code, response_def in list(responses.items())[:3]:
                    desc = response_def.get('description', '')
                    endpoint_elements.append(
                        Paragraph(f"• <b>{safe_text(status_code)}</b>: {safe_text(desc)}", styles['KoreanNormal'])
                    )
                    
                    content = response_def.get('content', {})
                    for content_type, content_def in content.items():
                        schema = content_def.get('schema', {})
                        props = extract_schema_properties(schema)
                        if props and len(props) <= 15:
                            props_table = create_properties_table(props, styles)
                            if props_table:
                                endpoint_elements.append(props_table)
                        break
            
            # Security
            security = operation.get('security', [])
            if security:
                security_schemes = []
                for sec in security:
                    security_schemes.extend(sec.keys())
                if security_schemes:
                    endpoint_elements.append(Spacer(1, 2*mm))
                    endpoint_elements.append(
                        Paragraph(f"<b>Security:</b> {', '.join(security_schemes)}", styles['KoreanNormal'])
                    )
            
            endpoint_elements.append(Spacer(1, 5*mm))
            
            try:
                story.append(KeepTogether(endpoint_elements))
            except:
                story.extend(endpoint_elements)
            
            if endpoint_count % 50 == 0:
                print(f"  Processed {endpoint_count} endpoints...")
        
        story.append(PageBreak())
    
    # Security Schemes
    components = spec.get('components', {})
    security_schemes = components.get('securitySchemes', {})
    if security_schemes:
        story.append(Paragraph("Security Schemes", styles['KoreanHeading1']))
        story.append(Spacer(1, 5*mm))
        
        for scheme_name, scheme_def in security_schemes.items():
            story.append(Paragraph(f"<b>{safe_text(scheme_name)}</b>", styles['KoreanHeading3']))
            scheme_type = scheme_def.get('type', '')
            scheme_scheme = scheme_def.get('scheme', '')
            story.append(Paragraph(f"Type: {safe_text(scheme_type)}", styles['KoreanNormal']))
            if scheme_scheme:
                story.append(Paragraph(f"Scheme: {safe_text(scheme_scheme)}", styles['KoreanNormal']))
            story.append(Spacer(1, 3*mm))
    
    print(f"Building PDF with {endpoint_count} endpoints...")
    doc.build(story)
    print(f"PDF created: {output_path}")


def main():
    global KOREAN_FONT
    
    if len(sys.argv) < 2:
        print(__doc__)
        print("\nError: Input file required")
        print("Usage: python convert_openapi_to_pdf_local.py <input.yaml> [output.pdf]")
        sys.exit(1)
    
    input_file = sys.argv[1]
    
    if not os.path.exists(input_file):
        print(f"Error: File not found: {input_file}")
        sys.exit(1)
    
    if len(sys.argv) >= 3:
        output_file = sys.argv[2]
    else:
        base_name = os.path.splitext(input_file)[0]
        output_file = f"{base_name}.pdf"
    
    # Setup font
    KOREAN_FONT = setup_korean_font()
    
    convert_openapi_to_pdf(input_file, output_file)
    print(f"\nDone! Output: {output_file}")


if __name__ == '__main__':
    main()
