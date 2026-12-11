from werkzeug.security import generate_password_hash

pwd = input("Enter a password: ")

print("Hash: ",generate_password_hash(pwd))