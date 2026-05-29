import os
from flask import Flask, redirect, url_for
from periarticular_rct import periarticular_rct_bp
from periarticular_rct.models import db

def create_app():
    app = Flask(__name__)
    
    app.config['SECRET_KEY'] = 'dev-secret-key-12345'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///rct_database.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # Configure 3D Model uploads path
    upload_dir = os.path.join(app.root_path, 'uploads', 'models')
    app.config['CUSTOM_MODELS_UPLOAD_FOLDER'] = upload_dir
    os.makedirs(upload_dir, exist_ok=True)

    db.init_app(app)
    
    app.register_blueprint(periarticular_rct_bp)
    
    # Route for root redirecting to dashboard
    @app.route('/')
    def index():
        return redirect(url_for('periarticular_rct.patient_dashboard'))

    with app.app_context():
        db.create_all()
        
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host='127.0.0.1', port=5000, debug=True)
