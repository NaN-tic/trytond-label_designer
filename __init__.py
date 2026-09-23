# This file is part of label_designer module for Tryton.
# The COPYRIGHT file at the top level of this repository contains
# the full copyright notices and license terms.
import importlib

from trytond.pool import Pool
from . import label

importlib.import_module('.frontend', __name__)


def register():
    Pool.register(
        label.LabelExpression,
        label.LabelTemplate,
        label.LabelTemplateElement,
        module='label_designer', type_='model')
    Pool.register(
        label.LabelTemplatePDFReport,
        module='label_designer', type_='report')
