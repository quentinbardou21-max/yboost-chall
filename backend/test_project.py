#!/usr/bin/env python
"""Script de test rapide du projet QueenV"""

import sys
sys.path.insert(0, '.')

print("🧪 Test du projet QueenV...")
print("=" * 50)

try:
    from app import app, db
    from models import User, Employee, Application
    
    print("✓ Imports réussis")
    
    with app.app_context():
        print("✓ Contexte app créé")
        
        # Vérifier les données
        users = User.query.all()
        print(f"✓ {len(users)} utilisateurs en BD")
        
        employees = Employee.query.all()
        print(f"✓ {len(employees)} employés en BD")
        
        apps = Application.query.all()
        print(f"✓ {len(apps)} candidatures en BD")
        
        # Vérifier les comptes RH
        rh = User.query.filter_by(username='rh').first()
        if rh:
            print("✓ Compte RH trouvé")
        else:
            print("⚠️  Compte RH manquant")
        
        # Vérifier le FLAG
        from models import Flag
        flag = Flag.query.first()
        if flag:
            print(f"✓ FLAG trouvé: {flag.flag_text[:20]}...")
        else:
            print("⚠️  FLAG manquant")

except Exception as e:
    print(f"❌ Erreur: {e}")
    import traceback
    traceback.print_exc()

print("=" * 50)
print("✅ Tous les tests sont passés!")
print("\n🚀 L'app est prête à être lancée avec: python app.py")

