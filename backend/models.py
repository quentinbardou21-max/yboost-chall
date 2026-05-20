"""
Modèles SQLAlchemy pour la plateforme RH.
"""

from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

class User(db.Model):
    """Modèle utilisateur (candidat ou RH)."""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default='candidate')  # 'candidate' ou 'hr'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    applications = db.relationship('Application', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        """Hash et stocke le mot de passe."""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Vérifie le mot de passe."""
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'


class Application(db.Model):
    """Modèle candidature."""
    __tablename__ = 'applications'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    position = db.Column(db.String(150), nullable=False)
    company = db.Column(db.String(150), nullable=False)
    status = db.Column(db.String(50), default='pending')  # 'pending', 'reviewed', 'accepted', 'rejected'
    message = db.Column(db.Text)  # Message libre au recruteur - VULNÉRABLE À STORED XSS
    cv_filename = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Application {self.id} - {self.position}>'


class Employee(db.Model):
    """Modèle dossier employé (données sensibles)."""
    __tablename__ = 'employees'
    
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20))
    position = db.Column(db.String(150), nullable=False)
    salary = db.Column(db.Float)  # DONNÉ SENSIBLE - À NE PAS EXPOSER
    hr_notes = db.Column(db.Text)  # DONNÉ SENSIBLE - À NE PAS EXPOSER
    cv_file_path = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Employee {self.first_name} {self.last_name}>'
    
    def to_dict(self):
        """Convertit en dictionnaire (utilisé par l'API RH)."""
        return {
            'id': self.id,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'email': self.email,
            'phone': self.phone,
            'position': self.position,
            'salary': self.salary,  # EXCESSIVE DATA EXPOSURE ⚠️
            'hr_notes': self.hr_notes,  # EXCESSIVE DATA EXPOSURE ⚠️
            'cv_file_path': self.cv_file_path,
        }


class Flag(db.Model):
    """Modèle flag (pour le challenge)."""
    __tablename__ = 'flags'
    
    id = db.Column(db.Integer, primary_key=True)
    flag_text = db.Column(db.String(255), unique=True, nullable=False)
    employee_id = db.Column(db.Integer, db.ForeignKey('employees.id'))
    hidden_in = db.Column(db.String(100))  # 'employee_notes', 'api_response', etc.
    
    def __repr__(self):
        return f'<Flag {self.id}>'
