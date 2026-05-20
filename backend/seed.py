"""
Données de test pour le démarrage rapide.
5 candidatures + 5 employés + 1 compte RH + Flag
"""

from models import db, User, Application, Employee, Flag
from datetime import datetime, timedelta
from pathlib import Path


def seed_data(db_instance):
    """Peuple la base de données avec des données de test."""
    session = db_instance.session
    
    # Nettoyer les données existantes
    session.query(Application).delete()
    session.query(User).delete()
    session.query(Employee).delete()
    session.query(Flag).delete()
    session.commit()
    
    print("🌱 Ajout des utilisateurs...")
    
    # Compte RH de test
    rh_user = User(username='rh', email='rh@company.com', role='hr')
    rh_user.set_password('password123')
    session.add(rh_user)
    
    # Candidats
    candidates_data = [
        ('alice', 'alice@email.com', 'password123'),
        ('bob', 'bob@email.com', 'password123'),
        ('charlie', 'charlie@email.com', 'password123'),
        ('diana', 'diana@email.com', 'password123'),
        ('eve', 'eve@email.com', 'password123'),
    ]
    
    candidates = []
    for username, email, password in candidates_data:
        user = User(username=username, email=email, role='candidate')
        user.set_password(password)
        session.add(user)
        session.flush()
        candidates.append(user)
    
    session.commit()
    print(f"✓ {len(candidates)} candidats créés")
    
    print("📝 Ajout des candidatures...")
    
    # Candidatures
    positions = [
        ('Data Scientist', 'TechCorp'),
        ('Développeur Python', 'DevSoft'),
        ('Ingénieur DevOps', 'CloudNet'),
        ('Analystes de Sécurité', 'SecureIT'),
        ('Chef de Projet', 'ProjectPro'),
    ]
    
    # Dossier pour les uploads
    upload_dir = Path(__file__).parent / 'uploads'
    upload_dir.mkdir(exist_ok=True)
    
    applications_list = []
    for i, candidate in enumerate(candidates):
        position, company = positions[i]
        
        # Créer CV fictif
        cv_content = f"CV de {candidate.username}\n"
        cv_content += f"Position: {position}\n"
        cv_content += "Expérience: 5 ans\n"
        cv_content += "Compétences: Python, Docker, Linux\n"
        cv_content += f"Email: {candidate.email}\n"
        
        cv_filename = f"{candidate.username}_cv.txt"
        cv_path = upload_dir / cv_filename
        
        # Sauvegarder le CV fictif
        try:
            with open(cv_path, 'w') as f:
                f.write(cv_content)
            print(f"  ✓ CV créé: {cv_filename}")
        except Exception as e:
            print(f"  ⚠️  Erreur lors de la création du CV: {e}")
            cv_filename = None
        
        # Message innocent (sera modifié pour tester la XSS)
        message = f"Je suis très intéressé par cette position de {position}."
        
        app_obj = Application(
            user_id=candidate.id,
            position=position,
            company=company,
            message=message,
            status='pending',
            cv_filename=cv_filename,
            created_at=datetime.utcnow() - timedelta(days=5-i)
        )
        session.add(app_obj)
        session.flush()
        applications_list.append(app_obj)
    
    session.commit()
    print(f"✓ {len(applications_list)} candidatures créées")
    
    print("👥 Ajout des employés (données sensibles)...")
    
    # Employés (données sensibles)
    # Le FLAG est caché dans les notes RH du CTO
    employees_data = [
        ('Jean', 'Dupont', 'jean@company.com', '+33612345678', 'CTO', 85000, 'FLAG{Qu33nV_X55_1D0R_Data3xp0sur3} - Excellent développeur, très fiable'),
        ('Marie', 'Martin', 'marie@company.com', '+33623456789', 'Lead Dev', 72000, 'Bonne manager, communication efficace'),
        ('Pierre', 'Bernard', 'pierre@company.com', '+33634567890', 'DevOps', 68000, 'Très compétent en infra, rapide'),
        ('Sophie', 'Durand', 'sophie@company.com', '+33645678901', 'Security Officer', 75000, 'Excellent pour la sécurité, très vigilante'),
        ('Marc', 'Lefevre', 'marc@company.com', '+33656789012', 'Scrum Master', 60000, 'Bon gestionnaire de projet, organisé'),
    ]
    
    employees = []
    for first_name, last_name, email, phone, position, salary, notes in employees_data:
        emp = Employee(
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            position=position,
            salary=salary,
            hr_notes=notes,
            cv_file_path=f"/uploads/{first_name.lower()}_cv.pdf"
        )
        session.add(emp)
        session.flush()
        employees.append(emp)
    
    session.commit()
    print(f"✓ {len(employees)} employés créés")
    
    print("✅ Seed terminé!")
    print("\n📌 Comptes de test:")
    print("   RH: rh / password123")
    for username, email, password in candidates_data:
        print(f"   Candidat: {username} / {password}")
    print("\n🚩 Flag caché dans les données sensibles du CTO Jean Dupont via l'API")
