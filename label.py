# This file is part of label_designer module for Tryton.
import json

from trytond.exceptions import UserError
from trytond.model import (
    DeactivableMixin, Model, ModelSQL, ModelView, Unique, fields,
    sequence_ordered,
    )
from trytond.report import Report
from trytond.pool import Pool
from trytond.pyson import Eval
from trytond.transaction import Transaction

from .generator import (
    DEFAULT_SAMPLE_BY_TYPE, designer_payload, designer_preview_payload,
    generate_label_assets, render_label_css, render_label_html,
    render_label_markup_template, render_label_pdf, render_value_template,
    )

SUPPORTED_BARCODES = {
    'ean13': 'EAN-13',
    'ean14': 'EAN-14',
    'gs1_128': 'GS1-128',
}
DEFAULT_BARCODE_NAME = 'gs1_128'
SUPPORTED_IMAGE_FITS = {'contain', 'cover', 'fill'}
SUPPORTED_ROTATIONS = {'none', '90', '180', '270'}


def _resolve_reference_record(value, model_name=None):
    if not value:
        return None
    if isinstance(value, Model):
        return value
    if hasattr(value, '__name__') and getattr(value, 'id', None):
        return value
    if isinstance(value, str) and ',' in value:
        model_name, record_id = value.split(',', 1)
        if model_name and record_id:
            try:
                return Pool().get(model_name)(int(record_id))
            except (KeyError, TypeError, ValueError):
                return None
    if isinstance(value, str) and model_name:
        try:
            records = Pool().get(model_name).search([
                    ('rec_name', '=', value),
                    ], limit=1)
        except (KeyError, TypeError, ValueError):
            return None
        if records:
            return records[0]
    return None


def _element_states(*types_):
    return {'invisible': ~Eval('type').in_(list(types_))}


VALUE_TEMPLATE_TYPES = ('text', 'barcode', 'qrcode', 'image')
DESIGN_DEPENDS = [
    'name', 'code', 'source_model', 'action_report', 'width', 'height', 'unit',
    'grid_size', 'background_color', 'preview_record', 'elements',
    ]


class LabelExpression(DeactivableMixin, sequence_ordered(), ModelSQL, ModelView):
    'Label Expression'
    __name__ = 'label.expression'

    name = fields.Char('Name', required=True)
    source_model = fields.Many2One('ir.model', 'Source Model', required=True)
    expression = fields.Text('Expression', required=True)
    aliases = fields.Text('Aliases',
        help='Equivalent expressions recognized by the designer, one per line.')

    @classmethod
    def __setup__(cls):
        super().__setup__()
        table = cls.__table__()
        cls._sql_constraints += [
            ('name_model_unique', Unique(table, table.source_model, table.name),
                'label_designer.msg_expression_name_model_unique'),
            ]


class LabelTemplate(ModelSQL, ModelView):
    'Label Template'
    __name__ = 'label.template'

    name = fields.Char('Name', required=True)
    code = fields.Char('Code', required=True)
    source_model = fields.Many2One('ir.model', 'Source Model', required=True)
    action_report = fields.Many2One('ir.action.report', 'Report')
    width = fields.Float('Width', required=True)
    height = fields.Float('Height', required=True)
    unit = fields.Selection([
            ('mm', 'mm'),
            ('px', 'px'),
            ('cm', 'cm'),
            ('in', 'in'),
            ], 'Unit', required=True)
    grid_size = fields.Float('Grid Size', required=True)
    background_color = fields.Char('Background Color')
    copies = fields.Integer('Copies',
        help='Number of identical copies to print per label unit')
    notes = fields.Text('Notes')
    preview_record = fields.Reference('Preview Record',
        selection='get_preview_record')
    elements = fields.One2Many('label.template.element', 'template',
        'Elements')
    designer_data = fields.Function(fields.Text('Designer Data',
            depends=DESIGN_DEPENDS),
        'get_designer_data', setter='set_designer_data')
    designer_schema = fields.Function(fields.Text('Designer Schema',
            depends=DESIGN_DEPENDS),
        'get_designer_schema')
    generated_python = fields.Function(fields.Text('Generated Python',
            depends=DESIGN_DEPENDS),
        'get_generated_python')
    generated_css = fields.Function(fields.Text('Generated CSS',
            depends=DESIGN_DEPENDS),
        'get_generated_css')
    generated_html = fields.Function(fields.Text('Generated HTML',
            depends=DESIGN_DEPENDS),
        'get_generated_html')
    preview = fields.Function(fields.Binary('Preview',
            filename='preview_filename', depends=DESIGN_DEPENDS),
        'get_preview')
    preview_filename = fields.Function(fields.Char('Preview Filename'),
        'get_preview_filename')

    @classmethod
    def __setup__(cls):
        super().__setup__()
        cls._buttons.update({
                'print_pdf': {},
                })

    @staticmethod
    def default_width():
        return 100

    @staticmethod
    def default_height():
        return 50

    @staticmethod
    def default_unit():
        return 'mm'

    @staticmethod
    def default_grid_size():
        return 2

    @staticmethod
    def default_background_color():
        return '#ffffff'

    @staticmethod
    def default_copies():
        return 1


    @staticmethod
    def _label_action_report(model):
        ActionReport = Pool().get('ir.action.report')
        reports = ActionReport.search([
                ('model', '=', model),
                ('report_name', '=', 'label.template.pdf'),
                ], limit=1)
        if reports:
            return reports[0]

    def get_rec_name(self, name):
        return f'{self.code} - {self.name}'

    def get_preview_filename(self, name):
        return f'{self.code or "label"}.html'

    @fields.depends('source_model')
    def get_preview_record(self):
        if not self.source_model:
            return [(None, '')]
        return [(None, ''), (self.source_model.name, self.source_model.string)]

    @fields.depends('source_model', 'preview_record', 'action_report', 'elements')
    def on_change_source_model(self):
        if (self.preview_record and self.source_model
                and self.preview_record.__name__ != self.source_model.name):
            self.preview_record = None
        if (self.action_report and self.source_model
                and self.action_report.model != self.source_model.name):
            self.action_report = None
        if self.source_model and not self.action_report:
            self.action_report = self._label_action_report(
                self.source_model.name)

    @fields.depends('preview_record', 'elements')
    def on_change_preview_record(self):
        for element in self.elements or []:
            element.apply_preview_sample_value()

    @fields.depends(*DESIGN_DEPENDS)
    def get_preview(self, name):
        record = _resolve_reference_record(
            self.preview_record,
            self.source_model.name if self.source_model else None)
        return render_label_html(self._design_payload(), record).encode('utf-8')

    @fields.depends(*DESIGN_DEPENDS)
    def get_designer_data(self, name):
        record = _resolve_reference_record(
            self.preview_record,
            self.source_model.name if self.source_model else None)
        design = self._design_payload()
        if record:
            for data in design['available_data']:
                data['preview_value'] = render_value_template(
                    data['expression'], record)
        return designer_preview_payload(design, record)

    @fields.depends(*DESIGN_DEPENDS)
    def get_designer_schema(self, name):
        return designer_payload(self._design_payload())

    @fields.depends(*DESIGN_DEPENDS)
    def get_generated_python(self, name):
        return self._generated_assets()['python']

    @fields.depends(*DESIGN_DEPENDS)
    def get_generated_css(self, name):
        return self._generated_assets()['css']

    @fields.depends(*DESIGN_DEPENDS)
    def get_generated_html(self, name):
        return self._generated_assets()['html']

    def _generated_assets(self):
        return generate_label_assets(self._design_payload())

    def _design_payload(self):
        return {
            'available_data': self.get_label_data_catalog(),
            'name': self.name,
            'code': self.code,
            'source_model': (
                self.source_model.name if self.source_model else None),
            'source_model_id': (
                self.source_model.id if self.source_model else None),
            'action_report': (
                self.action_report.report_name if self.action_report else None),
            'action_report_id': (
                self.action_report.id if self.action_report else None),
            'width': self.width,
            'height': self.height,
            'unit': self.unit,
            'grid_size': self.grid_size,
            'background_color': self.background_color,
            'copies': getattr(self, 'copies', None) or 1,
            'preview_record': (
                str(self.preview_record) if self.preview_record else None),
            'elements': [element.as_payload() for element in self.elements],
        }

    def get_label_data_catalog(self):
        """Named expressions offered by the designer's data picker."""
        if not self.source_model:
            return []
        Expression = Pool().get('label.expression')
        return [{
                'label': expression.name,
                'expression': expression.expression,
                'aliases': [alias.strip()
                    for alias in (expression.aliases or '').splitlines()
                    if alias.strip()],
                } for expression in Expression.search([
                    ('source_model', '=', self.source_model.id),
                    ('active', '=', True),
                    ])]

    @classmethod
    @ModelView.button_action('label_designer.report_label_template_pdf')
    def print_pdf(cls, templates):
        pass

    @classmethod
    def set_designer_data(cls, templates, name, value):
        if not value:
            return
        if isinstance(value, str):
            payload = json.loads(value)
        else:
            payload = value
        for template in templates:
            cls.write([template], template._designer_write_values(payload))

    def _designer_write_values(self, payload):
        element_values = []
        preview_record = _resolve_reference_record(
            self.preview_record,
            self.source_model.name if self.source_model else None)
        for element in payload.get('elements', []):
            element_type = element.get('type') or 'text'
            show_border = element.get('show_border')
            if show_border is None:
                show_border = (
                    float(element.get('border_width') or 0) > 0
                    or (element.get('border_color') not in (None, '', 'transparent')))
            values = {
                'name': element.get('name') or 'Element',
                'type': element_type,
                'value_template': element.get('value_template'),
                'sample_value': element.get('sample_value'),
                'image_source': element.get('image_source'),
                'image_fit': (
                    element.get('image_fit')
                    if element.get('image_fit') in SUPPORTED_IMAGE_FITS
                    else 'contain'),
                'x': float(element.get('x') or 0),
                'y': float(element.get('y') or 0),
                'width': float(element.get('width') or 20),
                'height': float(element.get('height') or 8),
                'font_size': float(element.get('font_size') or 3),
                'text_align': element.get('text_align') or 'left',
                'vertical_align': element.get('vertical_align') or 'top',
                'rotation': (
                    element.get('rotation')
                    if element.get('rotation') in SUPPORTED_ROTATIONS
                    else 'none'),
                'color': element.get('color') or '#111111',
                'background_color': (
                    element.get('background_color') or 'transparent'),
                'padding_x': float(element.get('padding_x') or 0),
                'padding_y': float(element.get('padding_y') or 0),
                'show_border': bool(show_border),
                'border_color': element.get('border_color') or 'transparent',
                'border_width': float(element.get('border_width') or 0),
                'border_radius': float(element.get('border_radius') or 0),
                'css_class': element.get('css_class'),
                'sequence': int(element.get('sequence') or len(element_values) + 1),
                'barcode_name': (
                    element.get('barcode_name')
                    if element.get('barcode_name') in SUPPORTED_BARCODES
                    else DEFAULT_BARCODE_NAME),
                'barcode_module_width': float(
                    element.get('barcode_module_width') or 0.2),
                'barcode_module_height': float(
                    element.get('barcode_module_height') or 15.0),
                'barcode_quiet_zone': float(
                    element.get('barcode_quiet_zone') or 1.0),
                'barcode_font_size': float(
                    element.get('barcode_font_size') or 8.0),
                'barcode_text_distance': float(
                    element.get('barcode_text_distance') or 1.0),
                'qr_error_correction': element.get('qr_error_correction') or 'M',
                'qr_box_size': int(element.get('qr_box_size') or 6),
                'qr_border': int(element.get('qr_border') or 1),
                }
            if (element_type != 'line'
                    and preview_record
                    and values['value_template']):
                values['sample_value'] = render_value_template(
                    values['value_template'], preview_record,
                    fallback=values['sample_value'] or '')
            element_values.append(values)
        element_commands = []
        existing_elements = sorted(
            self.elements,
            key=lambda e: (
                e.sequence is None,
                e.sequence if e.sequence is not None else 0,
                e.id or 0,
            ))
        for existing, values in zip(existing_elements, element_values):
            element_commands.append(('write', [existing.id], values))
        if len(existing_elements) > len(element_values):
            element_commands.append((
                    'delete',
                    [e.id for e in existing_elements[len(element_values):]]))
        elif len(element_values) > len(existing_elements):
            element_commands.append((
                    'create',
                    element_values[len(existing_elements):]))
        return {
            'width': float(payload.get('width') or self.width or 100),
            'height': float(payload.get('height') or self.height or 50),
            'unit': payload.get('unit') or self.unit or 'mm',
            'grid_size': float(payload.get('grid_size') or self.grid_size or 2),
            'background_color': (
                payload.get('background_color')
                or self.background_color or '#ffffff'),
            'elements': element_commands,
            }


class LabelTemplateElement(sequence_ordered(), ModelSQL, ModelView):
    'Label Template Element'
    __name__ = 'label.template.element'

    template = fields.Many2One('label.template', 'Template', required=True,
        ondelete='CASCADE')
    name = fields.Char('Name', required=True)
    type = fields.Selection([
            ('text', 'Text'),
            ('line', 'Line'),
            ('barcode', 'Barcode'),
            ('qrcode', 'QR Code'),
            ('image', 'Image'),
            ], 'Type', required=True)
    value_template = fields.Text('Display Value',
        states=_element_states(*VALUE_TEMPLATE_TYPES),
        help='Example: {o.production.render.number}')
    sample_value = fields.Text('Sample Value',
        states=_element_states('text', 'barcode', 'qrcode'))
    image_source = fields.Text('Image Source',
        states=_element_states('image'),
        help='URL, data URI or expression. Example: '
        '{o.product.label_logo | image}')
    image_fit = fields.Selection([
            ('contain', 'Contain'),
            ('cover', 'Cover'),
            ('fill', 'Fill'),
            ], 'Image Fit', states=_element_states('image'))
    x = fields.Float('X', required=True)
    y = fields.Float('Y', required=True)
    width = fields.Float('Width', required=True)
    height = fields.Float('Height', required=True)
    font_size = fields.Float('Font Size',
        states=_element_states('text'))
    text_align = fields.Selection([
            ('left', 'Left'),
            ('center', 'Center'),
            ('right', 'Right'),
            ], 'Text Align', states=_element_states('text'))
    vertical_align = fields.Selection([
            ('top', 'Top'),
            ('center', 'Center'),
            ('bottom', 'Bottom'),
            ], 'Vertical Align', states=_element_states('text'))
    rotation = fields.Selection([
            ('none', 'None'),
            ('90', '90°'),
            ('180', '180°'),
            ('270', '270°'),
            ], 'Rotation', states=_element_states('text', 'barcode'))
    color = fields.Char('Text Color',
        states=_element_states('text'))
    background_color = fields.Char('Fill Color',
        states=_element_states('text'))
    padding_x = fields.Float('Padding Horizontal',
        states=_element_states('text'))
    padding_y = fields.Float('Padding Vertical',
        states=_element_states('text'))
    show_border = fields.Boolean('Show Border',
        states=_element_states('text'))
    border_color = fields.Char('Border Color')
    border_width = fields.Float('Border Width')
    border_radius = fields.Float('Border Radius',
        states=_element_states('text'))
    css_class = fields.Char('CSS Class')
    barcode_name = fields.Selection([
            ('ean13', 'EAN-13'),
            ('ean14', 'EAN-14'),
            ('gs1_128', 'GS1-128'),
            ], 'Barcode Type', states=_element_states('barcode'))
    barcode_module_width = fields.Float('Barcode Module Width',
        states=_element_states('barcode'))
    barcode_module_height = fields.Float('Barcode Height',
        states=_element_states('barcode'))
    barcode_quiet_zone = fields.Float('Barcode Quiet Zone',
        states=_element_states('barcode'))
    barcode_font_size = fields.Float('Barcode Font Size',
        states=_element_states('barcode'))
    barcode_text_distance = fields.Float('Barcode Text Distance',
        states=_element_states('barcode'))
    qr_error_correction = fields.Selection([
            ('L', 'L'),
            ('M', 'M'),
            ('Q', 'Q'),
            ('H', 'H'),
            ], 'QR Error Correction', states=_element_states('qrcode'))
    qr_box_size = fields.Integer('QR Box Size',
        states=_element_states('qrcode'))
    qr_border = fields.Integer('QR Border',
        states=_element_states('qrcode'))

    @fields.depends('type', 'value_template', 'sample_value', 'template',
        '_parent_template.preview_record')
    def apply_preview_sample_value(self):
        record = None
        template = getattr(self, 'template', None)
        if template:
            source_model = getattr(template, 'source_model', None)
            record = _resolve_reference_record(
                getattr(template, 'preview_record', None),
                source_model.name if source_model else None)
        if not record:
            return
        if self.type == 'line':
            return
        fallback = self.sample_value or DEFAULT_SAMPLE_BY_TYPE.get(self.type, '')
        value = render_value_template(self.value_template, record, fallback=fallback)
        if value:
            self.sample_value = value

    @fields.depends('type', 'value_template', 'sample_value', 'template',
        '_parent_template.preview_record')
    def on_change_value_template(self):
        self.apply_preview_sample_value()

    @fields.depends('type', 'value_template', 'sample_value', 'template',
        '_parent_template.preview_record')
    def on_change_type(self):
        self.apply_preview_sample_value()

    @staticmethod
    def default_type():
        return 'text'

    @staticmethod
    def default_width():
        return 20

    @staticmethod
    def default_height():
        return 8

    @staticmethod
    def default_font_size():
        return 3

    @staticmethod
    def default_text_align():
        return 'left'

    @staticmethod
    def default_vertical_align():
        return 'top'

    @staticmethod
    def default_rotation():
        return 'none'

    @staticmethod
    def default_color():
        return '#111111'

    @staticmethod
    def default_background_color():
        return 'transparent'

    @staticmethod
    def default_padding_x():
        return 0

    @staticmethod
    def default_padding_y():
        return 0

    @staticmethod
    def default_border_color():
        return 'transparent'

    @staticmethod
    def default_show_border():
        return False

    @staticmethod
    def default_border_width():
        return 0

    @staticmethod
    def default_border_radius():
        return 0

    @staticmethod
    def default_barcode_name():
        return DEFAULT_BARCODE_NAME

    @staticmethod
    def default_barcode_module_width():
        return 0.2

    @staticmethod
    def default_barcode_module_height():
        return 15

    @staticmethod
    def default_barcode_quiet_zone():
        return 1

    @staticmethod
    def default_barcode_font_size():
        return 8

    @staticmethod
    def default_barcode_text_distance():
        return 1

    @staticmethod
    def default_qr_error_correction():
        return 'M'

    @staticmethod
    def default_qr_box_size():
        return 6

    @staticmethod
    def default_qr_border():
        return 1

    @staticmethod
    def default_image_fit():
        return 'contain'

    def as_payload(self):
        return {
            'name': self.name,
            'type': self.type,
            'value_template': self.value_template,
            'sample_value': self.sample_value,
            'image_source': self.image_source,
            'image_fit': self.image_fit,
            'x': self.x,
            'y': self.y,
            'width': self.width,
            'height': self.height,
            'font_size': self.font_size,
            'text_align': self.text_align,
            'vertical_align': self.vertical_align,
            'rotation': (
                self.rotation
                if self.rotation in SUPPORTED_ROTATIONS
                else 'none'),
            'color': self.color,
            'background_color': self.background_color,
            'padding_x': self.padding_x,
            'padding_y': self.padding_y,
            'show_border': self.show_border,
            'border_color': self.border_color,
            'border_width': self.border_width,
            'border_radius': self.border_radius,
            'css_class': self.css_class,
            'barcode_name': (
                self.barcode_name
                if self.barcode_name in SUPPORTED_BARCODES
                else DEFAULT_BARCODE_NAME),
            'barcode_module_width': self.barcode_module_width,
            'barcode_module_height': self.barcode_module_height,
            'barcode_quiet_zone': self.barcode_quiet_zone,
            'barcode_font_size': self.barcode_font_size,
            'barcode_text_distance': self.barcode_text_distance,
            'qr_error_correction': self.qr_error_correction,
            'qr_box_size': self.qr_box_size,
            'qr_border': self.qr_border,
            'sequence': self.sequence,
        }


class LabelTemplatePDFReport(Report):
    __name__ = 'label.template.pdf'
    side_margin = 0
    extra_vertical_margin = 0

    @classmethod
    def execute(cls, ids, data):
        pool = Pool()
        Template = pool.get('label.template')

        data = dict(data or {})
        if data.get('label_template_id'):
            return super().execute(ids, data)

        templates = Template.browse(ids)
        if not templates:
            raise UserError('Missing label template.')
        if len(templates) > 1:
            raise UserError('Print one label template at a time.')

        template = templates[0]
        if not template.action_report:
            raise UserError(
                f'Missing Report on template "{template.rec_name}".')
        if not template.preview_record or not isinstance(template.preview_record, Model):
            raise UserError(
                f'Missing Preview Record on template "{template.rec_name}".')

        data.update({
                'action_id': template.action_report.id,
                'model': template.preview_record.__name__,
                'id': template.preview_record.id,
                'label_template_id': template.id,
                })
        with Transaction().set_context(label_template_id=template.id):
            return super().execute([template.preview_record.id], data)

    @classmethod
    def get_context(cls, records, header, data):
        pool = Pool()
        Template = pool.get('label.template')
        context = super().get_context(records, header, data)
        template = data.get('label_template')
        template_id = data.get('label_template_id')
        if template is None and template_id:
            template = Template(template_id)
        if template is None:
            return context
        if not template.action_report:
            raise UserError(
                f'Missing Report on template "{template.rec_name}".')
        if not records:
            raise UserError(
                f'Missing Preview Record on template "{template.rec_name}".')
        record = records[0]
        if len(records) > 1:
            raise UserError('Print one label template at a time.')
        if (template.preview_record and isinstance(template.preview_record, Model)
                and getattr(record, 'id', None) != template.preview_record.id):
            raise UserError(
                f'Preview Record mismatch on template "{template.rec_name}".')
        payload = template._design_payload()
        context['action_report'] = template.action_report
        context['label_template'] = template
        context['label_design'] = payload
        context['label_width'] = template.width
        context['label_height'] = template.height
        context['label_unit'] = template.unit
        context['label_css'] = render_label_css(payload)
        context['label_html'] = render_label_markup_template(payload, record)
        return context

    @classmethod
    def render(cls, report, report_context):
        return render_label_pdf(
            report_context.get('label_design') or {},
            report_context.get('record'))

    @classmethod
    def convert(cls, report, data):
        return 'pdf', data
