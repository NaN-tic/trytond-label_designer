# This file is part of label_designer module for Tryton.
import os

from trytond.protocols.wrappers import Response
from trytond.wsgi import app


MODULE_DIR = os.path.dirname(__file__)


def _asset_response(filename, mimetype):
    path = os.path.join(MODULE_DIR, filename)
    with open(path, 'rb') as fp:
        response = Response(fp.read(), mimetype=mimetype)
    response.headers['Cache-Control'] = 'no-store, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response


@app.route('/label_designer/custom.js')
@app.route('/custom.js')
def label_designer_custom_js(request):
    return _asset_response('custom.js', 'application/javascript')


@app.route('/label_designer/custom.css')
@app.route('/custom.css')
def label_designer_custom_css(request):
    return _asset_response('custom.css', 'text/css')
