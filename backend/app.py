"""
Application Flask - Plateforme RH Vulnérable
QueenV - CTF Web Challenge
"""

from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_from_directory, send_file
from flask_sqlalchemy import SQLAlchemy
from models import db, User, Application, Employee, Flag
from functools import wraps
from pathlib import Path
import os
from werkzeug.utils import secure_filename
import secrets

# Configuration
app = Flask(__name__, template_folder='templates', static_folder='static')
app.secret_key = 'dev-secret-key-change-in-prod'

# DB path
db_dir = Path(__file__).parent.parent / 'data'
db_dir.mkdir(exist_ok=True)
db_path = db_dir / 'app.db'

app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB max
UPLOAD_FOLDER = Path(__file__).parent / 'uploads'
ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'txt'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

db.init_app(app)

# Décorateurs
def login_required(f):
    """Vérifie que l'utilisateur est authentifié."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def hr_required(f):
    """Vérifie que l'utilisateur a le rôle RH."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        user = User.query.get(session['user_id'])
        if not user or user.role != 'hr':
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

def allowed_file(filename):
    """Vérifie l'extension du fichier."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ============== ROUTES PUBLIQUES ==============

@app.route('/')
def index():
    """Page d'accueil."""
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
        if user.role == 'hr':
            return redirect(url_for('hr_dashboard'))
        return redirect(url_for('candidate_dashboard'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Enregistrement d'un candidat."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        
        if not username or not email or not password:
            return render_template('register.html', error='Tous les champs sont requis')
        
        if User.query.filter_by(username=username).first():
            return render_template('register.html', error='Ce nom d\'utilisateur existe déjà')
        
        if User.query.filter_by(email=email).first():
            return render_template('register.html', error='Cet email est déjà utilisé')
        
        user = User(username=username, email=email, role='candidate')
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        return redirect(url_for('login', success='Inscription réussie!'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Connexion."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            
            if user.role == 'hr':
                return redirect(url_for('hr_dashboard'))
            return redirect(url_for('candidate_dashboard'))
        
        return render_template('login.html', error='Identifiants invalides')
    
    return render_template('login.html', success=request.args.get('success'))

@app.route('/logout')
def logout():
    """Déconnexion."""
    session.clear()
    return redirect(url_for('login'))

# ============== ROUTES CANDIDAT ==============

@app.route('/dashboard')
@login_required
def candidate_dashboard():
    """Dashboard candidat."""
    user = User.query.get(session['user_id'])
    if user.role != 'candidate':
        return redirect(url_for('hr_dashboard'))
    
    applications = Application.query.filter_by(user_id=user.id).all()
    return render_template('candidate/dashboard.html', applications=applications)

@app.route('/apply', methods=['GET', 'POST'])
@login_required
def apply():
    """Nouvelle candidature."""
    user = User.query.get(session['user_id'])
    if user.role != 'candidate':
        return redirect(url_for('candidate_dashboard'))
    
    if request.method == 'POST':
        position = request.form.get('position', '').strip()
        company = request.form.get('company', '').strip()
        message = request.form.get('message', '').strip()  # VULNÉRABLE À STORED XSS
        cv_file = request.files.get('cv')
        
        if not position or not company:
            return render_template('candidate/apply.html', error='Position et entreprise requis')
        
        cv_filename = None
        if cv_file and cv_file.filename:
            if not allowed_file(cv_file.filename):
                return render_template('candidate/apply.html', error='Format de fichier non autorisé')
            
            # Sauvegarde sécurisée du CV
            filename = secure_filename(cv_file.filename)
            filename = f"{secrets.token_hex(4)}_{filename}"
            cv_file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            cv_filename = filename
        
        app_obj = Application(
            user_id=user.id,
            position=position,
            company=company,
            message=message,
            cv_filename=cv_filename
        )
        db.session.add(app_obj)
        db.session.commit()
        
        return redirect(url_for('candidate_dashboard', success='Candidature créée!'))
    
    return render_template('candidate/apply.html')

@app.route('/application/<int:app_id>')
@login_required
def view_application(app_id):
    """Vue détail d'une candidature (candidat)."""
    app_obj = Application.query.get_or_404(app_id)
    user = User.query.get(session['user_id'])
    
    # Vérifier l'autorisation
    if user.role == 'candidate' and app_obj.user_id != user.id:
        return redirect(url_for('candidate_dashboard'))
    
    return render_template('candidate/application_detail.html', application=app_obj)

@app.route('/download/<int:app_id>/<filename>')
@login_required
def download_cv(app_id, filename):
    """
    Télécharger un CV depuis une candidature.
    Vérifie que l'utilisateur est bien propriétaire de la candidature.
    """
    user = User.query.get(session['user_id'])
    app_obj = Application.query.get_or_404(app_id)
    
    # Autorisation : uniquement le candidat propriétaire peut télécharger son CV
    if user.role != 'candidate' or app_obj.user_id != user.id:
        return redirect(url_for('candidate_dashboard'))

    if app_obj.cv_filename != filename:
        return redirect(url_for('candidate_dashboard'))
    
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(file_path):
        return redirect(url_for('candidate_dashboard'))
    
    return send_file(file_path, as_attachment=True, download_name=filename)

# ============== ROUTES RH ==============

@app.route('/hr/dashboard')
@hr_required
def hr_dashboard():
    """Dashboard RH."""
    applications = Application.query.all()
    return render_template('hr/dashboard.html', applications=applications)

@app.route('/hr/application/<int:app_id>', methods=['GET', 'POST'])
@hr_required
def hr_view_application(app_id):
    """Vue détail d'une candidature (RH)."""
    app_obj = Application.query.get_or_404(app_id)
    
    if request.method == 'POST':
        status = request.form.get('status', '')
        if status in ['pending', 'reviewed', 'accepted', 'rejected']:
            app_obj.status = status
            db.session.commit()
    
    # ⚠️ IDOR VULNÉRABILITÉ : Le message n'est pas échappé en HTML
    # Les balises HTML/JavaScript sont exécutées
    return render_template('hr/application_detail.html', application=app_obj)

@app.route('/hr/download/<int:app_id>/<filename>')
@hr_required
def hr_download_cv(app_id, filename):
    """Télécharger un CV depuis le dashboard RH."""
    app_obj = Application.query.get_or_404(app_id)
    
    if app_obj.cv_filename != filename:
        return redirect(url_for('hr_dashboard'))
    
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(file_path):
        return redirect(url_for('hr_dashboard'))
    
    return send_file(file_path, as_attachment=True, download_name=filename)

# ============== API RH JSON ==============

@app.route('/api/hr/employees', methods=['GET'])
@hr_required
def api_hr_employees():
    """
    API RH : Liste tous les employés avec données sensibles.
    ⚠️ EXCESSIVE DATA EXPOSURE VULNÉRABILITÉ :
    Expose salaire, notes RH, et autres données sensibles
    """
    employees = Employee.query.all()
    return jsonify({
        'success': True,
        'employees': [emp.to_dict() for emp in employees]
    })

@app.route('/api/hr/employee/<int:emp_id>', methods=['GET'])
@hr_required
def api_hr_employee(emp_id):
    """API RH : Détail d'un employé."""
    employee = Employee.query.get_or_404(emp_id)
    return jsonify({
        'success': True,
        'employee': employee.to_dict()
    })

# ============== ERROR HANDLERS ==============

@app.errorhandler(404)
def not_found(e):
    return render_template('errors/404.html'), 404

@app.errorhandler(500)
def internal_error(e):
    return render_template('errors/500.html'), 500

# ============== CLI COMMANDS ==============

@app.cli.command()
def init_db_cmd():
    """Initialise la base de données."""
    with app.app_context():
        db.create_all()
        print("✓ Base de données initialisée")

@app.cli.command()
def seed_db():
    """Ajoute des données de test."""
    from seed import seed_data
    with app.app_context():
        seed_data(db)

if __name__ == '__main__':
    with app.app_context():
        # Créer les tables
        db.create_all()
        print("✓ Base de données initialisée")
        
        # Seed les données si la base est vide
        if User.query.filter_by(role='hr').first() is None:
            print("🌱 Seed des données...")
            from seed import seed_data
            seed_data(db)
    
    app.run(debug=True, host='0.0.0.0', port=5000)
