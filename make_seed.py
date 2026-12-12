import getpass, shutil, sqlite3, subprocess, sys, tempfile
from pathlib import Path
from werkzeug.security import generate_password_hash

root = Path(__file__).resolve().parent
tmp = Path(tempfile.mkdtemp())
names = ["tables", "v2", "v3", "v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11", "v12", "soft"]
scripts = [root / "scripts" / "init_db.py"] + [next((root / "migrations").glob(f"migrate_{n}*.py")) for n in names]
for s in scripts:
    subprocess.run([sys.executable, "-X", "utf8", str(s)], cwd=tmp, check=True)

subprocess.run([sys.executable, "-X", "utf8", str(root / "scripts" / "seed_demo_data.py")], cwd=tmp, check=True)
db = sqlite3.connect(tmp / "cafebot.db")
for user in ("admin", "staff"):
    pw = getpass.getpass(f"New password for {user}: ")
    db.execute("UPDATE users SET password_hash=? WHERE username=?", (generate_password_hash(pw), user))
db.commit()
db.execute("PRAGMA journal_mode=DELETE")
db.close()
shutil.copy(tmp / "cafebot.db", root / "railway_seed.sqlite3")
print("Created railway_seed.sqlite3")
