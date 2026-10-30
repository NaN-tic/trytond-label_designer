/* This file is part of label_designer module for Tryton. */
(function() {
    'use strict';

    // Widget strings are not part of the web client translation catalog.
    var WIDGET_TRANSLATIONS = {
        "Text": {"ca": "Text", "es": "Texto"},
        "Barcode": {"ca": "Codi de barres", "es": "Código de barras"},
        "Line": {"ca": "Línia", "es": "Línea"},
        "Image": {"ca": "Imatge", "es": "Imagen"},
        "Delete": {"ca": "Elimina", "es": "Eliminar"},
        "Select an element to edit it.": {"ca": "Selecciona un element per editar-lo.", "es": "Selecciona un elemento para editarlo."},
        "Name": {"ca": "Nom", "es": "Nombre"},
        "Width": {"ca": "Amplada", "es": "Ancho"},
        "Height": {"ca": "Alçada", "es": "Alto"},
        "Font Size": {"ca": "Mida de la lletra", "es": "Tamaño de letra"},
        "Text Align": {"ca": "Alineació del text", "es": "Alineación del texto"},
        "Vertical Align": {"ca": "Alineació vertical", "es": "Alineación vertical"},
        "Rotation": {"ca": "Rotació", "es": "Rotación"},
        "Padding Horizontal": {"ca": "Marge interior horitzontal", "es": "Margen interior horizontal"},
        "Padding Vertical": {"ca": "Marge interior vertical", "es": "Margen interior vertical"},
        "Show Border": {"ca": "Mostra la vora", "es": "Mostrar borde"},
        "Border Color": {"ca": "Color de la vora", "es": "Color del borde"},
        "Border Width": {"ca": "Gruix de la vora", "es": "Grosor del borde"},
        "Content": {"ca": "Contingut", "es": "Contenido"},
        "Sample": {"ca": "Mostra", "es": "Muestra"},
        "Image Source": {"ca": "Origen de la imatge", "es": "Origen de la imagen"},
        "Image Fit": {"ca": "Ajust de la imatge", "es": "Ajuste de la imagen"},
        "Barcode Type": {"ca": "Tipus de codi de barres", "es": "Tipo de código de barras"},
        "Barcode Module": {"ca": "Amplada del mòdul", "es": "Ancho del módulo"},
        "Barcode Height": {"ca": "Alçada de les barres", "es": "Altura de las barras"},
        "Barcode Quiet Zone": {"ca": "Marge del codi de barres", "es": "Margen del código de barras"},
        "Barcode Font Size": {"ca": "Mida de la lletra del codi", "es": "Tamaño de letra del código"},
        "Barcode Text Distance": {"ca": "Distància del text al codi", "es": "Distancia del texto al código"},
        "QR ECC": {"ca": "Correcció d’errors QR", "es": "Corrección de errores QR"},
        "None": {"ca": "Cap", "es": "Ninguna"},
        "Contain": {"ca": "Encaixa", "es": "Encajar"},
        "Cover": {"ca": "Cobreix", "es": "Cubrir"},
        "Fill": {"ca": "Omple", "es": "Rellenar"},
        "Left": {"ca": "Esquerra", "es": "Izquierda"},
        "Center": {"ca": "Centre", "es": "Centro"},
        "Right": {"ca": "Dreta", "es": "Derecha"},
        "Top": {"ca": "Dalt", "es": "Arriba"},
        "Bottom": {"ca": "Baix", "es": "Abajo"},
        "Label data": {"ca": "Dada de l’etiqueta", "es": "Dato de la etiqueta"},
        "Choose data…": {"ca": "Escull una dada…", "es": "Escoge un dato…"},
        "Insert data": {"ca": "Insereix dada", "es": "Insertar dato"},
        "Replace content": {"ca": "Substitueix contingut", "es": "Sustituir contenido"},
        "Replace all content with the selected data": {"ca": "Substitueix tot el contingut per la dada seleccionada", "es": "Sustituir todo el contenido por el dato seleccionado"},
        "Advanced expressions": {"ca": "Expressions avançades", "es": "Expresiones avanzadas"},
        "Custom expression": {"ca": "Expressió personalitzada", "es": "Expresión personalizada"},
        "Save as expression": {"ca": "Desa com a expressió", "es": "Guardar como expresión"},
        "Save all content as a reusable expression": {"ca": "Desa tot el contingut com una expressió reutilitzable", "es": "Guardar todo el contenido como una expresión reutilizable"},
        "Data used: ": {"ca": "Dades utilitzades: ", "es": "Datos utilizados: "},
        "No catalog data. You can insert data or replace the content.": {"ca": "Sense dades del catàleg. Pots inserir-ne una o substituir el contingut.", "es": "Sin datos del catálogo. Puedes insertar un dato o sustituir el contenido."},
        "Insert data at the cursor or replace all content. Custom expressions are preserved; enable advanced mode to edit them.": {"ca": "Insereix una dada al cursor o substitueix tot el contingut. Les expressions personalitzades es conserven; activa el mode avançat per editar-les.", "es": "Inserta un dato en el cursor o sustituye todo el contenido. Las expresiones personalizadas se conservan; activa el modo avanzado para editarlas."},
        "Image from record": {"ca": "Imatge des del registre", "es": "Imagen del registro"},
        "Record data": {"ca": "Dades del registre", "es": "Datos del registro"},
        "Images": {"ca": "Imatges", "es": "Imágenes"},
        "Conditionals": {"ca": "Condicionals", "es": "Condicionales"},
        "GS1 format": {"ca": "Format GS1", "es": "Formato GS1"},
        "Print date/time": {"ca": "Data/hora impressió", "es": "Fecha/hora de impresión"},
        "for dates `YYMMDD`.": {"ca": "per dates `YYMMDD`.", "es": "para fechas `YYMMDD`."},
        "`# Title`, `## Subtitle`, `**bold**`, `*italic*`, ": {"ca": "`# Títol`, `## Subtítol`, `**negreta**`, `*cursiva*`, ", "es": "`# Título`, `## Subtítulo`, `**negrita**`, `*cursiva*`, "},
        "`- list`, `` `code` ``, line breaks and paragraphs.": {"ca": "`- llista`, `` `codi` ``, salts de línia i paràgrafs.", "es": "`- lista`, `` `código` ``, saltos de línea y párrafos."}
    };

    function widget_gettext(message) {
        var language = (Sao.i18n.getlang() || "en").split(/[-_]/)[0];
        var translations = WIDGET_TRANSLATIONS[message];
        return translations && translations[language] || message;
    }

    var SUPPORTED_BARCODES = [
        ['ean13', 'EAN-13'],
        ['ean14', 'EAN-14'],
        ['gs1_128', 'GS1-128'],
    ];
    var DEFAULT_BARCODE_NAME = 'gs1_128';
    var NATIVE_TEXT_BARCODES = ['ean13', 'ean14'];
    var SUPPORTED_ROTATIONS = [
        ['none', 'None'],
        ['90', '90°'],
        ['180', '180°'],
        ['270', '270°'],
    ];

    function normalize_barcode_name(value) {
        if (SUPPORTED_BARCODES.some(item => item[0] == value)) {
            return value;
        }
        return DEFAULT_BARCODE_NAME;
    }

    function escape_html(value) {
        return String(value || '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function label_expression_data(expression, catalog) {
        // Ignore layout whitespace, but preserve spaces inside string literals.
        var normalize = value => value.replace(
            /'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|\s+/g,
            token => /^\s/.test(token) ? ' ' : token).trim();
        var normalized = normalize(expression);
        return catalog.find(data => [data.expression].concat(data.aliases || [])
            .some(candidate => normalize(candidate) == normalized));
    }

    function normalize_rotation(value) {
        if (SUPPORTED_ROTATIONS.some(item => item[0] == value)) {
            return value;
        }
        return 'none';
    }

    function rotation_degrees(value) {
        return {
            '90': '-90deg',
            '180': '180deg',
            '270': '90deg',
        }[normalize_rotation(value)] || '0deg';
    }

    function render_markdown_html(value) {
        var text = String(value || '').replace(/\r\n/g, '\n');
        var blocks = text.split(/\n{2,}/).map(block => block.trim()).filter(Boolean);
        if (!blocks.length) {
            return '';
        }
        return blocks.map(block => {
            var html = escape_html(block);
            html = html
                .replace(/^###\s+(.+)$/gm, '<strong>$1</strong>')
                .replace(/^##\s+(.+)$/gm, '<strong>$1</strong>')
                .replace(/^#\s+(.+)$/gm, '<strong>$1</strong>')
                .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
                .replace(/__(.+?)__/g, '<strong>$1</strong>')
                .replace(/(^|[^*])\*(?!\s)(.+?)(?<!\s)\*/g, '$1<em>$2</em>')
                .replace(/(^|[^_])_(?!\s)(.+?)(?<!\s)_/g, '$1<em>$2</em>')
                .replace(/`(.+?)`/g, '<code>$1</code>')
                .replace(/\n/g, '<br/>');
            return `<p>${html}</p>`;
        }).join('');
    }

    var original_parse_field = Sao.View.FormXMLViewParser.prototype._parse_field;
    Sao.View.FormXMLViewParser.prototype._parse_field = function(node, attributes) {
        if ((this.view.screen.model_name == 'label.template') &&
                (attributes.name == 'designer_data') &&
                (attributes.widget == 'text')) {
            attributes = Object.assign({}, attributes, {
                widget: 'label_designer',
            });
        }
        return original_parse_field.call(this, node, attributes);
    };

    Sao.View.Form.LabelDesigner = Sao.class_(Sao.View.Form.Widget, {
        class_: 'form-label-designer',
        expand: true,
        init: function(view, attributes) {
            Sao.View.Form.LabelDesigner._super.init.call(this, view, attributes);
            this.design = null;
            this.selected_index = null;
            this.readonly = false;
            this.dragging = null;
            this.guides = [];
            this.scale = 1;
            this.zoom = 1;

            this.el = jQuery('<div/>', {'class': this.class_});
            this.toolbar = jQuery('<div/>', {
                'class': 'label-designer-toolbar btn-toolbar',
            }).appendTo(this.el);
            [
                ['text', 'Text'],
                ['barcode', 'Barcode'],
                ['qrcode', 'QR'],
                ['line', 'Line'],
                ['image', 'Image'],
            ].forEach(item => {
                jQuery('<button/>', {
                    'class': 'btn btn-default btn-sm',
                    'type': 'button',
                }).text(widget_gettext(item[1])).click(() => {
                    if (item[0] == 'image') {
                        this.add_image_element();
                    } else {
                        this.add_element(item[0]);
                    }
                })
                    .appendTo(this.toolbar);
            });
            jQuery('<button/>', {
                'class': 'btn btn-default btn-sm',
                'type': 'button',
            }).text(widget_gettext('Delete')).click(() => this.delete_selected())
                .appendTo(this.toolbar);
            this.zoom_controls = jQuery('<div/>', {
                'class': 'label-designer-zoom-controls',
            }).appendTo(this.toolbar);
            jQuery('<button/>', {
                'class': 'btn btn-default btn-sm',
                'type': 'button',
            }).text('-').click(() => this._change_zoom(-0.1))
                .appendTo(this.zoom_controls);
            this.zoom_label = jQuery('<span/>', {
                'class': 'label-designer-zoom-label',
            }).appendTo(this.zoom_controls);
            jQuery('<button/>', {
                'class': 'btn btn-default btn-sm',
                'type': 'button',
            }).text('100%').click(() => this._set_zoom(1))
                .appendTo(this.zoom_controls);
            jQuery('<button/>', {
                'class': 'btn btn-default btn-sm',
                'type': 'button',
            }).text('+').click(() => this._change_zoom(0.1))
                .appendTo(this.zoom_controls);

            this.layout = jQuery('<div/>', {
                'class': 'label-designer-layout',
            }).appendTo(this.el);
            this.canvas_wrap = jQuery('<div/>', {
                'class': 'label-designer-canvas-wrap',
            }).appendTo(this.layout);
            this.canvas = jQuery('<div/>', {
                'class': 'label-designer-canvas',
            }).appendTo(this.canvas_wrap);
            this.inspector = jQuery('<div/>', {
                'class': 'label-designer-inspector',
            }).appendTo(this.layout);
            this.input = this.labelled = jQuery('<textarea/>', {
                'class': 'hidden',
                'name': attributes.name,
            }).appendTo(this.el);
            this.image_file_input = jQuery('<input/>', {
                'type': 'file',
                'accept': 'image/*',
                'class': 'hidden',
            }).appendTo(this.el);
            this.image_file_input.on('change', () => {
                var file = this.image_file_input[0].files &&
                    this.image_file_input[0].files[0];
                this._read_image_file(file, data_uri => {
                    this.add_element('image', {
                        name: file.name || widget_gettext('Image'),
                        image_source: data_uri,
                    });
                });
            });
        },
        display: function() {
            Sao.View.Form.LabelDesigner._super.display.call(this);
            if (this.dragging) {
                return;
            }
            var value = this.record ?
                this.record.field_get_client(this.field_name) || '' : '';
            var geometry = JSON.stringify([
                'width', 'height', 'unit', 'grid_size', 'background_color',
            ].map(name => this._record_field_value(name, null)));
            var width = this.canvas_wrap.width();
            if (this._display_record === this.record &&
                    this._display_value === value &&
                    this._display_geometry === geometry &&
                    this._display_width === width) {
                return;
            }
            this.design = this._load_design();
            this.input.val(this.get_value());
            this.render();
            this._display_record = this.record;
            this._display_value = value;
            this._display_geometry = geometry;
            this._display_width = width;
        },
        _load_design: function() {
            var value = '';
            if (this.record) {
                value = this.record.field_get_client(this.field_name) || '';
            }
            var design;
            try {
                design = value ? JSON.parse(value) : {};
            } catch (err) {
                design = {};
            }
            design.width = Number(this._record_field_value('width', design.width || 100));
            design.height = Number(this._record_field_value('height', design.height || 50));
            design.unit = this._record_field_value('unit', design.unit || 'mm');
            design.grid_size = Number(
                this._record_field_value('grid_size', design.grid_size || 2));
            design.background_color = (
                this._record_field_value(
                    'background_color',
                    design.background_color || '#ffffff'));
            design.elements = Array.isArray(design.elements) ? design.elements : [];
            design.elements = design.elements.map((element, index) =>
                this._normalize_element(element, index + 1));
            return design;
        },
        _record_field_value: function(name, fallback) {
            if (!this.record || !(name in this.record.model.fields)) {
                return fallback;
            }
            var value = this.record.model.fields[name].get(this.record);
            return (value === undefined || value === null) ? fallback : value;
        },
        _sync_design_fields: function() {
            if (!this.design) {
                return;
            }
            this.design.width = Number(
                this._record_field_value('width', this.design.width || 100));
            this.design.height = Number(
                this._record_field_value('height', this.design.height || 50));
            this.design.unit = this._record_field_value(
                'unit', this.design.unit || 'mm');
            this.design.grid_size = Number(
                this._record_field_value('grid_size', this.design.grid_size || 2));
            this.design.background_color = this._record_field_value(
                'background_color', this.design.background_color || '#ffffff');
        },
        _parse_design_value: function(value) {
            var design;
            try {
                design = value ? JSON.parse(value) : {};
            } catch (err) {
                design = {};
            }
            design.width = Number(this._record_field_value('width', design.width || 100));
            design.height = Number(this._record_field_value('height', design.height || 50));
            design.unit = this._record_field_value('unit', design.unit || 'mm');
            design.grid_size = Number(
                this._record_field_value('grid_size', design.grid_size || 2));
            design.background_color = this._record_field_value(
                'background_color', design.background_color || '#ffffff');
            design.elements = Array.isArray(design.elements) ? design.elements : [];
            design.elements = design.elements.map((element, index) =>
                this._normalize_element(element, index + 1));
            return design;
        },
        _normalize_element: function(element, sequence) {
            element = Object.assign({}, element || {});
            element.sequence = Number(element.sequence || sequence || 1);
            element.name = element.name || `Element ${element.sequence}`;
            element.type = element.type || 'text';
            element.x = Number(element.x || 0);
            element.y = Number(element.y || 0);
            element.width = Number(element.width || 20);
            element.height = Number(element.height || 8);
            element.font_size = Number(element.font_size || 3);
            element.text_align = element.text_align || 'left';
            element.vertical_align = element.vertical_align || 'top';
            element.rotation = normalize_rotation(element.rotation);
            element.color = element.color || '#111111';
            element.background_color = element.background_color || 'transparent';
            element.padding_x = Number(element.padding_x || 0);
            element.padding_y = Number(element.padding_y || 0);
            if (element.show_border === undefined) {
                element.show_border = (
                    Number(element.border_width || 0) > 0 ||
                    (element.border_color && element.border_color != 'transparent'));
            }
            element.border_color = element.border_color || 'transparent';
            element.border_width = Number(element.border_width || 0);
            element.border_radius = Number(element.border_radius || 0);
            element.barcode_name = normalize_barcode_name(element.barcode_name);
            element.barcode_module_width = Number(element.barcode_module_width || 0.2);
            element.barcode_module_height = Number(element.barcode_module_height || 15);
            element.barcode_quiet_zone = Number(element.barcode_quiet_zone || 1);
            element.barcode_font_size = Number(element.barcode_font_size || 8);
            element.barcode_text_distance = Number(element.barcode_text_distance || 1);
            element.qr_error_correction = element.qr_error_correction || 'M';
            element.qr_box_size = Number(element.qr_box_size || 6);
            element.qr_border = Number(element.qr_border || 1);
            element.image_source = element.image_source || '';
            element.image_fit = ['contain', 'cover', 'fill'].includes(element.image_fit) ?
                element.image_fit : 'contain';
            element.value_template = element.value_template || '';
            return element;
        },
        render: function() {
            this._render_canvas();
            this._render_inspector();
        },
        _clone_element: function(element, sequence) {
            var copy = JSON.parse(JSON.stringify(element));
            copy.sequence = sequence;
            copy.name = `${element.name || 'Element'} copy`;
            return this._normalize_element(copy, sequence);
        },
        _element_display_value: function(element, fallback) {
            if (element.preview_value !== undefined) {
                return element.preview_value;
            }
            var value = element.value_template || '';
            var replaced = false;
            (this.design.available_data || []).forEach(data => {
                if (data.preview_value !== undefined && value.includes(data.expression)) {
                    value = value.split(data.expression).join(data.preview_value);
                    replaced = true;
                }
            });
            if (replaced && !/\{/.test(value)) {
                return value;
            }
            return element.sample_value || element.value_template || fallback || '';
        },
        _render_barcode_placeholder: function(item, element) {
            var barcode_name = normalize_barcode_name(element.barcode_name);
            var value = this._element_display_value(element);
            var placeholder = jQuery('<div/>', {
                'class': 'label-designer-placeholder barcode-placeholder',
            }).appendTo(item);
            if (NATIVE_TEXT_BARCODES.includes(barcode_name)) {
                placeholder.addClass('native-text');
            }
            var bars = jQuery('<div/>', {'class': 'barcode-placeholder-bars'}).appendTo(placeholder);
            if (element.preview_image) {
                jQuery('<img/>', {
                    'class': 'barcode-placeholder-image',
                    'src': element.preview_image,
                    'alt': value,
                }).appendTo(bars);
            }
            if (!NATIVE_TEXT_BARCODES.includes(barcode_name)) {
                jQuery('<div/>', {'class': 'barcode-placeholder-value'})
                    .css(this._barcode_text_css(element))
                    .text(value).appendTo(placeholder);
            }
            placeholder.css(this._rotation_css(element));
        },
        _barcode_text_css: function(element) {
            var fontSize = Math.max(
                Number(element.barcode_font_size || 8) * this.scale,
                1);
            return {
                fontSize: `${fontSize}px`,
                lineHeight: `${Math.max(fontSize * 1.1, 1)}px`,
            };
        },
        _render_qrcode_preview: function(item, element) {
            if (element.preview_image) {
                jQuery('<img/>', {
                    'class': 'label-designer-qrcode-image',
                    'src': element.preview_image,
                    'alt': this._element_display_value(element, 'QR'),
                }).appendTo(item);
                return;
            }
            item.append(jQuery('<div/>', {
                'class': 'label-designer-placeholder',
            }).text(
                `QR ${this._element_display_value(element)}`));
        },
        _render_image_preview: function(item, element) {
            var image_source = element.preview_image_source || element.image_source;
            if (image_source) {
                jQuery('<img/>', {
                    'class': 'label-designer-image',
                    'src': image_source,
                    'alt': element.name || 'Image',
                }).css({
                    objectFit: element.image_fit == 'fill' ? 'fill' : element.image_fit,
                }).appendTo(item);
                return;
            }
            item.append(jQuery('<div/>', {
                'class': 'label-designer-placeholder image-placeholder',
            }).text(widget_gettext('Image')));
        },
        _render_canvas: function() {
            var fit_scale = this._fit_scale();
            this.scale = Math.min(Math.max(fit_scale * this.zoom, 0.2), 8);
            this._update_zoom_label(fit_scale);
            this.canvas.empty();
            this.canvas.css({
                width: `${this.design.width * this.scale}px`,
                height: `${this.design.height * this.scale}px`,
                background: this.design.background_color,
                backgroundImage:
                    `linear-gradient(to right, rgba(0,0,0,.06) 1px, transparent 1px),` +
                    `linear-gradient(to bottom, rgba(0,0,0,.06) 1px, transparent 1px)`,
                backgroundSize:
                    `${Math.max(this.design.grid_size * this.scale, 4)}px ` +
                    `${Math.max(this.design.grid_size * this.scale, 4)}px`,
            });
            this.guides.forEach(guide => {
                jQuery('<div/>', {
                    'class': `label-designer-guide guide-${guide.axis}`,
                }).css(guide.axis == 'x' ? {
                    left: `${guide.value * this.scale}px`,
                    top: '0px',
                    height: `${this.design.height * this.scale}px`,
                } : {
                    top: `${guide.value * this.scale}px`,
                    left: '0px',
                    width: `${this.design.width * this.scale}px`,
                }).appendTo(this.canvas);
            });
            this.design.elements.forEach((element, index) => {
                var item = jQuery('<div/>', {
                    'class': `label-designer-item type-${element.type}`,
                    'data-index': index,
                }).css({
                    left: `${element.x * this.scale}px`,
                    top: `${element.y * this.scale}px`,
                    width: `${Math.max(element.width * this.scale, 2)}px`,
                    height: `${Math.max(element.height * this.scale, 2)}px`,
                    color: element.color,
                    background: element.type == 'line' ?
                        'transparent' : element.background_color,
                    borderColor: element.show_border ? element.border_color : 'transparent',
                    borderWidth: element.show_border ?
                        `${element.border_width * this.scale}px` : '0px',
                    borderRadius: `${element.border_radius * this.scale}px`,
                    padding: `${element.padding_y * this.scale}px ${element.padding_x * this.scale}px`,
                    fontSize: `${element.font_size * this.scale * 1.2}px`,
                    textAlign: element.text_align,
                    justifyContent: {
                        left: 'flex-start',
                        center: 'center',
                        right: 'flex-end',
                    }[element.text_align] || 'flex-start',
                    alignItems: {
                        top: 'flex-start',
                        center: 'center',
                        bottom: 'flex-end',
                    }[element.vertical_align] || 'flex-start',
                }).appendTo(this.canvas);
                if (index == this.selected_index) {
                    item.addClass('selected');
                    ['nw', 'n', 'ne', 'e', 'se', 's', 'sw', 'w'].forEach(handle => {
                        jQuery('<button/>', {
                            'class': `label-designer-handle handle-${handle}`,
                            'type': 'button',
                        }).appendTo(item).on('mousedown', event => {
                            this._start_resize(event, index, handle);
                        });
                    });
                }
                if (element.type == 'line') {
                    item.append(jQuery('<div/>', {'class': 'label-designer-line'}));
                } else if (element.type == 'barcode') {
                    this._render_barcode_placeholder(item, element);
                } else if (element.type == 'qrcode') {
                    this._render_qrcode_preview(item, element);
                } else if (element.type == 'image') {
                    this._render_image_preview(item, element);
                } else {
                    jQuery('<div/>', {
                        'class': 'label-designer-markdown',
                    }).html(render_markdown_html(
                        this._element_display_value(element, element.name)))
                        .css(this._rotation_css(element))
                        .appendTo(item);
                }
                item.on('mousedown', event => this._start_drag(event, index));
                item.on('click', event => {
                    event.preventDefault();
                    event.stopPropagation();
                    this.selected_index = index;
                    this.render();
                });
            });
            this.canvas.off('click').on('click', () => {
                this.selected_index = null;
                this.render();
            });
        },
        _fit_scale: function() {
            var max_width = Math.max(this.canvas_wrap.width() || 640, 320);
            return Math.min(max_width / this.design.width, 6);
        },
        _update_zoom_label: function(fit_scale) {
            if (!this.zoom_label) {
                return;
            }
            var percentage = Math.round(this.scale * 100);
            var fit_percentage = Math.round(fit_scale * 100);
            this.zoom_label.text(`${percentage}%`);
            this.zoom_label.attr('title', `Fit ${fit_percentage}%`);
        },
        _set_zoom: function(zoom) {
            this.zoom = Math.min(Math.max(zoom, 0.2), 4);
            this._render_canvas();
        },
        _change_zoom: function(delta) {
            var next_zoom = Math.round((this.zoom + delta) * 10) / 10;
            this._set_zoom(next_zoom);
        },
        _render_inspector: function() {
            this.inspector.empty();
            if (this.selected_index === null || !this.design.elements[this.selected_index]) {
                jQuery('<div/>', {'class': 'text-muted'})
                    .text(widget_gettext('Select an element to edit it.'))
                    .appendTo(this.inspector);
                return;
            }
            var element = this.design.elements[this.selected_index];
            var fields = [
                ['name', 'Name'],
                ['x', 'X'],
                ['y', 'Y'],
                ['width', 'Width'],
                ['height', 'Height'],
                ['font_size', 'Font Size'],
                ['text_align', 'Text Align'],
                ['vertical_align', 'Vertical Align'],
                ['rotation', 'Rotation'],
                ['padding_x', 'Padding Horizontal'],
                ['padding_y', 'Padding Vertical'],
                ['show_border', 'Show Border'],
                ['border_color', 'Border Color'],
                ['border_width', 'Border Width'],
                ['value_template', 'Content'],
                ['sample_value', 'Sample'],
                ['image_source', 'Image Source'],
                ['image_fit', 'Image Fit'],
                ['barcode_name', 'Barcode Type'],
                ['barcode_module_width', 'Barcode Module'],
                ['barcode_module_height', 'Barcode Height'],
                ['barcode_quiet_zone', 'Barcode Quiet Zone'],
                ['barcode_font_size', 'Barcode Font Size'],
                ['barcode_text_distance', 'Barcode Text Distance'],
                ['qr_error_correction', 'QR ECC'],
            ];
            fields.forEach(item => {
                if (item[0] == 'sample_value' &&
                        !['text', 'barcode', 'qrcode'].includes(element.type)) {
                    return;
                }
                if (['image_source', 'image_fit'].includes(item[0]) &&
                        element.type != 'image') {
                    return;
                }
                if (item[0] == 'font_size' &&
                        element.type != 'text') {
                    return;
                }
                if (['text_align', 'vertical_align', 'border_color',
                        'border_width'].includes(item[0]) &&
                        element.type != 'text') {
                    return;
                }
                if (item[0] == 'rotation' &&
                        !['text', 'barcode'].includes(element.type)) {
                    return;
                }
                if (['padding_x', 'padding_y'].includes(item[0]) &&
                        element.type != 'text') {
                    return;
                }
                if (item[0] == 'show_border' &&
                        element.type != 'text') {
                    return;
                }
                if (item[0] == 'value_template' &&
                        ['line', 'image'].includes(element.type)) {
                    return;
                }
                if (['barcode_name', 'barcode_module_width', 'barcode_module_height',
                        'barcode_quiet_zone', 'barcode_font_size',
                        'barcode_text_distance'].includes(item[0]) &&
                        element.type != 'barcode') {
                    return;
                }
                if (item[0] == 'qr_error_correction' && element.type != 'qrcode') {
                    return;
                }
                var row = jQuery('<div/>', {
                    'class': 'label-designer-field',
                }).appendTo(this.inspector);
                if (['value_template', 'sample_value', 'image_source'].includes(item[0])) {
                    row.addClass('is-multiline');
                }
                if (['x', 'y', 'width', 'height', 'font_size', 'padding_x', 'padding_y',
                        'border_width',
                        'barcode_module_width', 'barcode_module_height',
                        'barcode_quiet_zone', 'barcode_font_size',
                        'barcode_text_distance'].includes(item[0])) {
                    row.addClass('is-numeric');
                }
                if (item[0] == 'show_border') {
                    row.addClass('is-toggle');
                }
                jQuery('<div/>', {
                    'class': 'label-designer-field-label',
                }).text(widget_gettext(item[1])).appendTo(row);
                var input;
                if (item[0] == 'barcode_name') {
                    input = jQuery('<select/>', {'class': 'form-control input-sm'})
                        .append(SUPPORTED_BARCODES.map(item =>
                            jQuery('<option/>', {'value': item[0]}).text(widget_gettext(item[1]))))
                        .val(normalize_barcode_name(element.barcode_name))
                        .appendTo(row);
                } else if (item[0] == 'image_fit') {
                    input = jQuery('<select/>', {'class': 'form-control input-sm'})
                        .append([
                            ['contain', 'Contain'],
                            ['cover', 'Cover'],
                            ['fill', 'Fill'],
                        ].map(item =>
                            jQuery('<option/>', {'value': item[0]}).text(widget_gettext(item[1]))))
                        .val(element.image_fit || 'contain')
                        .appendTo(row);
                } else if (item[0] == 'text_align') {
                    input = jQuery('<select/>', {'class': 'form-control input-sm'})
                        .append([
                            ['left', 'Left'],
                            ['center', 'Center'],
                            ['right', 'Right'],
                        ].map(item =>
                            jQuery('<option/>', {'value': item[0]}).text(widget_gettext(item[1]))))
                        .val(element.text_align || 'left')
                        .appendTo(row);
                } else if (item[0] == 'vertical_align') {
                    input = jQuery('<select/>', {'class': 'form-control input-sm'})
                        .append([
                            ['top', 'Top'],
                            ['center', 'Center'],
                            ['bottom', 'Bottom'],
                        ].map(item =>
                            jQuery('<option/>', {'value': item[0]}).text(widget_gettext(item[1]))))
                        .val(element.vertical_align || 'top')
                        .appendTo(row);
                } else if (item[0] == 'rotation') {
                    input = jQuery('<select/>', {'class': 'form-control input-sm'})
                        .append(SUPPORTED_ROTATIONS.map(item =>
                            jQuery('<option/>', {'value': item[0]}).text(widget_gettext(item[1]))))
                        .val(normalize_rotation(element.rotation))
                        .appendTo(row);
                } else if (item[0] == 'show_border') {
                    input = jQuery('<input/>', {
                        'type': 'checkbox',
                    }).prop('checked', Boolean(element.show_border)).appendTo(row);
                } else if (item[0] == 'border_color') {
                    input = jQuery('<input/>', {
                        'class': 'form-control input-sm',
                        'type': 'color',
                        'value': element.border_color &&
                            element.border_color != 'transparent' ?
                            element.border_color : '#111111',
                    }).appendTo(row);
                } else {
                    if (['value_template', 'sample_value', 'image_source'].includes(item[0])) {
                        input = jQuery('<textarea/>', {
                            'class': 'form-control input-sm',
                            'rows': item[0] == 'value_template' ? 6 :
                                (item[0] == 'image_source' ? 3 : 2),
                        }).val(element[item[0]] || '').appendTo(row);
                        if (item[0] == 'image_source') {
                            var file_input = jQuery('<input/>', {
                                'type': 'file',
                                'accept': 'image/*',
                                'class': 'label-designer-file-input',
                            }).appendTo(row);
                            file_input.on('change', () => {
                                var file = file_input[0].files && file_input[0].files[0];
                                if (!file) {
                                    return;
                                }
                                this._read_image_file(file, data_uri => {
                                    element.image_source = data_uri;
                                    input.val(element.image_source);
                                    this._touch();
                                });
                            });
                            jQuery('<div/>', {
                                'class': 'label-designer-help',
                                'html': [
                                    '<strong>' + widget_gettext('Image from record') + '</strong>: ',
                                    '`{o.product.label_logo | image}`.',
                                ].join(''),
                            }).appendTo(row);
                        }
                        if (item[0] == 'value_template') {
                            input.addClass('label-designer-value-template');
                            var catalog = this.design.available_data || [];
                            var advanced = Boolean(this.value_template_advanced);
                            var custom_expressions = [];
                            var to_friendly = value => {
                                custom_expressions = [];
                                // Match complete combinations before their individual parts.
                                catalog.flatMap(data =>
                                    [data.expression].concat(data.aliases || []).map(
                                        expression => ({expression: expression, label: data.label})))
                                    .sort((a, b) => b.expression.length - a.expression.length)
                                    .forEach(data => {
                                        value = value.split(data.expression).join('[' + data.label + ']');
                                    });
                                return value.replace(/\{\{[\s\S]*?\}\}|\{%[\s\S]*?%\}|\{[^{}]*\}/g, expression => {
                                    var data = label_expression_data(expression, catalog);
                                    if (data) {
                                        return '[' + data.label + ']';
                                    }
                                    custom_expressions.push(expression);
                                    return '[' + widget_gettext('Custom expression') + ' ' + custom_expressions.length + ']';
                                });
                            };
                            var to_expression = value => {
                                catalog.forEach(data => {
                                    value = value.split('[' + data.label + ']').join(
                                        data.expression);
                                });
                                custom_expressions.forEach((expression, index) => {
                                    value = value.split('[' + widget_gettext('Custom expression') + ' ' + (index + 1) + ']')
                                        .join(expression);
                                });
                                return value;
                            };
                            var controls = jQuery('<div/>', {
                                'class': 'label-designer-toolbar',
                            }).insertBefore(input);
                            if (catalog.length) {
                                var picker = jQuery('<select/>', {
                                    'class': 'form-control input-sm',
                                    'aria-label': widget_gettext("Label data"),
                                }).appendTo(controls);
                                jQuery('<option/>', {value: '', text: widget_gettext("Choose data…")})
                                    .appendTo(picker);
                                catalog.forEach((data, index) => {
                                    jQuery('<option/>', {value: index, text: data.label})
                                        .appendTo(picker);
                                });
                                // Preserve the selection when the picker takes focus.
                                var selection = [input.val().length, input.val().length];
                                input.on('select keyup click blur', () => {
                                    selection = [input[0].selectionStart, input[0].selectionEnd];
                                });
                                var insert_button = jQuery('<button/>', {
                                    type: 'button',
                                    'class': 'btn btn-default btn-sm',
                                    text: widget_gettext("Insert data"),
                                }).appendTo(controls).on('click', () => {
                                    if (this.readonly || picker.val() === '') {
                                        return;
                                    }
                                    var data = catalog[Number(picker.val())];
                                    var text = advanced ? data.expression : '[' + data.label + ']';
                                    input[0].setRangeText(text, selection[0], selection[1], 'end');
                                    selection = [input[0].selectionStart, input[0].selectionEnd];
                                    input.trigger('input').trigger('change').focus();
                                });
                                jQuery('<button/>', {
                                    type: 'button',
                                    'class': 'btn btn-default btn-sm',
                                    text: widget_gettext("Replace content"),
                                    title: widget_gettext("Replace all content with the selected data"),
                                }).appendTo(controls).on('click', () => {
                                    selection = [0, input.val().length];
                                    insert_button.trigger('click');
                                });
                                var mode_label = jQuery('<label/>').appendTo(controls);
                                var mode = jQuery('<input/>', {type: 'checkbox'})
                                    .appendTo(mode_label);
                                mode_label.append(document.createTextNode(' ' + widget_gettext('Advanced expressions')));
                                var friendly = to_friendly(input.val());
                                mode.prop('checked', advanced);
                                input.val(advanced ? input.val() : friendly);
                                selection = [input.val().length, input.val().length];
                                mode.on('change', () => {
                                    advanced = mode.prop('checked');
                                    this.value_template_advanced = advanced;
                                    input.val(advanced ? element.value_template :
                                        to_friendly(element.value_template || ''));
                                    original_display_value = input.val();
                                    selection = [input.val().length, input.val().length];
                                });
                                input.data('label-expression', () => advanced ?
                                    input.val() : to_expression(input.val()));
                                jQuery('<small/>').text(
                                    widget_gettext("Insert data at the cursor or replace all content. Custom expressions are preserved; enable advanced mode to edit them."))
                                    .insertAfter(input);
                                var readable = jQuery('<div/>', {
                                    'class': 'label-designer-help',
                                    'aria-live': 'polite',
                                }).insertAfter(input);
                                var show_data_names = () => {
                                    var value = element.value_template || '';
                                    var parts = value.match(/\{\{[\s\S]*?\}\}|\{%[\s\S]*?%\}|\{[^{}]*\}/g) || [];
                                    var names = catalog.filter(data =>
                                        [data.expression].concat(data.aliases || []).some(
                                            expression => value.includes(expression)) ||
                                        parts.some(expression =>
                                            label_expression_data(expression, catalog) === data))
                                        .map(data => data.label);
                                    readable.text(names.length ? widget_gettext("Data used: ") + names.join(' · ') :
                                        widget_gettext("No catalog data. You can insert data or replace the content."));
                                };
                                show_data_names();
                                input.data('label-data-names', show_data_names);
                            }
                            jQuery('<button/>', {
                                type: 'button',
                                'class': 'btn btn-default btn-sm',
                                text: widget_gettext("Save as expression"),
                                title: widget_gettext("Save all content as a reusable expression"),
                            }).appendTo(controls).on('click', () => {
                                var source_model = this._record_field_value(
                                    'source_model', this.design.source_model_id);
                                var access = Sao.common.MODELACCESS.get('label.expression');
                                if (this.readonly || !source_model || !access.create) {
                                    return;
                                }
                                input.trigger('change');
                                var expression = element.value_template || '';
                                if (!expression.trim()) {
                                    return;
                                }
                                var screen = new Sao.Screen('label.expression', {
                                    mode: ['form'],
                                    context: this.record.get_context(),
                                });
                                screen.switch_view().done(() => {
                                    new Sao.Window.Form(screen, saved => {
                                        if (!saved) {
                                            return;
                                        }
                                        var record = screen.current_record;
                                        if (record.field_get('active') &&
                                                record.field_get('source_model') == source_model) {
                                            var data = {
                                                label: record.field_get('name'),
                                                expression: record.field_get('expression'),
                                                aliases: (record.field_get('aliases') || '')
                                                    .split('\n').map(alias => alias.trim()).filter(Boolean),
                                            };
                                            if (data.expression == expression &&
                                                    element.preview_value !== undefined) {
                                                data.preview_value = element.preview_value;
                                            }
                                            catalog.push(data);
                                            this.design.available_data = catalog;
                                            this._render_inspector();
                                        }
                                    }, {
                                        new_: true,
                                        save_current: true,
                                        title: widget_gettext("Save as expression"),
                                        defaults: {
                                            source_model: source_model,
                                            expression: expression,
                                        },
                                    });
                                });
                            });
                            var expression_help = jQuery('<div/>', {
                                'class': 'label-designer-help',
                                'html': [
                                    '<strong>Markdown</strong>: ',
                                    widget_gettext("`# Title`, `## Subtitle`, `**bold**`, `*italic*`, "),
                                    widget_gettext("`- list`, `` `code` ``, line breaks and paragraphs."),
                                    '<br/>',
                                    '<strong>' + widget_gettext('Record data') + '</strong>: ',
                                    '`{o.product.render.rec_name}`, `{o.render.number}`, ',
                                    '`{o.party.render.name}`.',
                                    '<br/>',
                                    '<strong>' + widget_gettext('Images') + '</strong>: ',
                                    '`{o.product.label_logo | image}`.',
                                    '<br/>',
                                    '<strong>' + widget_gettext('Conditionals') + '</strong>: ',
                                    '`{% if o.lot %}Lot: {o.lot.render.number}{% endif %}`.',
                                    '<br/>',
                                    '<strong>' + widget_gettext('GS1 format') + '</strong>: ',
                                    '`{o.lot.render.expiration_date | GS1}` ',
                                    widget_gettext("for dates `YYMMDD`."),
                                    '<br/>',
                                    '<strong>' + widget_gettext('Print date/time') + '</strong>: ',
                                    '`{today}`, `{time}`, `{utc_time}`.',
                                ].join(''),
                            }).appendTo(row);
                            if (catalog.length) {
                                expression_help.toggle(advanced);
                                mode.on('change', () => expression_help.toggle(advanced));
                            }
                        }
                    } else {
                        input = jQuery('<input/>', {
                            'class': 'form-control input-sm',
                            'type': ['x', 'y', 'width', 'height', 'font_size', 'padding_x', 'padding_y',
                                'barcode_module_width', 'barcode_module_height',
                                'barcode_quiet_zone', 'barcode_font_size',
                                'barcode_text_distance'].includes(item[0]) ?
                                'number' : 'text',
                            'step': 'any',
                            'value': element[item[0]] || '',
                        }).appendTo(row);
                    }
                }
                var original_display_value = input.val();
                var update_value = (persist=false) => {
                    if (item[0] == 'show_border') {
                        element.show_border = input.is(':checked');
                        if (element.show_border) {
                            element.border_width = Number(element.border_width || 0.5) || 0.5;
                            if (!element.border_color || element.border_color == 'transparent') {
                                element.border_color = '#111111';
                            }
                        }
                    } else if (item[0] == 'border_color') {
                        element.border_color = input.val() || '#111111';
                        element.show_border = true;
                        element.border_width = Number(element.border_width || 0.5) || 0.5;
                    } else if (item[0] != 'value_template' || input.val() != original_display_value) {
                        element[item[0]] = ['x', 'y', 'width', 'height', 'font_size', 'padding_x', 'padding_y',
                            'border_width',
                            'barcode_module_width', 'barcode_module_height',
                            'barcode_quiet_zone', 'barcode_font_size',
                            'barcode_text_distance'].includes(item[0]) ?
                                Number(input.val() || 0) : input.val();
                        if (item[0] == 'value_template' && input.data('label-expression')) {
                            element.value_template = input.data('label-expression')();
                            delete element.preview_value;
                            delete element.preview_image;
                        }
                        original_display_value = input.val();
                        if (input.data('label-data-names')) {
                            input.data('label-data-names')();
                        }
                    }
                    if (persist) {
                        this._touch();
                    } else {
                        this._render_canvas();
                    }
                };
                if (input.is('select')) {
                    input.on('change', () => update_value(true));
                } else {
                    input.on('input', () => update_value(false));
                    input.on('change blur', () => update_value(true));
                }
            });
            this.inspector.find('input,select,textarea,button').prop('disabled', this.readonly);
        },
        _rotation_css: function(element) {
            var rotation = normalize_rotation(element.rotation);
            if (rotation == 'none') {
                return {};
            }
            var width = ['90', '270'].includes(rotation) ?
                Math.max(element.height * this.scale, 1) :
                Math.max(element.width * this.scale, 1);
            var height = ['90', '270'].includes(rotation) ?
                Math.max(element.width * this.scale, 1) :
                Math.max(element.height * this.scale, 1);
            var css = {
                position: 'absolute',
                left: '50%',
                top: '50%',
                width: `${width}px`,
                height: `${height}px`,
                transform: `translate(-50%, -50%) rotate(${rotation_degrees(rotation)})`,
                transformOrigin: 'center center',
                overflow: 'hidden',
            };
            if (element.type == 'text') {
                Object.assign(css, {
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: {
                        top: 'flex-start',
                        center: 'center',
                        bottom: 'flex-end',
                    }[element.vertical_align] || 'flex-start',
                    textAlign: element.text_align || 'left',
                });
            }
            return css;
        },
        _start_drag: function(event, index) {
            if (this._readonly) {
                return;
            }
            event.preventDefault();
            event.stopPropagation();
            var element = this.design.elements[index];
            if (event.altKey) {
                element = this._clone_element(element, this.design.elements.length + 1);
                element.x += this._snap_step(false);
                element.y += this._snap_step(false);
                this.design.elements.push(element);
                index = this.design.elements.length - 1;
            }
            this.selected_index = index;
            this.dragging = {
                mode: 'move',
                index: index,
                start_x: event.pageX,
                start_y: event.pageY,
                element_x: element.x,
                element_y: element.y,
            };
            this._bind_pointer_events();
        },
        _start_resize: function(event, index, handle) {
            if (this._readonly) {
                return;
            }
            event.preventDefault();
            event.stopPropagation();
            var element = this.design.elements[index];
            this.selected_index = index;
            this.dragging = {
                mode: 'resize',
                handle: handle,
                index: index,
                start_x: event.pageX,
                start_y: event.pageY,
                element_x: element.x,
                element_y: element.y,
                element_width: element.width,
                element_height: element.height,
                element_font_size: element.font_size,
            };
            this._bind_pointer_events();
        },
        _bind_pointer_events: function() {
            jQuery(document).off('.labelDesigner');
            jQuery(document).on('mousemove.labelDesigner', event => {
                if (event.buttons === 0) {
                    this._stop_drag();
                    return;
                }
                this._drag_event = event;
                if (this._drag_frame == null) {
                    this._drag_frame = window.requestAnimationFrame(() => {
                        this._drag_frame = null;
                        var latest = this._drag_event;
                        this._drag_event = null;
                        this._on_drag(latest);
                    });
                }
            });
            jQuery(document).on('mouseup.labelDesigner', this._stop_drag.bind(this));
            jQuery(window).off('blur.labelDesigner')
                .on('blur.labelDesigner', this._stop_drag.bind(this));
        },
        _snap_step: function(fine=false) {
            var grid = Number(this.design.grid_size || 1);
            if (fine) {
                return Math.max(grid / 8, 0.25);
            }
            return Math.max(grid / 4, 0.5);
        },
        _snap_value: function(value, fine=false) {
            var step = this._snap_step(fine);
            return Math.round(value / step) * step;
        },
        _apply_guides: function(index, bounds, fine=false) {
            var tolerance = fine ? 1 : Math.max(this._snap_step(false), 1);
            var guides = [];
            var vertical = [
                {key: 'left', value: bounds.x},
                {key: 'center', value: bounds.x + (bounds.width / 2)},
                {key: 'right', value: bounds.x + bounds.width},
            ];
            var horizontal = [
                {key: 'top', value: bounds.y},
                {key: 'middle', value: bounds.y + (bounds.height / 2)},
                {key: 'bottom', value: bounds.y + bounds.height},
            ];
            var bestX = null;
            var bestY = null;
            this.design.elements.forEach((other, other_index) => {
                if (other_index == index) {
                    return;
                }
                var otherVertical = [other.x, other.x + (other.width / 2), other.x + other.width];
                var otherHorizontal = [other.y, other.y + (other.height / 2), other.y + other.height];
                vertical.forEach(candidate => {
                    otherVertical.forEach(target => {
                        var delta = target - candidate.value;
                        if (Math.abs(delta) <= tolerance &&
                                (!bestX || Math.abs(delta) < Math.abs(bestX.delta))) {
                            bestX = {delta: delta, value: target};
                        }
                    });
                });
                horizontal.forEach(candidate => {
                    otherHorizontal.forEach(target => {
                        var delta = target - candidate.value;
                        if (Math.abs(delta) <= tolerance &&
                                (!bestY || Math.abs(delta) < Math.abs(bestY.delta))) {
                            bestY = {delta: delta, value: target};
                        }
                    });
                });
            });
            if (bestX) {
                bounds.x += bestX.delta;
                guides.push({axis: 'x', value: bestX.value});
            }
            if (bestY) {
                bounds.y += bestY.delta;
                guides.push({axis: 'y', value: bestY.value});
            }
            this.guides = guides;
            return bounds;
        },
        _on_drag: function(event) {
            if (!this.dragging) {
                return;
            }
            var element = this.design.elements[this.dragging.index];
            var dx = (event.pageX - this.dragging.start_x) / this.scale;
            var dy = (event.pageY - this.dragging.start_y) / this.scale;
            var fine = event.shiftKey;
            if (this.dragging.mode == 'move') {
                var bounds = {
                    x: Math.max(0, this._snap_value(this.dragging.element_x + dx, fine)),
                    y: Math.max(0, this._snap_value(this.dragging.element_y + dy, fine)),
                    width: element.width,
                    height: element.height,
                };
                bounds = this._apply_guides(this.dragging.index, bounds, fine);
                element.x = Math.max(0, bounds.x);
                element.y = Math.max(0, bounds.y);
            } else {
                this._resize_element(element, dx, dy, fine);
            }
            // Keep pointer movement local; update the form once on release.
            this._render_canvas();
        },
        _resize_element: function(element, dx, dy, fine) {
            var handle = this.dragging.handle;
            var x1 = this.dragging.element_x;
            var y1 = this.dragging.element_y;
            var x2 = x1 + this.dragging.element_width;
            var y2 = y1 + this.dragging.element_height;
            if (handle.includes('e')) {
                x2 = this._snap_value(x2 + dx, fine);
            }
            if (handle.includes('s')) {
                y2 = this._snap_value(y2 + dy, fine);
            }
            if (handle.includes('w')) {
                x1 = this._snap_value(x1 + dx, fine);
            }
            if (handle.includes('n')) {
                y1 = this._snap_value(y1 + dy, fine);
            }
            if ((x2 - x1) < 2) {
                if (handle.includes('w')) {
                    x1 = x2 - 2;
                } else {
                    x2 = x1 + 2;
                }
            }
            if ((y2 - y1) < 2) {
                if (handle.includes('n')) {
                    y1 = y2 - 2;
                } else {
                    y2 = y1 + 2;
                }
            }
            element.x = Math.max(0, x1);
            element.y = Math.max(0, y1);
            element.width = Math.max(2, x2 - x1);
            element.height = Math.max(2, y2 - y1);
            if (element.type == 'text') {
                this._resize_text_with_box(element, handle, fine);
            }
            var bounds = this._apply_guides(this.dragging.index, {
                x: element.x,
                y: element.y,
                width: element.width,
                height: element.height,
            }, fine);
            element.x = Math.max(0, bounds.x);
            element.y = Math.max(0, bounds.y);
        },
        _resize_text_with_box: function(element, handle, fine) {
            var width_ratio = element.width / Math.max(this.dragging.element_width, 1);
            var height_ratio = element.height / Math.max(this.dragging.element_height, 1);
            var scale;
            if (handle == 'n' || handle == 's') {
                scale = height_ratio;
            } else if (handle == 'e' || handle == 'w') {
                scale = width_ratio;
            } else {
                scale = Math.sqrt(width_ratio * height_ratio);
            }
            var step = fine ? 0.1 : 0.25;
            var fontSize = Math.max(1, this.dragging.element_font_size * scale);
            element.font_size = Math.max(1, Math.round(fontSize / step) * step);
        },
        _stop_drag: function() {
            if (this._drag_frame != null) {
                window.cancelAnimationFrame(this._drag_frame);
                this._drag_frame = null;
            }
            if (this._drag_event && this.dragging) {
                this._on_drag(this._drag_event);
            }
            this._drag_event = null;
            this.dragging = null;
            this.guides = [];
            jQuery(document).off('.labelDesigner');
            jQuery(window).off('.labelDesigner');
            this.render();
            this._save_design();
            this.focus_out();
        },
        _read_image_file: function(file, callback) {
            if (!file || this._readonly) {
                return;
            }
            var reader = new FileReader();
            reader.onload = event => {
                callback(event.target.result || '');
            };
            reader.readAsDataURL(file);
        },
        add_image_element: function() {
            if (this._readonly) {
                return;
            }
            this.image_file_input.val('');
            this.image_file_input.trigger('click');
        },
        add_element: function(type, defaults) {
            if (this._readonly) {
                return;
            }
            var sequence = this.design.elements.length + 1;
            var element = this._normalize_element(Object.assign({
                name: `${type} ${sequence}`,
                type: type,
                x: 2,
                y: 2 + ((sequence - 1) * 4),
                width: type == 'qrcode' ? 20 : 30,
                height: type == 'line' ? 2 :
                    (type == 'barcode' ? 16 : (type == 'image' ? 20 : 8)),
                value_template: type == 'text' ? widget_gettext('Text') :
                    (type == 'barcode' ? '{o.render.rec_name}' :
                    (type == 'qrcode' ? '{o.render.rec_name}' : '')),
                image_fit: 'contain',
                sample_value: '',
                vertical_align: 'top',
                rotation: 'none',
                barcode_name: type == 'barcode' ? DEFAULT_BARCODE_NAME : '',
                padding_x: 0,
                padding_y: 0,
                show_border: false,
                border_width: type == 'line' ? 0.4 : 0.5,
                border_color: type == 'line' ? '#111111' : '#111111',
            }, defaults || {}), sequence);
            this.design.elements.push(element);
            this.selected_index = this.design.elements.length - 1;
            this._touch({inspector: true});
        },
        delete_selected: function() {
            if (this._readonly || this.selected_index === null) {
                return;
            }
            this.design.elements.splice(this.selected_index, 1);
            this.design.elements.forEach((element, index) => {
                element.sequence = index + 1;
            });
            this.selected_index = null;
            this._touch({inspector: true});
        },
        _touch: function(options) {
            options = options || {};
            if (options.inspector) {
                this.render();
            } else {
                this._render_canvas();
            }
            this._save_design();
        },
        _save_design: function() {
            this._sync_design_fields();
            this.input.val(this.get_value());
            if (this.record && this.field) {
                this.field.set_client(this.record, this.get_value());
            }
        },
        get modified() {
            if (this.record && this.field) {
                var current = JSON.stringify(this.design || this._load_design());
                var stored = JSON.stringify(this._parse_design_value(
                    this.field.get_client(this.record) || ''));
                return stored != current;
            }
            return false;
        },
        get_value: function() {
            if (!this.design) {
                this.design = this._load_design();
            }
            return JSON.stringify(this.design, null, 2);
        },
        set_value: function() {
            if (this.record && this.field && this.modified) {
                this.field.set_client(this.record, this.get_value());
            }
        },
        set_readonly: function(readonly) {
            Sao.View.Form.LabelDesigner._super.set_readonly.call(this, readonly);
            this.el.toggleClass('readonly', readonly);
            this.toolbar.find('button').prop('disabled', readonly);
            this.inspector.find('input,select,textarea,button').prop('disabled', readonly);
        },
        focus: function() {
            this.canvas.focus();
        },
    });

    Sao.View.FormXMLViewParser.WIDGETS.label_designer = Sao.View.Form.LabelDesigner;
}());
