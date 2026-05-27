from flask import Blueprint

# Instantiate the blueprint with namespacing.
# This registers static assets and template search paths specifically for this module.
periarticular_rct_bp = Blueprint(
    'periarticular_rct',
    __name__,
    template_folder='templates',
    static_folder='static',
    static_url_path='/static',
    url_prefix='/periarticular-rct'
)

# Defer imports of routes to avoid circular dependency issues
from . import routes
