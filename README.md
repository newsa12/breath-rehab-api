# 호흡 재활 플랫폼 API

개인 맞춤형 호흡 재활 플랫폼 프로토타입 - FastAPI + MongoDB

## 빠른 시작

### 필수 요구사항
- Docker
- Docker Compose

### 설치 및 실행

1. 저장소 클론
```bash
git clone https://github.com/your-username/breath-rehab-api.git
cd breath-rehab-api
```

2. Docker로 실행
```bash
docker compose up -d
```

3. API 접속
- Swagger UI: http://localhost:8080/docs
- API: http://localhost:8080

### 중지
```bash
docker compose down
```

## 프로젝트 구조
```
.
├── main.py              # FastAPI 앱
├── models.py            # Pydantic 모델
├── database.py          # MongoDB 연결
├── requirements.txt     # Python 의존성
├── Dockerfile           # Docker 이미지 설정
├── compose.yml          # Docker Compose 설정
└── README.md
```

## API 엔드포인트

### 설문조사
- `POST /api/data` - 설문조사 제출

### 호흡 세션
- `POST /api/sessions` - 세션 업로드
- `GET /api/sessions` - 세션 조회
- `GET /api/sessions/{id}` - 세션 상세

### 사용자
- `GET /api/users/{user_id}` - 프로필 조회

### 통계
- `GET /api/stats/summary` - 전체 통계

## 기술 스택
- **Backend**: FastAPI 0.121.0
- **Database**: MongoDB 7.0
- **Container**: Docker & Docker Compose
- **Python**: 3.11

## 개발 모드

코드 수정 시 자동 reload:
```bash
docker compose up -d
docker compose logs -f api
```

## 트러블슈팅

### 포트 충돌
```bash
# MongoDB 포트 확인
sudo lsof -i :27017
sudo systemctl stop mongod
```

### 로그 확인
```bash
docker compose logs -f api
docker compose logs -f mongo
```

### 완전 재시작
```bash
docker compose down -v
docker compose up -d --build
```

## 라이센스
MIT License

