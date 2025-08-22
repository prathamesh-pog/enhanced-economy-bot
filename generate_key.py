from cryptography.fernet import Fernet
key = Fernet.generate_key()
print(f"BACKUP_ENCRYPTION_KEY={key.decode()}")
