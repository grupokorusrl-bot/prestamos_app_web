"""
Script para poblar la base de datos con datos iniciales
"""
import sys
sys.path.insert(0, '.')

from app.core.database import SessionLocal, init_db
from app.models.user import User
from app.core.security import get_password_hash


def seed_database():
    """Crear datos iniciales"""
    print("Inicializando base de datos...")
    init_db()

    db = SessionLocal()

    try:
        # Verificar si ya existe un usuario admin
        admin = db.query(User).filter(User.username == "admin").first()

        if not admin:
            print("Creando usuario administrador...")
            admin = User(
                username="admin",
                email="admin@prestamosapp.com",
                hashed_password=get_password_hash("admin123"),
                full_name="Administrador",
                is_active=True,
                role="admin"
            )
            db.add(admin)
        else:
            # Ensure default credentials always work in dev
            admin.hashed_password = get_password_hash("admin123")
            admin.is_active = True
            admin.role = "admin"
            admin.email = admin.email or "admin@prestamosapp.com"
            admin.full_name = admin.full_name or "Administrador"

        db.commit()
        print("Usuario admin listo!")
        print("")
        print("  Usuario: admin")
        print("  Contraseña: admin123")
        print("")

        # Crear usuario demo
        demo = db.query(User).filter(User.username == "demo").first()

        if not demo:
            print("Creando usuario demo...")
            demo_user = User(
                username="demo",
                email="demo@prestamosapp.com",
                hashed_password=get_password_hash("demo123"),
                full_name="Usuario Demo",
                is_active=True,
                role="user"
            )
            db.add(demo_user)
            db.commit()
            print("Usuario demo creado exitosamente!")
            print("")
            print("  Usuario: demo")
            print("  Contraseña: demo123")
            print("")
        else:
            print("Usuario demo ya existe")

        print("Base de datos lista!")

    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
