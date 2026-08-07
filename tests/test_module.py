# This file is part of label_designer module for Tryton.
import datetime
from io import BytesIO
import json
from types import SimpleNamespace

from pypdf import PdfReader

from trytond.pool import Pool
from trytond.tests.test_tryton import ModuleTestCase, with_transaction
from trytond.transaction import Transaction

from trytond.modules.label_designer.generator import (
    DEFAULT_SAMPLE_BY_TYPE, _gs1_human_value,
    designer_preview_payload, generate_label_assets, render_label_css,
    render_label_markup,
    render_label_markup_template, render_label_pdf, render_label_html,
    render_value_template)


class LabelDesignerTestCase(ModuleTestCase):
    'Test Label Designer module'
    module = 'label_designer'

    def _pdf_text(self, pdf):
        return '\n'.join(
            page.extract_text() or ''
            for page in PdfReader(BytesIO(pdf)).pages)

    def test_default_sample_values_are_empty(self):
        self.assertEqual(DEFAULT_SAMPLE_BY_TYPE['text'], '')
        self.assertEqual(DEFAULT_SAMPLE_BY_TYPE['barcode'], '')
        self.assertEqual(DEFAULT_SAMPLE_BY_TYPE['qrcode'], '')

    @with_transaction()
    def test_source_model_accepts_any_model(self):
        pool = Pool()
        Template = pool.get('label.template')

        self.assertEqual(Template.source_model.domain, [])

    def test_generate_assets(self):
        design = {
            'name': 'Shipping label',
            'code': 'SHIP',
            'source_model': 'production',
            'width': 100,
            'height': 50,
            'unit': 'mm',
            'background_color': '#ffffff',
                'elements': [{
                    'name': 'Title',
                    'type': 'text',
                    'sample_value': 'Expedició',
                    'x': 5,
                    'y': 4,
                    'width': 50,
                    'height': 8,
                    'font_size': 4,
                    'text_align': 'left',
                    'color': '#000000',
                    'background_color': 'transparent',
                    'border_color': 'transparent',
                    'border_width': 0,
                    'border_radius': 0,
                    'css_class': 'title',
                    }, {
                    'name': 'Customer',
                    'type': 'text',
                    'value_template': '{o.party.render.name}',
                    'sample_value': 'Client de prova',
                    'x': 5,
                    'y': 16,
                    'width': 70,
                    'height': 8,
                    'font_size': 3.5,
                    'text_align': 'left',
                    'color': '#111111',
                    'background_color': 'transparent',
                    'border_color': 'transparent',
                    'border_width': 0,
                    'border_radius': 0,
                    'css_class': 'customer',
                    }],
            }

        assets = generate_label_assets(design)

        self.assertIn('def build_label(record=None):', assets['python'])
        self.assertIn('render_value_template', assets['python'])
        self.assertIn('trytond.modules.label_designer.generator', assets['python'])
        self.assertIn('.label-sheet {', assets['css'])
        self.assertIn('width: 100mm;', assets['css'])
        self.assertIn('Client de prova', assets['html'])

    def test_generate_gs1_128_assets(self):
        assets = generate_label_assets({
                'source_model': 'production',
                'width': 100,
                'height': 50,
                'unit': 'mm',
                'elements': [{
                        'name': 'Box Code',
                        'type': 'barcode',
                        'expression': 'product.code',
                        'sample_value': '(01)12345678901231(10)ABC123',
                        'x': 2,
                        'y': 2,
                        'width': 50,
                        'height': 16,
                        'color': '#000000',
                        'barcode_name': 'gs1_128',
                        'barcode_module_width': 0.3,
                        'barcode_module_height': 10,
                        'barcode_quiet_zone': 1,
                        'barcode_font_size': 8,
                    }, {
                        'name': 'QR',
                        'type': 'qrcode',
                        'expression': 'shipment.number',
                        'sample_value': 'OUT/2026/001',
                        'x': 60,
                        'y': 2,
                        'width': 20,
                        'height': 20,
                        'qr_error_correction': 'M',
                        'qr_box_size': 5,
                        'qr_border': 1,
                    }],
                })

        self.assertIn('render_barcode_image', assets['python'])
        self.assertIn("render_barcode_image('gs1_128'", assets['python'])
        self.assertIn('render_qrcode_svg', assets['python'])
        self.assertIn('.barcode-placeholder-image {', assets['css'])

    def test_generate_ean13_assets(self):
        assets = generate_label_assets({
                'source_model': 'production',
                'width': 100,
                'height': 50,
                'unit': 'mm',
                'elements': [{
                        'name': 'EAN',
                        'type': 'barcode',
                        'value_template': '{o.render.number}',
                        'sample_value': '1234567890128',
                        'x': 2,
                        'y': 2,
                        'width': 50,
                        'height': 16,
                        'color': '#000000',
                        'barcode_name': 'ean13',
                        'barcode_module_width': 0.3,
                        'barcode_module_height': 10,
                        'barcode_quiet_zone': 1,
                        'barcode_font_size': 8,
                    }],
                })

        self.assertIn("render_barcode_image('ean13'", assets['python'])

    def test_generate_ean14_assets(self):
        assets = generate_label_assets({
                'source_model': 'production',
                'width': 100,
                'height': 50,
                'unit': 'mm',
                'elements': [{
                        'name': 'EAN14',
                        'type': 'barcode',
                        'sample_value': '12345678901231',
                        'x': 2,
                        'y': 2,
                        'width': 50,
                        'height': 16,
                        'color': '#000000',
                        'barcode_name': 'ean14',
                        'barcode_module_width': 0.3,
                        'barcode_module_height': 10,
                        'barcode_quiet_zone': 1,
                        'barcode_font_size': 8,
                    }],
                })

        self.assertIn("render_barcode_image('ean14'", assets['python'])

    @with_transaction()
    def test_render_label_html_preview_record(self):
        pool = Pool()
        User = pool.get('res.user')
        user = User(Transaction().user)

        html = render_label_html({
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'elements': [{
                        'name': 'User Name',
                        'type': 'text',
                        'value_template': '{o.render.name}',
                        'sample_value': 'Sample user',
                        'x': 2,
                        'y': 2,
                        'width': 30,
                        'height': 6,
                    }, {
                        'name': 'User Login',
                        'type': 'text',
                        'value_template': '{o.render.login}',
                        'sample_value': 'sample.login',
                        'x': 2,
                        'y': 10,
                        'width': 30,
                        'height': 6,
                    }],
                }, user)

        self.assertIn(user.name, html)
        self.assertIn(user.login, html)

    def test_render_label_pdf_markup_fragment(self):
        html = render_label_markup({
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'elements': [{
                        'name': 'Number',
                        'type': 'text',
                        'sample_value': 'MO/2026/0042',
                        'x': 2,
                        'y': 2,
                        'width': 30,
                        'height': 6,
                    }],
                })

        self.assertNotIn('<!DOCTYPE html>', html)
        self.assertIn('label-sheet', html)
        self.assertIn('MO/2026/0042', html)

    def test_render_label_css_fragment(self):
        css = render_label_css({
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'elements': [],
                })

        self.assertIn('.label-sheet {', css)
        self.assertIn('width: 80mm;', css)
        self.assertIn('height: 40mm;', css)

    def test_render_label_css_barcode_layout(self):
        css = render_label_css({
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'elements': [{
                        'name': 'Barcode',
                        'type': 'barcode',
                        'x': 2,
                        'y': 2,
                        'width': 40,
                        'height': 12,
                        'barcode_font_size': 8,
                    }],
                })

        self.assertIn('position: absolute;', css)
        self.assertIn('.barcode-placeholder {', css)
        self.assertIn('.barcode-placeholder-bars {', css)
        self.assertIn('.barcode-placeholder-value {', css)
        self.assertIn('font-size: 8mm;', css)
        self.assertIn('line-height: 8.8mm;', css)

    def test_render_label_css_rotation_layout(self):
        css = render_label_css({
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'elements': [{
                        'name': 'Rotated Text',
                        'type': 'text',
                        'sample_value': 'LOT',
                        'x': 2,
                        'y': 2,
                        'width': 18,
                        'height': 8,
                        'rotation': '180',
                    }, {
                        'name': 'Rotated Barcode',
                        'type': 'barcode',
                        'sample_value': '(01)12345678901231',
                        'x': 24,
                        'y': 2,
                        'width': 20,
                        'height': 10,
                        'rotation': '270',
                        'barcode_name': 'gs1_128',
                    }],
                })

        self.assertIn('rotate(180deg);', css)
        self.assertIn('rotate(90deg);', css)
        self.assertIn('width: 10mm;', css)
        self.assertIn('height: 20mm;', css)

    def test_gs1_human_value_adds_ai_parentheses(self):
        self.assertEqual(
            _gs1_human_value('01184370081719961526081010251110'),
            '(01)18437008171996(15)260810(10)251110')
        self.assertEqual(
            _gs1_human_value('(01)18437008171996(15)260630(10)270220(37)24'),
            '(01)18437008171996(15)260630(10)270220(37)24')

    def test_render_label_markup_barcode_uses_data_uri_img(self):
        html = render_label_markup({
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'elements': [{
                        'name': 'Barcode',
                        'type': 'barcode',
                        'sample_value': 'MO20260001',
                        'x': 2,
                        'y': 2,
                        'width': 40,
                        'height': 12,
                        'barcode_name': 'gs1_128',
                    }],
                })

        self.assertIn('class="barcode-placeholder-image"', html)
        self.assertIn('<img class="barcode-placeholder-image"', html)
        self.assertIn('data:image/', html)

    def test_render_label_markup_template_uses_html_report_barcode(self):
        html = render_label_markup_template({
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'elements': [{
                        'name': 'Barcode',
                        'type': 'barcode',
                        'sample_value': '(01)12345678901231(10)ABC123',
                        'x': 2,
                        'y': 2,
                        'width': 40,
                        'height': 12,
                        'barcode_name': 'gs1_128',
                }],
                })

        self.assertIn('class="barcode-placeholder-image"', html)
        self.assertIn('class="barcode-placeholder-value"', html)
        self.assertIn('(01)12345678901231(10)ABC123', html)

    def test_render_label_markup_template_wraps_rotated_elements(self):
        html = render_label_markup_template({
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'elements': [{
                        'name': 'Barcode',
                        'type': 'barcode',
                        'sample_value': '(01)12345678901231(10)ABC123',
                        'x': 2,
                        'y': 2,
                        'width': 40,
                        'height': 12,
                        'barcode_name': 'gs1_128',
                        'rotation': '90',
                }, {
                        'name': 'Text',
                        'type': 'text',
                        'sample_value': 'Hello',
                        'x': 2,
                        'y': 18,
                        'width': 30,
                        'height': 8,
                        'rotation': '270',
                }],
                })

        self.assertIn('class="label-rotatable"', html)
        self.assertIn('barcode-placeholder-value', html)
        self.assertIn('label-markdown', html)

    def test_render_label_markup_template_uses_inline_qrcode_image(self):
        html = render_label_markup_template({
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'elements': [{
                        'name': 'QR',
                        'type': 'qrcode',
                        'sample_value': 'https://example.com',
                        'x': 2,
                        'y': 2,
                        'width': 20,
                        'height': 20,
                    }],
                })

        self.assertIn('class="qrcode-image"', html)
        self.assertRegex(html, r'<img src="[^"]*" class="qrcode-image"/>')

    def test_render_label_markup_ean_normalizes_non_digits(self):
        html = render_label_markup({
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'elements': [{
                        'name': 'Barcode',
                        'type': 'barcode',
                        'sample_value': 'EAN: 1234-5678-9012-8',
                        'x': 2,
                        'y': 2,
                        'width': 40,
                        'height': 12,
                        'barcode_name': 'ean13',
                    }, {
                        'name': 'Barcode14',
                        'type': 'barcode',
                        'sample_value': '(01) 12345678901231',
                        'x': 2,
                        'y': 16,
                        'width': 40,
                        'height': 12,
                        'barcode_name': 'ean14',
                    }],
                })

        self.assertIn('data:image/png;base64,', html)
        self.assertNotIn('src=""', html)

    def test_render_label_markup_invalid_ean_does_not_crash(self):
        html = render_label_markup({
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'elements': [{
                        'name': 'Barcode',
                        'type': 'barcode',
                        'sample_value': 'MO20260001',
                        'x': 2,
                        'y': 2,
                        'width': 40,
                        'height': 12,
                        'barcode_name': 'ean13',
                    }],
                })

        self.assertIn('src=""', html)
        self.assertNotIn('Traceback', html)

    def test_designer_preview_payload_includes_barcode_image(self):
        payload = designer_preview_payload({
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'elements': [{
                        'name': 'Barcode',
                        'type': 'barcode',
                        'sample_value': '(01)12345678901231(10)ABC123',
                        'x': 2,
                        'y': 2,
                        'width': 40,
                        'height': 12,
                        'barcode_name': 'gs1_128',
                    }],
                })

        data = json.loads(payload)
        self.assertIn('preview_image', data['elements'][0])
        self.assertIn('data:image/', data['elements'][0]['preview_image'])
        self.assertEqual(
            data['elements'][0]['preview_value'],
            '(01)12345678901231(10)ABC123')

    def test_designer_preview_payload_includes_image_source(self):
        payload = designer_preview_payload({
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'elements': [{
                        'name': 'Logo',
                        'type': 'image',
                        'image_source': 'https://example.com/logo.png',
                        'image_fit': 'contain',
                        'x': 2,
                        'y': 2,
                        'width': 20,
                        'height': 20,
                    }],
                })

        data = json.loads(payload)
        self.assertEqual(
            data['elements'][0]['preview_image_source'],
            'https://example.com/logo.png')

    @with_transaction()
    def test_render_label_html_value_template(self):
        pool = Pool()
        User = pool.get('res.user')
        user = User(Transaction().user)

        html = render_label_html({
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'elements': [{
                        'name': 'User Name',
                        'type': 'text',
                        'sample_value': 'Fallback',
                        'value_template': 'Usuari {o.render.name}',
                        'x': 2,
                        'y': 2,
                        'width': 40,
                        'height': 6,
                    }],
                }, user)

        self.assertIn(f'Usuari {user.name}', html)

    @with_transaction()
    def test_on_change_preview_record_updates_sample_value(self):
        pool = Pool()
        Model = pool.get('ir.model')
        Template = pool.get('label.template')
        Element = pool.get('label.template.element')
        User = pool.get('res.user')

        user_model, = Model.search([('name', '=', 'res.user')], limit=1)
        user = User(Transaction().user)
        element = Element(type='text', value_template='Usuari {o.render.name}')
        template = Template(source_model=user_model, elements=[element])

        template.preview_record = user
        template.on_change_preview_record()

        self.assertEqual(template.elements[0].sample_value, f'Usuari {user.name}')

    @with_transaction()
    def test_on_change_value_template_uses_preview_record(self):
        pool = Pool()
        Model = pool.get('ir.model')
        Template = pool.get('label.template')
        Element = pool.get('label.template.element')
        User = pool.get('res.user')

        user_model, = Model.search([('name', '=', 'res.user')], limit=1)
        user = User(Transaction().user)
        template = Template(source_model=user_model, preview_record=user)
        element = Element(template=template, type='text',
            value_template='Login {o.render.login}')

        element.on_change_value_template()

        self.assertEqual(element.sample_value, f'Login {user.login}')

    @with_transaction()
    def test_sample_value_accepts_newlines(self):
        pool = Pool()
        Model = pool.get('ir.model')
        Template = pool.get('label.template')
        Element = pool.get('label.template.element')

        user_model, = Model.search([('name', '=', 'res.user')], limit=1)
        template, = Template.create([{
                    'name': 'Template',
                    'code': 'MULTILINE',
                    'source_model': user_model.id,
                    'width': 80,
                    'height': 40,
                    'unit': 'mm',
                    'grid_size': 2,
                    'background_color': '#ffffff',
                    }])
        element, = Element.create([{
                    'template': template.id,
                    'name': 'text 2',
                    'type': 'text',
                    'sample_value': (
                        'Envasado: 2026-05-22\n'
                        'Peso neto: 7.80kg\n'
                        'Unidades: 30\n'
                        'Lote: 260520'),
                    'x': 1,
                    'y': 1,
                    'width': 20,
                    'height': 8,
                    }])

        self.assertIn('\nPeso neto:', element.sample_value)

    @with_transaction()
    def test_set_designer_data_updates_sample_from_preview_record(self):
        pool = Pool()
        Model = pool.get('ir.model')
        Template = pool.get('label.template')
        User = pool.get('res.user')

        user_model, = Model.search([('name', '=', 'res.user')], limit=1)
        user = User(Transaction().user)
        template, = Template.create([{
                    'name': 'Template',
                    'code': 'PREVIEW',
                    'source_model': user_model.id,
                    'preview_record': str(user),
                    'width': 80,
                    'height': 40,
                    'unit': 'mm',
                    'grid_size': 2,
                    'background_color': '#ffffff',
                    }])

        Template.set_designer_data([template], 'designer_data', {
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'grid_size': 2,
                'background_color': '#ffffff',
                'elements': [{
                        'name': 'User',
                        'type': 'text',
                        'value_template': '**{o.name}**',
                        'sample_value': '',
                        'x': 1,
                        'y': 1,
                        'width': 20,
                        'height': 8,
                        }],
                })

        template = Template(template.id)
        self.assertEqual(template.elements[0].sample_value, f'**{user.name}**')

    @with_transaction()
    def test_preview_record_selection_uses_source_model(self):
        pool = Pool()
        Model = pool.get('ir.model')
        Template = pool.get('label.template')

        production_model, = Model.search([('name', '=', 'production')], limit=1)
        template = Template(source_model=production_model)

        self.assertEqual(
            template.get_preview_record(),
            [(None, ''), ('production', production_model.string)])

    @with_transaction()
    def test_action_report_accepts_any_report(self):
        pool = Pool()
        Template = pool.get('label.template')

        self.assertEqual(Template.action_report.domain, [])

    @with_transaction()
    def test_on_change_source_model_uses_production_label_report(self):
        pool = Pool()
        Model = pool.get('ir.model')
        Template = pool.get('label.template')
        ActionReport = pool.get('ir.action.report')

        production_model, = Model.search([('name', '=', 'production')], limit=1)
        report, = ActionReport.search([
                ('model', '=', 'production'),
                ('report_name', '=', 'label.template.pdf'),
                ], limit=1)
        template = Template(source_model=production_model)
        template.on_change_source_model()

        self.assertEqual(template.action_report, report)

    @with_transaction()
    def test_on_change_source_model_clears_invalid_preview_record(self):
        pool = Pool()
        Model = pool.get('ir.model')
        Template = pool.get('label.template')
        User = pool.get('res.user')

        production_model, = Model.search([('name', '=', 'production')], limit=1)
        user_model, = Model.search([('name', '=', 'res.user')], limit=1)
        user = User(Transaction().user)

        template = Template(
            source_model=production_model,
            preview_record=user)

        template.source_model = user_model
        template.on_change_source_model()
        self.assertEqual(template.preview_record, user)

        template.source_model = production_model
        template.on_change_source_model()
        self.assertIsNone(template.preview_record)

    @with_transaction()
    def test_on_change_source_model_clears_invalid_action_report(self):
        pool = Pool()
        Model = pool.get('ir.model')
        Template = pool.get('label.template')
        ActionReport = pool.get('ir.action.report')

        production_model, = Model.search([('name', '=', 'production')], limit=1)
        user_model, = Model.search([('name', '=', 'res.user')], limit=1)
        report, = ActionReport.create([{
                    'name': 'User Report',
                    'model': 'res.user',
                    'report_name': 'label_designer.test.user.report',
                    'template_extension': 'html',
                    'extension': 'pdf',
                    'report': 'label_designer/report/label_template_pdf.html',
                    }])

        template = Template(
            source_model=user_model,
            action_report=report)

        template.source_model = user_model
        template.on_change_source_model()
        self.assertEqual(template.action_report, report)

        template.source_model = production_model
        template.on_change_source_model()
        self.assertEqual(
            template.action_report.report_name, 'label.template.pdf')
        self.assertEqual(template.action_report.model, 'production')

    @with_transaction()
    def test_designer_data_does_not_overwrite_source_model(self):
        pool = Pool()
        Model = pool.get('ir.model')
        Template = pool.get('label.template')

        production_model, = Model.search([('name', '=', 'production')], limit=1)
        user_model, = Model.search([('name', '=', 'res.user')], limit=1)
        template, = Template.create([{
                    'name': 'Template',
                    'code': 'MODEL',
                    'source_model': user_model.id,
                    'width': 80,
                    'height': 40,
                    'unit': 'mm',
                    'grid_size': 2,
                    'background_color': '#ffffff',
                    }])

        Template.set_designer_data([template], 'designer_data', {
                'source_model_id': production_model.id,
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'grid_size': 2,
                'background_color': '#ffffff',
                'elements': [],
                })

        template = Template(template.id)
        self.assertEqual(template.source_model, user_model)

    @with_transaction()
    def test_label_template_pdf_report_context(self):
        pool = Pool()
        Model = pool.get('ir.model')
        Template = pool.get('label.template')
        Report = pool.get('label.template.pdf', type='report')
        User = pool.get('res.user')
        ActionReport = pool.get('ir.action.report')

        user_model, = Model.search([('name', '=', 'res.user')], limit=1)
        user = User(Transaction().user)
        action_report, = ActionReport.create([{
                    'name': 'User Report',
                    'model': 'res.user',
                    'report_name': 'label_designer.test.user.report.context',
                    'template_extension': 'html',
                    'extension': 'pdf',
                    'report': 'label_designer/report/label_template_pdf.html',
                    }])
        template = Template(
            name='Template',
            code='TMP',
            source_model=user_model,
            action_report=action_report,
            width=80,
            height=40,
            unit='mm',
            grid_size=2,
            background_color='#ffffff',
            elements=[],
            preview_record=user)

        context = Report.get_context([user], {}, {
                'label_template': template,
                })

        self.assertEqual(context['action_report'], action_report)
        self.assertEqual(context['label_width'], 80)
        self.assertEqual(context['label_height'], 40)
        self.assertEqual(context['label_unit'], 'mm')
        self.assertIn('.label-sheet {', context['label_css'])
        self.assertNotIn('<!DOCTYPE html>', context['label_html'])
        self.assertIn('label-sheet', context['label_html'])

    @with_transaction()
    def test_label_template_pdf_report_render_returns_pdf(self):
        pool = Pool()
        Report = pool.get('label.template.pdf', type='report')

        pdf = Report.render(None, {
                'company': SimpleNamespace(header='', footer=''),
                'record': None,
                'label_design': {
                    'width': 80,
                    'height': 40,
                    'unit': 'mm',
                    'background_color': '#ffffff',
                    'elements': [{
                        'name': 'Title',
                        'type': 'text',
                        'sample_value': 'Test',
                        'x': 5,
                        'y': 5,
                        'width': 30,
                        'height': 8,
                        'font_size': 3,
                        'text_align': 'left',
                        'color': '#111111',
                        'background_color': 'transparent',
                        'padding_x': 0,
                        'padding_y': 0,
                        'show_border': False,
                        'border_color': 'transparent',
                        'border_width': 0,
                        'border_radius': 0,
                    }],
                },
                })

        self.assertTrue(pdf.startswith(b'%PDF-'))
        self.assertGreater(len(pdf), 500)

    def test_render_label_pdf_returns_pdf_bytes(self):
        pdf = render_label_pdf({
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'background_color': '#ffffff',
                'elements': [{
                        'name': 'Code',
                        'type': 'barcode',
                        'sample_value': '(01)12345678901231(10)ABC123',
                        'x': 5,
                        'y': 5,
                        'width': 40,
                        'height': 16,
                        'color': '#111111',
                        'background_color': 'transparent',
                        'border_color': 'transparent',
                        'border_width': 0,
                        'barcode_name': 'gs1_128',
                        'barcode_module_width': 0.3,
                        'barcode_module_height': 10,
                        'barcode_quiet_zone': 1,
                        'barcode_font_size': 8,
                    }, {
                        'name': 'QR',
                        'type': 'qrcode',
                        'sample_value': 'OUT/2026/001',
                        'x': 50,
                        'y': 5,
                        'width': 20,
                        'height': 20,
                        'color': '#111111',
                        'background_color': 'transparent',
                        'border_color': 'transparent',
                        'border_width': 0,
                        'qr_error_correction': 'M',
                        'qr_box_size': 5,
                        'qr_border': 1,
                    }],
                })

        self.assertTrue(pdf.startswith(b'%PDF-'))
        self.assertGreater(len(pdf), 1000)


    def test_render_label_pdf_handles_br_text(self):
        pdf = render_label_pdf({
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'background_color': '#ffffff',
                'elements': [{
                        'name': 'Notes',
                        'type': 'text',
                        'sample_value': 'Linea 1<br>Linea 2',
                        'x': 5,
                        'y': 5,
                        'width': 40,
                        'height': 20,
                        'font_size': 3,
                        'text_align': 'left',
                        'color': '#111111',
                        'background_color': 'transparent',
                        'padding_x': 0,
                        'padding_y': 0,
                        'show_border': True,
                        'border_color': '#111111',
                        'border_width': 0.2,
                        'border_radius': 0,
                    }],
                })

        self.assertTrue(pdf.startswith(b'%PDF-'))
        self.assertNotIn(b'<br>', pdf)

    def test_render_label_pdf_uses_markdown(self):
        pdf = render_label_pdf({
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'background_color': '#ffffff',
                'elements': [{
                        'name': 'Product',
                        'type': 'text',
                        'sample_value': '**BAGUETTE**',
                        'x': 5,
                        'y': 5,
                        'width': 40,
                        'height': 20,
                        'font_size': 4,
                        'text_align': 'left',
                        'color': '#111111',
                        'background_color': 'transparent',
                        'padding_x': 0,
                        'padding_y': 0,
                        'show_border': False,
                        'border_color': 'transparent',
                        'border_width': 0,
                        'border_radius': 0,
                    }],
                })

        self.assertTrue(pdf.startswith(b'%PDF-'))
        text = self._pdf_text(pdf)
        self.assertIn('BAGUETTE', text)
        self.assertNotIn('**BAGUETTE**', text)

    def test_render_label_css_barcode_uses_preview_structure(self):
        css = render_label_css({
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'elements': [{
                        'name': 'EAN',
                        'type': 'barcode',
                        'sample_value': '1234567890128',
                        'x': 2,
                        'y': 2,
                        'width': 40,
                        'height': 16,
                        'color': '#111111',
                        'barcode_name': 'gs1_128',
                        'barcode_font_size': 8,
                        'barcode_text_distance': 6,
                    }],
                })

        self.assertIn('.barcode-placeholder-image {', css)
        self.assertIn('object-fit: fill;', css)
        self.assertNotIn('padding-bottom:', css)

    @with_transaction()
    def test_set_designer_data_preserves_existing_element_ids(self):
        pool = Pool()
        Model = pool.get('ir.model')
        Template = pool.get('label.template')

        production_model, = Model.search([('name', '=', 'production')], limit=1)
        template, = Template.create([{
                    'name': 'Template',
                    'code': 'SYNC',
                    'source_model': production_model.id,
                    'width': 80,
                    'height': 40,
                    'unit': 'mm',
                    'grid_size': 2,
                    'background_color': '#ffffff',
                'elements': [('create', [{
                                        'name': 'A',
                                        'type': 'text',
                                        'sample_value': 'One',
                                        'x': 1,
                                        'y': 1,
                                        'width': 10,
                                        'height': 5,
                                        'sequence': 1,
                                    }, {
                                        'name': 'B',
                                        'type': 'text',
                                        'sample_value': 'Two',
                                        'x': 2,
                                        'y': 2,
                                        'width': 10,
                                        'height': 5,
                                        'sequence': 2,
                                    }])],
                    }])

        before_ids = [e.id for e in sorted(template.elements, key=lambda e: e.sequence)]
        Template.set_designer_data([template], 'designer_data', {
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'grid_size': 2,
                'background_color': '#ffffff',
                'elements': [{
                        'name': 'A',
                        'type': 'text',
                        'sample_value': 'One edited',
                        'x': 3,
                        'y': 4,
                        'width': 10,
                        'height': 5,
                        'sequence': 1,
                    }, {
                        'name': 'B',
                        'type': 'text',
                        'sample_value': 'Two edited',
                        'x': 5,
                        'y': 6,
                        'width': 10,
                        'height': 5,
                        'sequence': 2,
                    }],
                })
        template = Template(template.id)
        after_ids = [e.id for e in sorted(template.elements, key=lambda e: e.sequence)]

        self.assertEqual(before_ids, after_ids)

    @with_transaction()
    def test_set_designer_data_with_null_sequence(self):
        pool = Pool()
        Model = pool.get('ir.model')
        Template = pool.get('label.template')
        Element = pool.get('label.template.element')

        production_model, = Model.search([('name', '=', 'production')], limit=1)
        template, = Template.create([{
                    'name': 'Template',
                    'code': 'NULLSEQ',
                    'source_model': production_model.id,
                    'width': 80,
                    'height': 40,
                    'unit': 'mm',
                    'grid_size': 2,
                    'background_color': '#ffffff',
                    'elements': [('create', [{
                                        'name': 'A',
                                        'type': 'text',
                                        'sample_value': 'One',
                                        'x': 1,
                                        'y': 1,
                                        'width': 10,
                                        'height': 5,
                                        'sequence': 1,
                                    }])],
                    }])

        element, = template.elements
        Element.write([element], {'sequence': None})

        Template.set_designer_data([template], 'designer_data', {
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'grid_size': 2,
                'background_color': '#ffffff',
                'elements': [{
                        'name': 'A',
                        'type': 'text',
                        'sample_value': 'One edited',
                        'x': 3,
                        'y': 4,
                        'width': 10,
                        'height': 5,
                        'sequence': 1,
                    }],
                })

        template = Template(template.id)
        self.assertEqual(len(template.elements), 1)
        self.assertEqual(template.elements[0].sample_value, 'One edited')

    @with_transaction()
    def test_get_designer_data_contains_preview_value(self):
        class Record:
            class render:
                name = 'Administrador'

        payload = json.loads(designer_preview_payload({
                    'elements': [{
                            'name': 'User',
                            'type': 'text',
                            'value_template': 'Usuari {o.render.name}',
                        }],
                    }, Record()))

        self.assertEqual(
            payload['elements'][0]['preview_value'],
            'Usuari Administrador')

    @with_transaction()
    def test_render_value_template_accepts_raw_field_access(self):
        class Product:
            name = 'BAGUETTE'
            box_barcode = '18437008171996'

        class Record:
            product = Product()

        self.assertEqual(
            render_value_template('**{o.product.name}**', Record()),
            '**BAGUETTE**')
        self.assertEqual(
            render_value_template('(01){o.product.box_barcode}', Record()),
            '(01)18437008171996')

    def test_render_value_template_caches_function_field_value(self):
        calls = []

        class Field:
            _type = 'char'
            getter = 'get_next_pallet_number'

        class Record:
            id = 1
            _fields = {'next_pallet_number': Field()}

            @classmethod
            def get_next_pallet_number(cls, records, name):
                calls.append((len(records), name))
                return {record.id: 'SSCC-001' for record in records}

        self.assertEqual(
            render_value_template(
                '{o.render.next_pallet_number} {o.render.next_pallet_number}',
                Record()),
            'SSCC-001 SSCC-001')
        self.assertEqual(calls, [(1, 'next_pallet_number')])

    @with_transaction()
    def test_render_value_template_accepts_gs1_date_filter(self):
        class RawLot:
            expiration_date = datetime.date(2030, 6, 30)

        class RenderLot:
            expiration_date = '30/06/2030'

        class Lot:
            raw = RawLot()
            render = RenderLot()

        class Record:
            lot = Lot()

        self.assertEqual(
            render_value_template(
                '15{o.lot.render.expiration_date | GS1}', Record()),
            '15300630')
        self.assertEqual(
            render_value_template(
                '15{{ o.lot.raw.expiration_date|gs1_date }}', Record()),
            '15300630')

    @with_transaction()
    def test_sample_value_template_is_rendered_with_record(self):
        class RawProduct:
            weight = '7.80'

        class Product:
            raw = RawProduct()

        class Record:
            product = Product()

        html = render_label_html({
                'width': 80,
                'height': 40,
                'unit': 'mm',
                'background_color': '#ffffff',
                'elements': [{
                        'name': 'Info',
                        'type': 'text',
                        'sample_value': (
                            'Envasado: {time}\n'
                            'Peso neto: {o.product.raw.weight} KG'),
                        'x': 5,
                        'y': 5,
                        'width': 40,
                        'height': 20,
                        'font_size': 3,
                        'text_align': 'left',
                        'color': '#111111',
                        'background_color': 'transparent',
                    }],
                }, Record())

        self.assertIn('Peso neto: 7.80 KG', html)
        self.assertNotIn('{time}', html)
        self.assertNotIn('{o.product.raw.weight}', html)


del ModuleTestCase
