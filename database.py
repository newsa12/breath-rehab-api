from pymongo import MongoClient
import os

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
client = MongoClient(MONGO_URI)
db = client["breathdb"]

sessions_collection = db["sessions"] # 호흡 세션 데이터
surveys_collection = db["surveys"] # 설문조사 데이터
users_collection = db["users"] # 사용자 프로필 (통합)