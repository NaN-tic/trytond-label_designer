# This file is part of label_designer module for Tryton.
import base64
import io
import json
import markdown
import os
import re
import tempfile
import textwrap
from datetime import date, datetime
from html import escape

import weasyprint

try:
    import qrcode as pyqrcode
except ImportError:  # pragma: no cover
    pyqrcode = None

try:
    from trytond.tools import barcode
except ImportError:  # pragma: no cover
    barcode = None

try:
    from qrcode.image.svg import SvgImage
except ImportError:  # pragma: no cover
    SvgImage = None

try:
    from trytond.modules.html_report.engine import DualRecord, HTMLReportMixin
except ImportError:  # pragma: no cover
    DualRecord = None
    HTMLReportMixin = None

try:
    from fpdf import FPDF
except ImportError:  # pragma: no cover
    FPDF = None

try:
    from PIL import ImageColor
except ImportError:  # pragma: no cover
    ImageColor = None

try:
    import barcode as python_barcode
    from barcode.writer import ImageWriter
except ImportError:  # pragma: no cover
    python_barcode = None
    ImageWriter = None


DEFAULT_SAMPLE_BY_TYPE = {
    'text': '',
    'line': '',
    'barcode': '',
    'qrcode': '',
    'image': '',
}

SUPPORTED_BARCODES = {'ean13', 'ean14', 'gs1_128'}
DEFAULT_BARCODE_NAME = 'gs1_128'
NATIVE_TEXT_BARCODES = {'ean13', 'ean14'}
GS1_FIXED_AI_LENGTHS = {
    '00': 18,
    '01': 14,
    '02': 14,
    '11': 6,
    '13': 6,
    '15': 6,
    '17': 6,
    '20': 2,
}
GS1_VARIABLE_AIS = {'10', '21', '22', '30', '37', '240', '241', '250'}
GS1_FNC1 = '\xf1'


def gs1_date(value):
    if not value:
        return ''
    if isinstance(value, datetime):
        value = value.date()
    if isinstance(value, date):
        return value.strftime('%y%m%d')
    if isinstance(value, str):
        value = value.strip()
        for format_ in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y'):
            try:
                return datetime.strptime(value, format_).strftime('%y%m%d')
            except ValueError:
                pass
    return value


def image(value, mime_type='image/jpeg'):
    if not value:
        return ''
    if isinstance(value, memoryview):
        value = value.tobytes()
    if isinstance(value, str):
        value = value.strip()
        if value.startswith(('data:', 'http://', 'https://')):
            return value
        try:
            value.encode('ascii')
        except UnicodeEncodeError:
            return ''
        return f'data:{mime_type};base64,{value}'
    if isinstance(value, bytearray):
        value = bytes(value)
    if isinstance(value, bytes):
        encoded = base64.b64encode(value).decode('ascii')
        return f'data:{mime_type};base64,{encoded}'
    return ''


if HTMLReportMixin:
    class LabelDesignerHTMLReportMixin(HTMLReportMixin):

        @classmethod
        def get_jinja_filters(cls):
            filters = super().get_jinja_filters()
            filters.update({
                    'GS1': gs1_date,
                    'gs1_date': gs1_date,
                    'image': image,
                    })
            return filters
else:  # pragma: no cover
    LabelDesignerHTMLReportMixin = None


class _LabelFormattedRecord:

    def __init__(self, record):
        self._record = record
        self._cache = {}

    def __getattr__(self, name):
        if name in self._cache:
            return self._cache[name]
        value = self._get_value(name)
        field = self._record._fields.get(name)
        if field and field._type in {
                'many2one', 'one2one', 'reference'} and value:
            value = _LabelTemplateRecord(value).render
        self._cache[name] = value
        return value

    def _get_value(self, name):
        try:
            return getattr(self._record, name)
        except AttributeError:
            field = self._record._fields.get(name)
            getter = getattr(field, 'getter', None) if field else None
            if getter:
                values = getattr(self._record.__class__, getter)(
                    [self._record], name)
                return values.get(self._record.id, '')
            raise


class _LabelTemplateRecord:

    def __init__(self, record):
        self.raw = record
        self.render = _LabelFormattedRecord(record)

    def __getattr__(self, name):
        field = self.raw._fields.get(name)
        if not field:
            raise AttributeError(name)
        value = getattr(self.raw, name)
        if field._type in {'many2one', 'one2one', 'reference'} and value:
            return _LabelTemplateRecord(value)
        if field._type in {'one2many', 'many2many'} and value:
            return [_LabelTemplateRecord(record) for record in value]
        return value


def resolve_attr(record, path, default=''):
    if not record or not path:
        return default
    value = record
    for chunk in path.split('.'):
        value = getattr(value, chunk, None)
        if value is None:
            return default
    return value


def _as_template_string(value):
    value = (value or '').strip()
    if not value:
        return ''
    if '{{' in value or '{%' in value:
        return value
    return re.sub(r'\{([^{}]+)\}', r'{{ \1 }}', value)


def _has_template_expression(value):
    return bool(re.search(r'\{[%{]?[^{}]+[%}]?\}', str(value or '')))


def _render_simple_brace_expressions(value_template, record=None):
    if not value_template or not record:
        return ''
    replaced = False

    def replace(match):
        nonlocal replaced
        expression = match.group(1).strip()
        if not expression.startswith('o.'):
            return match.group(0)
        try:
            value = resolve_attr(record, expression[2:], default=None)
        except Exception:
            return match.group(0)
        if value is None:
            return match.group(0)
        replaced = True
        return str(value)

    value = re.sub(r'\{([^{}]+)\}', replace, value_template)
    return value if replaced else ''


def render_value_template(value_template, record=None, fallback=''):
    if not value_template or not LabelDesignerHTMLReportMixin:
        return fallback
    template = _as_template_string(value_template)
    if not template:
        return fallback
    prefix = '{% set o = record %}'
    render_records = []
    if record and DualRecord and hasattr(record, '_fields'):
        render_records.append(_LabelTemplateRecord(record))
        render_records.append(DualRecord(record))
    if record not in render_records:
        render_records.append(record)
    for render_record in render_records:
        records = [render_record] if render_record else []
        try:
            value = LabelDesignerHTMLReportMixin.render_template_jinja(
                None, prefix + template, record=render_record, records=records)
        except Exception:
            value = _render_simple_brace_expressions(
                value_template, render_record)
            if value:
                return value
            continue
        value = (value or '').strip()
        if value:
            return value
        value = _render_simple_brace_expressions(value_template, render_record)
        if value:
            return value
    return fallback


def render_markdown(value):
    value = value or ''
    return markdown.markdown(
        value,
        extensions=['extra', 'nl2br'],
        output_format='html5')


def designer_payload(design):
    return json.dumps(design, indent=2, sort_keys=True)


def designer_preview_payload(design, record=None):
    design = dict(design or {})
    elements = []
    for element in design.get('elements', []):
        preview = dict(element)
        if element.get('type') == 'barcode':
            preview['preview_value'] = _barcode_display_text(element, record)
        elif element.get('type') == 'image':
            preview['preview_image_source'] = _image_source(element, record)
        elif element.get('type') != 'line':
            preview['preview_value'] = _element_text(element, record)
        if element.get('type') in {'barcode', 'qrcode'}:
            preview['preview_image'] = _image(element, record)
        elements.append(preview)
    design['elements'] = elements
    return json.dumps(design, indent=2, sort_keys=True)


def _safe_string(value):
    return repr(value or '')


def _format_number(value):
    if value is None:
        return '0'
    if float(value).is_integer():
        return str(int(value))
    return ('%.4f' % float(value)).rstrip('0').rstrip('.')


def _unit_value(value, unit):
    return f'{_format_number(value)}{unit}'


def _css_class(name):
    return ''.join(ch if ch.isalnum() or ch in '-_' else '-'
        for ch in (name or '')).strip('-_') or 'element'


def _element_selector(element, index):
    base = _css_class(element.get('css_class') or element.get('name'))
    return f'label-element-{index}-{base}'


def _element_text(element, record=None):
    if element['type'] in {'barcode', 'qrcode'}:
        fallback = element.get('sample_value') or DEFAULT_SAMPLE_BY_TYPE[element['type']]
    else:
        fallback = (
            element.get('sample_value')
            or DEFAULT_SAMPLE_BY_TYPE.get(element['type'], ''))
    value_template = element.get('value_template')
    if not value_template and record and _has_template_expression(fallback):
        value_template = fallback
        fallback = DEFAULT_SAMPLE_BY_TYPE.get(element['type'], '')
    if record and '{' in str(fallback or '') and '}' in str(fallback or ''):
        fallback = DEFAULT_SAMPLE_BY_TYPE.get(element['type'], '')
    return render_value_template(
        value_template, record, fallback=fallback)


def _image_source(element, record=None):
    value = element.get('image_source')
    if not value:
        return ''
    if record and _has_template_expression(value):
        return render_value_template(value, record, fallback='')
    return str(value or '').strip()


def _image_object_fit(element):
    fit = element.get('image_fit') or 'contain'
    if fit == 'fill':
        return 'fill'
    if fit == 'cover':
        return 'cover'
    return 'contain'


def _pdf_text(value):
    value = value or ''
    value = re.sub(r'(?i)<br\s*/?>', '\n', str(value))
    value = re.sub(r'</p\s*>', '\n', value, flags=re.IGNORECASE)
    value = re.sub(r'<[^>]+>', '', value)
    return value.replace('\r\n', '\n').replace('\r', '\n')


def _barcode_sample(element, record=None):
    value = _element_text(element, record)
    if element['type'] == 'qrcode':
        return value
    if _barcode_name(element) in {'ean13', 'ean14'}:
        return re.sub(r'\D+', '', value or '')
    if _barcode_name(element) == 'gs1_128':
        return _compact_gs1_value(value)
    return value


def _barcode_name(element):
    barcode_name = element.get('barcode_name')
    if barcode_name in SUPPORTED_BARCODES:
        return barcode_name
    return DEFAULT_BARCODE_NAME


def _compact_gs1_value(value):
    return re.sub(r'[\s()]+', '', str(value or '')).replace('\x1d', GS1_FNC1)


def _gs1_ai_at(value, position):
    for size in (4, 3, 2):
        ai = value[position:position + size]
        if ai in GS1_FIXED_AI_LENGTHS or ai in GS1_VARIABLE_AIS:
            return ai
    return None


def _next_gs1_ai_position(value, position):
    for index in range(position + 1, len(value)):
        ai = _gs1_ai_at(value, index)
        if not ai:
            continue
        length = GS1_FIXED_AI_LENGTHS.get(ai)
        if length is None or index + len(ai) + length <= len(value):
            return index
    return len(value)


def _gs1_human_value(value):
    if '(' in str(value or '') and ')' in str(value or ''):
        return re.sub(r'\s+', '', str(value or ''))
    compact = _compact_gs1_value(value)
    if not compact:
        return ''
    position = 0
    parts = []
    while position < len(compact):
        ai = _gs1_ai_at(compact, position)
        if not ai:
            if not parts:
                return str(value or '')
            parts.append(compact[position:])
            break
        data_start = position + len(ai)
        length = GS1_FIXED_AI_LENGTHS.get(ai)
        if length is None:
            data_end = _next_gs1_ai_position(compact, data_start)
        else:
            data_end = data_start + length
        if data_end > len(compact) or data_start == data_end:
            if not parts:
                return str(value or '')
            parts.append(compact[position:])
            break
        parts.append(f'({ai}){compact[data_start:data_end]}')
        position = data_end
    return ''.join(parts)


def _gs1_parts_from_parentheses(value):
    value = re.sub(r'\s+', '', str(value or ''))
    position = 0
    parts = []
    while position < len(value):
        if value[position] != '(':
            return []
        end = value.find(')', position + 1)
        if end < 0:
            return []
        ai = value[position + 1:end]
        if ai not in GS1_FIXED_AI_LENGTHS and ai not in GS1_VARIABLE_AIS:
            return []
        data_start = end + 1
        next_ai = len(value)
        search = data_start
        while search < len(value):
            candidate = value.find('(', search)
            if candidate < 0:
                break
            candidate_end = value.find(')', candidate + 1)
            if candidate_end < 0:
                break
            candidate_ai = value[candidate + 1:candidate_end]
            if (candidate_ai in GS1_FIXED_AI_LENGTHS
                    or candidate_ai in GS1_VARIABLE_AIS):
                next_ai = candidate
                break
            search = candidate + 1
        data = value[data_start:next_ai]
        if not data:
            return []
        parts.append((ai, data.replace('\x1d', GS1_FNC1)))
        position = next_ai
    return parts


def _gs1_parts_from_compact(value):
    compact = _compact_gs1_value(value)
    position = 0
    parts = []
    while position < len(compact):
        ai = _gs1_ai_at(compact, position)
        if not ai:
            return []
        data_start = position + len(ai)
        length = GS1_FIXED_AI_LENGTHS.get(ai)
        if length is None:
            data_end = _next_gs1_ai_position(compact, data_start)
        else:
            data_end = data_start + length
        if data_end > len(compact) or data_start == data_end:
            return []
        parts.append((ai, compact[data_start:data_end]))
        position = data_end
    return parts


def _gs1_encoded_value(value):
    raw_value = str(value or '')
    if GS1_FNC1 in raw_value:
        return _compact_gs1_value(raw_value)
    parts = _gs1_parts_from_parentheses(raw_value)
    if not parts:
        parts = _gs1_parts_from_compact(raw_value)
    if not parts:
        return _compact_gs1_value(raw_value)
    encoded = []
    for index, (ai, data) in enumerate(parts):
        encoded.append(ai + data)
        if ai in GS1_VARIABLE_AIS and index < len(parts) - 1:
            encoded.append(GS1_FNC1)
    return ''.join(encoded)


def _barcode_display_text(element, record=None):
    value = _element_text(element, record)
    if _barcode_name(element) == 'gs1_128':
        return _gs1_human_value(value)
    return _barcode_sample(element, record)


def _barcode_render_value(element, record=None):
    if _barcode_name(element) == 'gs1_128':
        return _gs1_encoded_value(_barcode_display_text(element, record))
    return _barcode_sample(element, record)


def _image(element, record=None):
    if element['type'] == 'barcode':
        return _png_data_uri(_barcode_png(element, record))
    if element['type'] == 'qrcode':
        return _svg_data_uri(_svg_value(element, record))
    if not HTMLReportMixin:
        return _svg_data_uri(_svg_value(element, record))
    try:
        if element['type'] == 'qrcode':
            return _svg_data_uri(_svg_value(element, record))
    except Exception:
        return ''
    return ''


def _strip_svg_text(
        svg, keep_text=False, preserve_aspect_ratio='none',
        output_width=None, output_height=None, output_unit=None):
    svg = svg or ''
    svg = re.sub(r'<\?xml[^>]*\?>', '', svg, flags=re.IGNORECASE)
    svg = re.sub(r'<!DOCTYPE[^>]*>', '', svg, flags=re.IGNORECASE)
    if not keep_text:
        svg = re.sub(r'<text\b[^>]*>.*?</text>', '', svg, flags=re.DOTALL)
    svg = re.sub(r'<g\b[^>]*>\s*</g>', '', svg, flags=re.DOTALL)
    if preserve_aspect_ratio == 'none':
        svg = _normalize_svg_root(
            svg, preserve_aspect_ratio=preserve_aspect_ratio,
            output_width=output_width, output_height=output_height,
            output_unit=output_unit)
    else:
        svg = _set_svg_preserve_aspect_ratio(
            svg, preserve_aspect_ratio=preserve_aspect_ratio)
    return svg.strip()


def _set_svg_preserve_aspect_ratio(svg, preserve_aspect_ratio='xMidYMid meet'):
    match = re.search(r'<svg(?P<attrs>[^>]*)>', svg, flags=re.IGNORECASE)
    if not match:
        return svg
    attrs = re.sub(
        r'\s+preserveAspectRatio="[^"]*"',
        '',
        match.group('attrs'),
        flags=re.IGNORECASE)
    replacement = (
        f'<svg{attrs} preserveAspectRatio="{preserve_aspect_ratio}">')
    return svg[:match.start()] + replacement + svg[match.end():]


def _normalize_svg_root(
        svg, preserve_aspect_ratio='none',
        output_width=None, output_height=None, output_unit=None):
    match = re.search(
        r'<svg(?P<before>[^>]*)\swidth="(?P<width>[^"]+)"\sheight="(?P<height>[^"]+)"(?P<after>[^>]*)>',
        svg, flags=re.IGNORECASE)
    if not match:
        return svg
    width = re.sub(r'[^0-9.]+', '', match.group('width') or '') or '0'
    height = re.sub(r'[^0-9.]+', '', match.group('height') or '') or '0'
    before = match.group('before')
    after = match.group('after')
    root_width = '100%'
    root_height = '100%'
    if output_width and output_height and output_unit:
        root_width = _unit_value(output_width, output_unit)
        root_height = _unit_value(output_height, output_unit)
    replacement = (
        f'<svg{before} width="{root_width}" height="{root_height}" '
        f'viewBox="0 0 {width} {height}" preserveAspectRatio="{preserve_aspect_ratio}"{after}>')
    return svg[:match.start()] + replacement + svg[match.end():]


def _svg_value(element, record=None):
    if element['type'] == 'barcode':
        if not barcode:
            return '<div>python-barcode not installed</div>'
        barcode_name = _barcode_name(element)
        try:
            image = barcode.generate_svg(
                barcode_name,
                _barcode_render_value(element, record),
                width=max(float(element.get('barcode_module_width') or 0.2), 0.05),
                height=max(float(element.get('barcode_module_height') or 15.0), 1.0),
                border=max(float(element.get('barcode_quiet_zone') or 1.0), 0.0),
                font_size=float(element.get('barcode_font_size') or 8.0),
                text_distance=float(element.get('barcode_text_distance') or 1.0),
                background='transparent',
                foreground=element.get('color') or '#111111',
            )
        except Exception as exc:
            return f'<div>barcode error: {escape(str(exc))}</div>'
        return _strip_svg_text(
            image.getvalue().decode('utf-8'),
            keep_text=barcode_name in NATIVE_TEXT_BARCODES,
            preserve_aspect_ratio=(
                'xMidYMid meet'
                if barcode_name in NATIVE_TEXT_BARCODES else 'none'),
            output_width=element.get('width'),
            output_height=element.get('height'),
            output_unit=element.get('unit') or 'mm')
    if element['type'] == 'qrcode':
        if not pyqrcode or not SvgImage:
            return '<div>qrcode not installed</div>'
        error_correction = getattr(
            pyqrcode,
            f'ERROR_CORRECT_{str(element.get("qr_error_correction") or "M").upper()}',
            pyqrcode.ERROR_CORRECT_M)
        qr_code = pyqrcode.make(
            _barcode_sample(element, record),
            image_factory=SvgImage,
            error_correction=error_correction,
            box_size=max(int(element.get('qr_box_size') or 6), 1),
            border=max(int(element.get('qr_border') or 1), 0),
        )
        output = io.BytesIO()
        qr_code.save(stream=output)
        return output.getvalue().decode('utf-8')
    return ''


def _svg_data_uri(svg):
    if not svg or svg.startswith('<div>'):
        return ''
    encoded = base64.b64encode(svg.encode('utf-8')).decode('ascii')
    return f'data:image/svg+xml;base64,{encoded}'


def _png_data_uri(data):
    if not data:
        return ''
    encoded = base64.b64encode(data).decode('ascii')
    return f'data:image/png;base64,{encoded}'


def _jinja_literal(value):
    if value is None:
        return 'none'
    return json.dumps(value)


def _element_css(element, unit, selector):
    justify_content = {
        'left': 'flex-start',
        'center': 'center',
        'right': 'flex-end',
    }.get(element.get('text_align'), 'flex-start')
    vertical_align = {
        'top': 'top',
        'center': 'middle',
        'bottom': 'bottom',
    }.get(element.get('vertical_align'), 'top')
    lines = [
        f'.{selector} {{',
        '  position: absolute;',
        f'  left: {_unit_value(element.get("x", 0), unit)};',
        f'  top: {_unit_value(element.get("y", 0), unit)};',
        f'  width: {_unit_value(element.get("width", 0), unit)};',
        f'  height: {_unit_value(element.get("height", 0), unit)};',
    ]
    show_border = element.get('show_border')
    if show_border is None:
        show_border = (
            float(element.get('border_width') or 0) > 0
            or (element.get('border_color') not in (None, '', 'transparent')))
    if element['type'] == 'text':
        lines.append('  display: table;')
    elif element['type'] != 'line':
        lines.append('  display: flex;')
        lines.append('  align-items: flex-start;')
    else:
        lines.append('  display: block;')
    if element['type'] == 'line':
        lines.append(f'  border-top: {_unit_value(element.get("border_width", 0.3), unit)} '
            f'solid {element.get("border_color") or "#111111"};')
    else:
        font_size = max(float(element.get('font_size', 3)) * 1.2, 1)
        lines.extend([
            f'  justify-content: {justify_content};',
            f'  color: {element.get("color") or "#111111"};',
            f'  background: {element.get("background_color") or "transparent"};',
            f'  font-size: {_unit_value(font_size, unit)};',
            '  line-height: 1;',
            f'  text-align: {element.get("text_align") or "left"};',
            f'  padding: {_unit_value(element.get("padding_y", 0), unit)} '
            f'{_unit_value(element.get("padding_x", 0), unit)};',
            f'  border: {_unit_value(element.get("border_width", 0) if show_border else 0, unit)} solid '
            f'{(element.get("border_color") or "#111111") if show_border else "transparent"};',
            f'  border-radius: {_unit_value(element.get("border_radius", 0), unit)};',
            '  box-sizing: border-box;',
            '  overflow: hidden;',
            '  font-family: Arial, Helvetica, sans-serif;',
        ])
        if element['type'] in {'barcode', 'qrcode'}:
            lines.append('  justify-content: center;')
        if element['type'] == 'barcode':
            lines.extend([
                '  display: block;',
            ])
    lines.append('}')
    if element['type'] == 'text':
        lines.extend([
            f'.{selector} .label-markdown {{',
            '  display: table-cell;',
            f'  vertical-align: {vertical_align};',
            f'  text-align: {element.get("text_align") or "left"};',
            '}',
        ])
    if element['type'] in {'qrcode', 'image'}:
        lines.extend([
            f'.{selector} svg {{',
            '  width: 100%;',
            '  height: 100%;',
            '  display: block;',
            '}',
            f'.{selector} img {{',
            '  width: 100%;',
            '  height: 100%;',
            '  display: block;',
            f'  object-fit: {_image_object_fit(element)};',
            '}',
        ])
    if element['type'] == 'barcode':
        lines.extend([
            f'.{selector} .barcode-svg {{',
            '  position: absolute;',
            '  left: 0;',
            '  right: 0;',
            '  top: 0;',
            '  height: 78%;',
            '  line-height: 0;',
            '}',
            f'.{selector} .barcode-image {{',
            '  width: 100%;',
            '  height: 100%;',
            '  display: block;',
            '  object-fit: fill;',
            '  image-rendering: crisp-edges;',
            '  image-rendering: pixelated;',
            '}',
            f'.{selector} .barcode-placeholder-image {{',
            '  width: 100%;',
            '  height: 100%;',
            '  display: block;',
            '  object-fit: fill;',
            '  image-rendering: crisp-edges;',
            '  image-rendering: pixelated;',
            '}',
            f'.{selector} .barcode-value {{',
            '  position: absolute;',
            '  left: 0;',
            '  right: 0;',
            '  top: 78%;',
            '  height: 22%;',
            '  font-size: 0.3em;',
            '  line-height: 1.1;',
            '  letter-spacing: 0;',
            '  text-align: center;',
            '  white-space: nowrap;',
            '  overflow: hidden;',
            '  text-overflow: ellipsis;',
            '}',
        ])
    return '\n'.join(lines)


def _designer_preview_css():
    return [
        '.label-designer-placeholder {',
        '  width: 100%;',
        '  text-align: center;',
        '  font-size: inherit;',
        '  letter-spacing: 0.04em;',
        '}',
        '.barcode-placeholder {',
        '  position: relative;',
        '  display: block;',
        '  height: 100%;',
        '  padding: 0;',
        '  box-sizing: border-box;',
        '  color: #111;',
        '}',
        '.barcode-placeholder-bars {',
        '  position: absolute;',
        '  left: 0;',
        '  right: 0;',
        '  top: 0;',
        '  height: 78%;',
        '  min-height: 0;',
        '  overflow: hidden;',
        '}',
        '.barcode-placeholder-image {',
        '  position: absolute;',
        '  inset: 0;',
        '  width: 100%;',
        '  height: 100%;',
        '  line-height: 0;',
        '  image-rendering: crisp-edges;',
        '  image-rendering: pixelated;',
        '  background-repeat: no-repeat;',
        '  background-size: 100% 100%;',
        '  background-position: center bottom;',
        '  object-fit: fill;',
        '  object-position: center bottom;',
        '  display: block;',
        '  background-color: #fff;',
        '}',
        '.barcode-placeholder.native-text {',
        '  padding: 0;',
        '}',
        '.barcode-placeholder.native-text .barcode-placeholder-bars {',
        '  height: 100%;',
        '  min-height: 0;',
        '  border: 0;',
        '  background: transparent;',
        '}',
        '.barcode-placeholder.native-text .barcode-placeholder-image {',
        '  inset: 0 0 8% 0;',
        '  object-fit: contain;',
        '  object-position: center top;',
        '}',
        '.barcode-placeholder-value {',
        '  position: absolute;',
        '  left: 0;',
        '  right: 0;',
        '  top: 78%;',
        '  height: 22%;',
        '  font-size: 0.3em;',
        '  line-height: 1.1;',
        '  letter-spacing: 0;',
        '  text-align: center;',
        '  white-space: nowrap;',
        '  overflow: hidden;',
        '  text-overflow: ellipsis;',
        '}',
        '.label-designer-qrcode-image {',
        '  width: 100%;',
        '  height: 100%;',
        '  object-fit: fill;',
        '  display: block;',
        '  background: #fff;',
        '}',
    ]


def _python_helper():
    return textwrap.dedent("""
        from dominate.tags import div, img
        from dominate.util import raw
        from datetime import date, datetime
        import base64
        import io
        import re

        try:
            from trytond.tools import qrcode as tryton_qrcode
        except ImportError:  # pragma: no cover
            tryton_qrcode = None

        try:
            import barcode as python_barcode
            from barcode.writer import ImageWriter
        except ImportError:  # pragma: no cover
            python_barcode = None
            ImageWriter = None

        try:
            from trytond.modules.html_report.engine import (
                DualRecord, HTMLReportMixin)
        except ImportError:  # pragma: no cover
            DualRecord = None
            HTMLReportMixin = None


        def gs1_date(value):
            if not value:
                return ''
            if isinstance(value, datetime):
                value = value.date()
            if isinstance(value, date):
                return value.strftime('%y%m%d')
            if isinstance(value, str):
                value = value.strip()
                for format_ in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y'):
                    try:
                        return datetime.strptime(value, format_).strftime(
                            '%y%m%d')
                    except ValueError:
                        pass
            return value


        def image(value, mime_type='image/jpeg'):
            if not value:
                return ''
            if isinstance(value, memoryview):
                value = value.tobytes()
            if isinstance(value, str):
                value = value.strip()
                if value.startswith(('data:', 'http://', 'https://')):
                    return value
                return 'data:%s;base64,%s' % (mime_type, value)
            if isinstance(value, bytearray):
                value = bytes(value)
            if isinstance(value, bytes):
                return 'data:%s;base64,%s' % (
                    mime_type, base64.b64encode(value).decode('ascii'))
            return ''


        if HTMLReportMixin:
            class LabelDesignerHTMLReportMixin(HTMLReportMixin):

                @classmethod
                def get_jinja_filters(cls):
                    filters = super().get_jinja_filters()
                    filters.update({
                            'GS1': gs1_date,
                            'gs1_date': gs1_date,
                            'image': image,
                            })
                    return filters
        else:  # pragma: no cover
            LabelDesignerHTMLReportMixin = None


        def resolve_attr(record, path, default=''):
            if not record or not path:
                return default
            value = record
            for chunk in path.split('.'):
                value = getattr(value, chunk, None)
                if value is None:
                    return default
            return value


        def render_value_template(value_template, record=None, fallback=''):
            if not value_template or not LabelDesignerHTMLReportMixin:
                return fallback
            template = value_template.strip()
            if not template:
                return fallback
            if '{{' not in template and '{%' not in template:
                template = re.sub(r'\\{([^{}]+)\\}', r'{{ \\1 }}', template)
            if record and DualRecord and hasattr(record, '_fields'):
                record = DualRecord(record)
            try:
                value = LabelDesignerHTMLReportMixin.render_template_jinja(
                    None, '{% set o = record %}' + template,
                    record=record, records=[record] if record else [])
            except Exception:
                return fallback
            value = (value or '').strip()
            return value or fallback


        GS1_FIXED_AI_LENGTHS = {
            '00': 18,
            '01': 14,
            '02': 14,
            '11': 6,
            '13': 6,
            '15': 6,
            '17': 6,
            '20': 2,
        }
        GS1_VARIABLE_AIS = {
            '10', '21', '22', '30', '37', '240', '241', '250'}
        GS1_FNC1 = '\\xf1'


        def compact_gs1_value(value):
            return re.sub(r'[\\s()]+', '', str(value or '')).replace(
                '\\x1d', GS1_FNC1)


        def gs1_ai_at(value, position):
            for size in (4, 3, 2):
                ai = value[position:position + size]
                if ai in GS1_FIXED_AI_LENGTHS or ai in GS1_VARIABLE_AIS:
                    return ai
            return None


        def next_gs1_ai_position(value, position):
            for index in range(position + 1, len(value)):
                ai = gs1_ai_at(value, index)
                if not ai:
                    continue
                length = GS1_FIXED_AI_LENGTHS.get(ai)
                if length is None or index + len(ai) + length <= len(value):
                    return index
            return len(value)


        def gs1_parts_from_parentheses(value):
            value = re.sub(r'\\s+', '', str(value or ''))
            position = 0
            parts = []
            while position < len(value):
                if value[position] != '(':
                    return []
                end = value.find(')', position + 1)
                if end < 0:
                    return []
                ai = value[position + 1:end]
                if ai not in GS1_FIXED_AI_LENGTHS and ai not in GS1_VARIABLE_AIS:
                    return []
                data_start = end + 1
                next_ai = len(value)
                search = data_start
                while search < len(value):
                    candidate = value.find('(', search)
                    if candidate < 0:
                        break
                    candidate_end = value.find(')', candidate + 1)
                    if candidate_end < 0:
                        break
                    candidate_ai = value[candidate + 1:candidate_end]
                    if (candidate_ai in GS1_FIXED_AI_LENGTHS
                            or candidate_ai in GS1_VARIABLE_AIS):
                        next_ai = candidate
                        break
                    search = candidate + 1
                data = value[data_start:next_ai]
                if not data:
                    return []
                parts.append((ai, data.replace('\\x1d', GS1_FNC1)))
                position = next_ai
            return parts


        def gs1_parts_from_compact(value):
            compact = compact_gs1_value(value)
            position = 0
            parts = []
            while position < len(compact):
                ai = gs1_ai_at(compact, position)
                if not ai:
                    return []
                data_start = position + len(ai)
                length = GS1_FIXED_AI_LENGTHS.get(ai)
                if length is None:
                    data_end = next_gs1_ai_position(compact, data_start)
                else:
                    data_end = data_start + length
                if data_end > len(compact) or data_start == data_end:
                    return []
                parts.append((ai, compact[data_start:data_end]))
                position = data_end
            return parts


        def gs1_encoded_value(value):
            raw_value = str(value or '')
            if GS1_FNC1 in raw_value:
                return compact_gs1_value(raw_value)
            parts = gs1_parts_from_parentheses(raw_value)
            if not parts:
                parts = gs1_parts_from_compact(raw_value)
            if not parts:
                return compact_gs1_value(raw_value)
            encoded = []
            for index, (ai, data) in enumerate(parts):
                encoded.append(ai + data)
                if ai in GS1_VARIABLE_AIS and index < len(parts) - 1:
                    encoded.append(GS1_FNC1)
            return ''.join(encoded)


        def gs1_human_value(value):
            if '(' in str(value or '') and ')' in str(value or ''):
                return re.sub(r'\\s+', '', str(value or ''))
            compact = compact_gs1_value(value)
            if not compact:
                return ''
            position = 0
            parts = []
            while position < len(compact):
                ai = gs1_ai_at(compact, position)
                if not ai:
                    if not parts:
                        return str(value or '')
                    parts.append(compact[position:])
                    break
                data_start = position + len(ai)
                length = GS1_FIXED_AI_LENGTHS.get(ai)
                if length is None:
                    data_end = next_gs1_ai_position(compact, data_start)
                else:
                    data_end = data_start + length
                if data_end > len(compact) or data_start == data_end:
                    if not parts:
                        return str(value or '')
                    parts.append(compact[position:])
                    break
                parts.append('(%s)%s' % (ai, compact[data_start:data_end]))
                position = data_end
            return ''.join(parts)


        def barcode_render_value(name, value):
            if name == 'gs1_128':
                return gs1_encoded_value(value)
            return value


        def barcode_display_text(name, value):
            if name == 'gs1_128':
                return gs1_human_value(value)
            return value


        def render_barcode_image(name, code, color='#111111',
                module_width=0.2, module_height=15.0, quiet_zone=1.0,
                font_size=8.0, text_distance=1.0):
            if not python_barcode or not ImageWriter:
                return ''
            generator = python_barcode.get(name)
            output = io.BytesIO()
            generator(
                barcode_render_value(name, barcode_display_text(name, code)),
                writer=ImageWriter()).write(output, options={
                    'format': 'PNG',
                    'module_width': max(float(module_width or 0.2), 0.05),
                    'module_height': max(float(module_height or 15.0), 1.0),
                    'quiet_zone': max(float(quiet_zone or 1.0), 0.0),
                    'font_size': 0,
                    'text_distance': 0,
                    'background': 'white',
                    'foreground': color,
                }, text='')
            encoded = base64.b64encode(output.getvalue()).decode('ascii')
            return 'data:image/png;base64,%s' % encoded


        def render_qrcode_svg(code, box_size=6, border=1,
                error_correction='M'):
            if not tryton_qrcode:
                return '<div>qrcode unavailable</div>'
            image = tryton_qrcode.generate_svg(
                str(code), box_size=box_size, border=border,
                error_correction=error_correction)
            return image.getvalue().decode('utf-8')
    """).strip()


def _python_element(element, selector):
    if element['type'] == 'text':
        text = (
            "render_value_template(%s, record, fallback=%s)"
            % (
                _safe_string(element.get('value_template')),
                _safe_string(_element_text(element)),
            ))
    elif element['type'] == 'barcode':
        return (
            "div(img(src=render_barcode_image(%s, "
            "render_value_template(%s, record, fallback=%s), "
            "color=%s, module_width=%s, module_height=%s, quiet_zone=%s, "
            "font_size=%s, text_distance=%s), cls='barcode-image'), "
            "cls='barcode-svg'), div(barcode_display_text(%s, "
            "render_value_template(%s, record, fallback=%s)), "
            "cls='barcode-value'), cls='label-element %s')"
            % (
                _safe_string(_barcode_name(element)),
                _safe_string(element.get('value_template')),
                _safe_string(_barcode_sample(element)),
                _safe_string(element.get('color') or '#111111'),
                repr(float(element.get('barcode_module_width') or 0.2)),
                repr(float(element.get('barcode_module_height') or 15.0)),
                repr(float(element.get('barcode_quiet_zone') or 1.0)),
                repr(float(element.get('barcode_font_size') or 8.0)),
                repr(float(element.get('barcode_text_distance') or 1.0)),
                _safe_string(_barcode_name(element)),
                _safe_string(element.get('value_template')),
                _safe_string(_barcode_sample(element)),
                selector,
            ))
    elif element['type'] == 'qrcode':
        return (
            "div(raw(render_qrcode_svg(render_value_template(%s, record, "
            "fallback=%s), "
            "box_size=%s, border=%s, error_correction=%s)), "
            "cls='label-element %s')"
            % (
                _safe_string(element.get('value_template')),
                _safe_string(_barcode_sample(element)),
                repr(int(element.get('qr_box_size') or 6)),
                repr(int(element.get('qr_border') or 1)),
                _safe_string(element.get('qr_error_correction') or 'M'),
                selector,
            ))
    elif element['type'] == 'image':
        return (
            "div(img(src=render_value_template(%s, record, fallback=%s), "
            "cls='label-image'), cls='label-element %s')"
            % (
                _safe_string(element.get('image_source')),
                _safe_string(_image_source(element)),
                selector,
            ))
    else:
        text = None

    if text is None:
        return f"div(cls='label-element {selector}')"
    return f"div({text}, cls='label-element {selector}')"


def generate_label_assets(design):
    unit = design.get('unit', 'mm')
    width = design.get('width', 100)
    height = design.get('height', 50)
    background = design.get('background_color') or '#ffffff'
    elements = design.get('elements', [])

    css_blocks = [
        '@page {',
        f'  size: {_unit_value(width, unit)} {_unit_value(height, unit)};',
        '  margin: 0;',
        '}',
        'html, body {',
        '  margin: 0;',
        '  padding: 0;',
        '  font-family: Arial, Helvetica, sans-serif;',
        '}',
        '.label-sheet {',
        '  position: relative;',
        '  overflow: hidden;',
        f'  width: {_unit_value(width, unit)};',
        f'  height: {_unit_value(height, unit)};',
        f'  background: {background};',
        '}',
        '.label-element {',
        '  box-sizing: border-box;',
        '}',
        '.label-markdown {',
        '  width: 100%;',
        '  white-space: normal;',
        '  overflow-wrap: anywhere;',
        '  line-height: 1;',
        '}',
        '.label-markdown > * {',
        '  margin: 0;',
        '}',
        '.label-markdown p + p {',
        '  margin-top: 0.3em;',
        '}',
    ]
    css_blocks.extend(_designer_preview_css())

    python_lines = [
        _python_helper(),
        '',
        '',
        'def build_label(record=None):',
        "    with div(cls='label-sheet') as root:",
    ]

    html_lines = [
        '<!DOCTYPE html>',
        '<html>',
        '<head>',
        '  <meta charset="utf-8">',
        '  <style>',
    ]

    for index, element in enumerate(elements, start=1):
        selector = _element_selector(element, index)
        css_blocks.append(_element_css(element, unit, selector))
        python_lines.append(f'        {_python_element(element, selector)}')
    html_lines.extend([
        '  </style>',
        '</head>',
        '<body>',
        '  <div class="label-sheet">',
    ])
    for index, element in enumerate(elements, start=1):
        selector = _element_selector(element, index)
        if element['type'] == 'line':
            html_lines.append(f'    <div class="label-element {selector}"></div>')
        elif element['type'] == 'barcode':
            text = escape(str(_barcode_display_text(element)))
            image_src = escape(_image(element), quote=True)
            html_lines.append(
                f'    <div class="label-element {selector}">'
                f'<div class="barcode-svg">'
                f'<img class="barcode-image" src="{image_src}"/></div>'
                f'<div class="barcode-value">{text}</div>'
                f'</div>')
        elif element['type'] == 'qrcode':
            html_lines.append(
                f'    <div class="label-element {selector}">{_svg_value(element)}</div>')
        elif element['type'] == 'image':
            source = escape(_image_source(element), quote=True)
            html_lines.append(
                f'    <div class="label-element {selector}">'
                f'<img class="label-image" src="{source}"/></div>')
        else:
            text = render_markdown(str(_element_text(element)))
            html_lines.append(
                f'    <div class="label-element {selector}"><div class="label-markdown">{text}</div></div>')
    html_lines.extend([
        '  </div>',
        '</body>',
        '</html>',
    ])

    python_lines.append('        return root')

    return {
        'python': '\n'.join(python_lines).strip() + '\n',
        'css': '\n\n'.join(css_blocks).strip() + '\n',
        'html': '\n'.join(html_lines).strip() + '\n',
    }


def render_label_html(design, record=None):
    css = render_label_css(design)
    body = render_label_markup(design, record)
    return '\n'.join([
            '<!DOCTYPE html>',
            '<html>',
            '<head>',
            '  <meta charset="utf-8">',
            '  <style>',
            css,
            '  </style>',
            '</head>',
            '<body>',
            body,
            '</body>',
            '</html>',
            ]).strip() + '\n'


def render_label_css(design):
    unit = design.get('unit', 'mm')
    width = design.get('width', 100)
    height = design.get('height', 50)
    background = design.get('background_color') or '#ffffff'
    elements = design.get('elements', [])

    css_blocks = [
        '@page {',
        f'  size: {_unit_value(width, unit)} {_unit_value(height, unit)};',
        '  margin: 0;',
        '}',
        'html, body {',
        '  margin: 0;',
        '  padding: 0;',
        '  font-family: Arial, Helvetica, sans-serif;',
        '}',
        '.label-sheet {',
        '  position: relative;',
        '  overflow: hidden;',
        f'  width: {_unit_value(width, unit)};',
        f'  height: {_unit_value(height, unit)};',
        f'  background: {background};',
        '}',
        '.label-element {',
        '  box-sizing: border-box;',
        '}',
        '.label-markdown {',
        '  width: 100%;',
        '  white-space: normal;',
        '  overflow-wrap: anywhere;',
        '  line-height: 1;',
        '}',
        '.label-markdown > * {',
        '  margin: 0;',
        '}',
        '.label-markdown p + p {',
        '  margin-top: 0.3em;',
        '}',
    ]
    css_blocks.extend(_designer_preview_css())
    for index, element in enumerate(elements, start=1):
        selector = _element_selector(element, index)
        css_blocks.append(_element_css(element, unit, selector))
    return '\n\n'.join(css_blocks).strip() + '\n'


def render_label_markup(design, record=None):
    elements = design.get('elements', [])
    html_lines = ['<div class="label-sheet">']
    for index, element in enumerate(elements, start=1):
        selector = _element_selector(element, index)
        if element['type'] == 'line':
            html_lines.append(f'  <div class="label-element {selector}"></div>')
        elif element['type'] == 'barcode':
            text = escape(str(_barcode_display_text(element, record)))
            element = dict(element, unit=design.get('unit', 'mm'))
            image_src = _image(element, record)
            native_class = (
                ' native-text' if _barcode_name(element) in NATIVE_TEXT_BARCODES
                else '')
            if _barcode_name(element) in NATIVE_TEXT_BARCODES:
                html_lines.append(
                    f'  <div class="label-element {selector}">'
                    f'<div class="label-designer-placeholder barcode-placeholder{native_class}">'
                    f'<div class="barcode-placeholder-bars">'
                    f'<img class="barcode-placeholder-image" src="{image_src}"/></div>'
                    f'</div>'
                    f'</div>')
            else:
                html_lines.append(
                    f'  <div class="label-element {selector}">'
                    f'<div class="label-designer-placeholder barcode-placeholder">'
                    f'<div class="barcode-placeholder-bars">'
                    f'<img class="barcode-placeholder-image" src="{image_src}"/></div>'
                    f'<div class="barcode-placeholder-value">{text}</div>'
                    f'</div>'
                    f'</div>')
        elif element['type'] == 'qrcode':
            image_src = _svg_data_uri(_svg_value(element, record))
            html_lines.append(
                f'  <div class="label-element {selector}">'
                f'<img class="label-designer-qrcode-image" src="{image_src}"/></div>')
        elif element['type'] == 'image':
            source = escape(_image_source(element, record), quote=True)
            html_lines.append(
                f'  <div class="label-element {selector}">'
                f'<img class="label-designer-image" src="{source}"/></div>')
        else:
            text = render_markdown(str(_element_text(element, record)))
            html_lines.append(
                f'  <div class="label-element {selector}"><div class="label-markdown">{text}</div></div>')
    html_lines.append('</div>')
    return '\n'.join(html_lines).strip() + '\n'


def render_label_markup_template(design, record=None):
    elements = design.get('elements', [])
    html_lines = ['{% set o = record %}', '<div class="label-sheet">']
    for index, element in enumerate(elements, start=1):
        selector = _element_selector(element, index)
        if element['type'] == 'line':
            html_lines.append(f'  <div class="label-element {selector}"></div>')
        elif element['type'] == 'barcode':
            element = dict(element, unit=design.get('unit', 'mm'))
            image_src = escape(_image(element, record), quote=True)
            if _barcode_name(element) in NATIVE_TEXT_BARCODES:
                html_lines.append(
                    f'  <div class="label-element {selector}">'
                    f'<div class="label-designer-placeholder barcode-placeholder native-text">'
                    f'<div class="barcode-placeholder-bars">'
                    f'<img src="{image_src}" class="barcode-placeholder-image"/></div>'
                    f'</div>'
                    f'</div>')
            else:
                text = escape(str(_barcode_display_text(element, record)))
                html_lines.append(
                    f'  <div class="label-element {selector}">'
                    f'<div class="label-designer-placeholder barcode-placeholder">'
                    f'<div class="barcode-placeholder-bars">'
                    f'<img src="{image_src}" class="barcode-placeholder-image"/></div>'
                    f'<div class="barcode-placeholder-value">{text}</div>'
                    f'</div>'
                    f'</div>')
        elif element['type'] == 'qrcode':
            image_expr = _image(element, record)
            html_lines.append(
                f'  <div class="label-element {selector}">'
                f'<img src="{image_expr}" class="qrcode-image"/></div>')
        elif element['type'] == 'image':
            source = escape(_image_source(element, record), quote=True)
            html_lines.append(
                f'  <div class="label-element {selector}">'
                f'<img src="{source}" class="label-image"/></div>')
        else:
            text = render_markdown(str(_element_text(element, record)))
            html_lines.append(
                f'  <div class="label-element {selector}"><div class="label-markdown">{text}</div></div>')
    html_lines.append('</div>')
    return '\n'.join(html_lines).strip() + '\n'




def _to_mm(value, unit):
    value = float(value or 0)
    if unit == 'mm':
        return value
    if unit == 'cm':
        return value * 10
    if unit == 'in':
        return value * 25.4
    if unit == 'px':
        return value * 25.4 / 96
    return value


def _unit_to_pt(value, unit):
    return _to_mm(value, unit) * 72 / 25.4


def _px_to_pt(value):
    return float(value or 0) * 72 / 96


def _parse_color(value, default='#111111'):
    if value in (None, '', 'transparent'):
        return None
    if not ImageColor:
        return None
    try:
        return ImageColor.getrgb(value)
    except Exception:
        try:
            return ImageColor.getrgb(default)
        except Exception:  # pragma: no cover
            return (17, 17, 17)


def _show_border(element):
    show_border = element.get('show_border')
    if show_border is None:
        show_border = (
            float(element.get('border_width') or 0) > 0
            or (element.get('border_color') not in (None, '', 'transparent')))
    return show_border


def _barcode_png(element, record=None):
    if not python_barcode or not ImageWriter:
        return None
    try:
        generator = python_barcode.get(_barcode_name(element))
        output = io.BytesIO()
        generator(
            _barcode_render_value(element, record), writer=ImageWriter()).write(
                output, options={
                    'format': 'PNG',
                    'module_width': max(
                        float(element.get('barcode_module_width') or 0.2),
                        0.05),
                    'module_height': max(
                        float(element.get('barcode_module_height') or 15.0),
                        1.0),
                    'quiet_zone': max(
                        float(element.get('barcode_quiet_zone') or 1.0), 0.0),
                    'font_size': 0,
                    'text_distance': 0,
                    'background': 'white',
                    'foreground': element.get('color') or '#111111',
                }, text='')
        return output.getvalue()
    except Exception:
        return None


def _qrcode_png(element, record=None):
    if not pyqrcode:
        return None
    try:
        error_correction = getattr(
            pyqrcode,
            'ERROR_CORRECT_%s' % (str(
                    element.get('qr_error_correction') or 'M').upper()),
            pyqrcode.ERROR_CORRECT_M)
        qr_code = pyqrcode.QRCode(
            error_correction=error_correction,
            box_size=max(int(element.get('qr_box_size') or 6), 1),
            border=max(int(element.get('qr_border') or 1), 0))
        qr_code.add_data(_barcode_sample(element, record))
        foreground = _parse_color(element.get('color') or '#111111')
        background = _parse_color('#ffffff', default='#ffffff')
        image = qr_code.make_image(
            fill_color=foreground or (17, 17, 17),
            back_color=background or (255, 255, 255))
        output = io.BytesIO()
        image.save(output, format='PNG')
        return output.getvalue()
    except Exception:
        return None


def _write_temp_png(data):
    if not data:
        return None
    temp = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
    try:
        temp.write(data)
    finally:
        temp.close()
    return temp.name


def _draw_box(pdf, element, unit, x, y, width, height):
    fill = _parse_color(element.get('background_color'))
    border = _show_border(element)
    style = ''
    if fill:
        pdf.set_fill_color(*fill)
        style += 'F'
    if border:
        draw = _parse_color(element.get('border_color') or '#111111')
        if draw:
            pdf.set_draw_color(*draw)
        pdf.set_line_width(max(_to_mm(element.get('border_width') or 0, unit), 0.1))
        style += 'D'
    if style:
        pdf.rect(x, y, width, height, style)


def _draw_text_element(pdf, element, unit, record=None):
    x = _to_mm(element.get('x', 0), unit)
    y = _to_mm(element.get('y', 0), unit)
    width = _to_mm(element.get('width', 0), unit)
    height = _to_mm(element.get('height', 0), unit)
    padding_x = _to_mm(element.get('padding_x', 0), unit)
    padding_y = _to_mm(element.get('padding_y', 0), unit)
    border_width = _to_mm(
        element.get('border_width') or 0, unit) if _show_border(element) else 0
    _draw_box(pdf, element, unit, x, y, width, height)
    text = _pdf_text(_element_text(element, record))
    color = _parse_color(element.get('color') or '#111111')
    if color:
        pdf.set_text_color(*color)
    font_size = max(_to_mm(element.get('font_size', 3), unit) * 1.2, 1.5)
    line_height = max(font_size * 1.15, 1)
    text_width = max(width - (2 * border_width) - (2 * padding_x), 1)
    text_x = x + border_width + padding_x
    text_y = y + border_width + padding_y
    if element.get('vertical_align') in {'center', 'bottom'}:
        text_lines = text.splitlines() or ['']
        text_height = len(text_lines) * line_height
        available_height = max(
            height - (2 * border_width) - (2 * padding_y), line_height)
        if element.get('vertical_align') == 'center':
            text_y += max((available_height - text_height) / 2, 0)
        else:
            text_y += max(available_height - text_height, 0)
    pdf.set_xy(text_x, text_y)
    pdf.set_font('Helvetica', size=max(font_size * 72 / 25.4, 1))
    align = {
        'left': 'L',
        'center': 'C',
        'right': 'R',
    }.get(element.get('text_align') or 'left', 'L')
    pdf.multi_cell(
        text_width,
        line_height,
        text=text, align=align, markdown=True)


def _draw_line_element(pdf, element, unit):
    x = _to_mm(element.get('x', 0), unit)
    y = _to_mm(element.get('y', 0), unit)
    width = _to_mm(element.get('width', 0), unit)
    color = _parse_color(element.get('border_color') or '#111111')
    if color:
        pdf.set_draw_color(*color)
    pdf.set_line_width(max(_to_mm(element.get('border_width', 0.3), unit), 0.1))
    pdf.line(x, y, x + width, y)


def _draw_image_element(pdf, element, unit, image_bytes, reserve_text=0, text=None):
    x = _to_mm(element.get('x', 0), unit)
    y = _to_mm(element.get('y', 0), unit)
    width = _to_mm(element.get('width', 0), unit)
    height = _to_mm(element.get('height', 0), unit)
    _draw_box(pdf, element, unit, x, y, width, height)
    image_path = _write_temp_png(image_bytes)
    if image_path:
        image_height = max(height - reserve_text, 1)
        pdf.image(image_path, x=x + 0.5, y=y + 0.5, w=max(width - 1, 1), h=max(image_height - 1, 1))
    if text:
        color = _parse_color(element.get('color') or '#111111')
        if color:
            pdf.set_text_color(*color)
        pdf.set_font('Helvetica', size=max(_px_to_pt(element.get('barcode_font_size') or 8), 1))
        pdf.set_xy(x, y + height - reserve_text)
        pdf.cell(width, reserve_text, txt=text, align='C')
    return image_path


def render_label_pdf(design, record=None):
    return weasyprint.HTML(string=render_label_html(design, record)).write_pdf()


def _render_label_pdf_fpdf(design, record=None):
    if not FPDF:
        raise RuntimeError('fpdf not installed')
    unit = design.get('unit', 'mm')
    width_mm = max(_to_mm(design.get('width', 100), unit), 1)
    height_mm = max(_to_mm(design.get('height', 50), unit), 1)
    pdf = FPDF(unit='mm', format=(width_mm, height_mm))
    pdf.set_auto_page_break(False)
    pdf.set_margins(0, 0, 0)
    pdf.set_compression(False)
    pdf.add_page()
    background = _parse_color(design.get('background_color') or '#ffffff', '#ffffff')
    if background:
        pdf.set_fill_color(*background)
        pdf.rect(0, 0, width_mm, height_mm, 'F')

    temp_paths = []
    try:
        for element in design.get('elements', []):
            if element['type'] == 'line':
                _draw_line_element(pdf, element, unit)
            elif element['type'] == 'barcode':
                reserve_text = 0
                text = None
                if _barcode_name(element) not in NATIVE_TEXT_BARCODES:
                    reserve_text = max((
                        _px_to_pt(element.get('barcode_font_size') or 8) * 1.6
                        + _px_to_pt(element.get('barcode_text_distance') or 1.0)) * 25.4 / 72, 3)
                    text = _pdf_text(_element_text(element, record))
                image_path = _draw_image_element(
                    pdf, element, unit, _barcode_png(element, record),
                    reserve_text=reserve_text, text=text)
                if image_path:
                    temp_paths.append(image_path)
            elif element['type'] == 'qrcode':
                image_path = _draw_image_element(
                    pdf, element, unit, _qrcode_png(element, record))
                if image_path:
                    temp_paths.append(image_path)
            else:
                _draw_text_element(pdf, element, unit, record)
        data = pdf.output(dest='S')
        if isinstance(data, str):
            data = data.encode('latin-1')
        return data
    finally:
        for path in temp_paths:
            if path and os.path.exists(path):
                os.unlink(path)

def render_label_pdf_html(designs):
    pages = []
    for index, (design, record) in enumerate(designs):
        body = render_label_markup(design, record)
        if index < len(designs) - 1:
            body += '<div style="page-break-after: always;"></div>\n'
        pages.append(body)
    return '\n'.join(pages).strip() + '\n'
