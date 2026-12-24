import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-this-secret")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "mysql+pymysql://campusconnect:campusconnect@db:3306/campusconnect",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true"
    MAX_CONTENT_LENGTH = 3 * 1024 * 1024
    BRANCH_CODES = [code.strip().upper() for code in os.environ.get("BRANCH_CODES", "CS,EC,IS,AIML,ME,CV,EE").split(",") if code.strip()]
    COLLEGE_NAME = os.environ.get("COLLEGE_NAME", "CampusConnect College")
