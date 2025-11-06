from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from models import (
    SessionUpload, AnalysisResult, OnboardingSurvey, SignalData,
    SurveyAnswers, UserProfile, MetaInfo
)
from database import sessions_collection, surveys_collection, users_collection
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from bson import ObjectId
import statistics

app = FastAPI(
    title="호흡 재활 플랫폼 API",
    description="개인 맞춤형 호흡 재활 플랫폼 프로토타입 API",
    version="1.0.0"
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 유틸리티 함수
def analyze_signal(signal: SignalData) -> AnalysisResult: # -> AnalysisResult가 없다면? FastAPI의 자동 응답검증, 문서화 기능 상실
    """호흡 신호 분석 함수"""
    if not signal.raw_data:
        raise ValueError("raw_data가 비어있습니다")
    
    duration = len(signal.raw_data) / signal.sampling_rate * 1000 # ms
    max_val = max(signal.raw_data)
    min_val = min(signal.raw_data)
    mean_val = statistics.mean(signal.raw_data)

    # 강도 판단: 최대값이 80 이상이면 High
    strength = "High" if max_val > 80 else "Low"
    
    # 패치 카운트: 2.5ms마다 하나의 패치로 계산 (400Hz 기준)
    patch_count = len(signal.raw_data) // 100 if len(signal.raw_data) >= 100 else 1

    return AnalysisResult(
        duration_ms=duration,
        strength=strength,
        patch_count=patch_count,
        max_pressure=max_val,
        min_pressure=min_val,
        mean_pressure=mean_val
    )

def object_id_to_str(doc: dict) -> dict:
    """MongoDB의 ObjectId를 문자열로 변환"""
    if doc and "_id" in doc:
        doc["_id"] = str(doc["_id"])
    return doc

# 엔드포인트

@app.get("/")
def root():
    """API 루트 - 헬스체크"""
    return {
        "message": "호흡 재활 플랫폼 API",
        "status": "running",
        "version": "1.0.0",
        "endpoints": {
            "survey": "POST /api/data {type=onboarding_survey}",
            "session": "POST /api/sessions",
            "get_sessions": "GET /api/sessions?user_id=xxx",
            "user_profile": "GET /api/users/{user_id}"
        }
    }

# 설문조사 & 세션 데이터 통합 엔드포인트

@app.post("/api/data")
def submit_data(data: Dict[str, Any]): 
                # 어떤 형식이든 일단 JSON(딕셔너리)으로 받겠다 
                # -> type 값에 따라 유연하게 분기 처리
    """
    통합 데이터 제출 엔드포인트

    Flutter에서 두 가지 타입의 데이터를 이 엔드포인트로 전송:
    1. type="onboarding_survey": 설문조사 응답
    2. type="session": 호흡 세션 데이터 (향후 확장용)
    """
    try: # try ~ except ~ : 에러 핸들링 구문
        data_type = data.get("type") # data 딕셔너리에서 type이라는 키 값 가져옴. 없으면 None
        
        if data_type == "onboarding_survey":
            # 설문조사 데이터 처리
            survey = OnboardingSurvey(**data)

            # MongoDB에 저장
            survey_doc = survey.model_dump()
            survey_doc["created_at"] = datetime.now(timezone.utc)

            result = surveys_collection.insert_one(survey_doc)

            return {
                "message": "설문조사가 성공적으로 제출되었습니다.",
                "survey_id": str(result.inserted_id),
                "type": "onboarding_survey"
            }
        else:
            # 알 수 없는 타입
            raise HTTPException(
                status_code=400,
                detail=f"지원하지 않는 데이터 타입입니다: {data_type}"
            )
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"데이터 형식 오류: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"서버 오류: {str(e)}")
    

# 호흡 세션 관련 엔드포인트
@app.post("/api/sessions")
def create_session(session: SessionUpload):
    """
    새로운 호흡 세션 데이터 업로드
    
    Arduino에서 수집한 압력 데이터를 서버에 저장합니다.
    """
    try:
        # 신호 분석
        analysis = analyze_signal(session.signal)

        # MongoDB에 저장할 문서 구성
        doc = session.model_dump()
        doc["analysis"] = analysis.model_dump()
        doc["timestamp"] = datetime.now(timezone.utc)

        # 삽입
        result = sessions_collection.insert_one(doc)

        return {
            "message": "세션이 성공적으로 업로드되었습니다",
            "session_id": str(result.inserted_id),
            "analysis": analysis.model_dump()
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"서버 오류: {str(e)}")
    
@app.get("/api/sessions")
def get_sessions( # 쿼리 파라미터: URL의 ? 뒤에 붙는 값들
    user_id: Optional[str] = Query(None, description="사용자 ID로 필터링"),
    session_name: Optional[str] = Query(None, description="세션 이름으로 필터링"),
    limit: int = Query(10, ge=1, le=100, description="조회할 세션 개수")
):
    """
    호흡 세션 목록 조회
    
    - user_id: 특정 사용자의 세션만 조회
    - session_name: 특정 모드(MAX/NORMAL)의 세션만 조회
    """
    try:
        query = {}
        if user_id:
            query["user_id"] = user_id
        if session_name:
            query["session_name"] = session_name

        cursor = sessions_collection.find(query).sort("timestamp", -1).limit(limit)

        sessions = []
        for doc in cursor:
            sessions.append(object_id_to_str(doc))

        return {
            "count": len(sessions),
            "sessions": sessions
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"조회 실패: {str(e)}")
    
@app.get("/api/sessions/{session_id}")
def get_session_detail(session_id: str):
    """특정 세션의 상세 정보 조회"""
    try:
        if not ObjectId.is_valid(session_id):
            raise HTTPException(status_code=400, detail="유효하지 않은 session_id")
        
        doc = sessions_collection.find_one({"_id": ObjectId(session_id)})

        if not doc:
            raise HTTPException(status_code=404, detail="세션을 찾을 수 없습니다")
        
        return object_id_to_str(doc)
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"조회 실패: {str(e)}")
    
# 설문조사 관련 엔드포인트
@app.get("/api/surveys/{user_id}")
def get_user_survey(user_id: str):
    try:
        #user_id가 있는 경우 해당 사용자의 설문 조회
        # if user_id:
        doc = surveys_collection.find_one(
            {"user_id": user_id}, # flutter에서 user_id를 반드시 보내야 합니다
            sort=[("created_at", -1)]
        )
        # else:
        #     doc = surveys_collection.find_one(sort=[("created_at", -1)])

        if not doc:
            raise HTTPException(status_code=404, detail=f"user_id '{user_id}'의 설문조사를 찾을 수 없습니다")
        
        return object_id_to_str(doc)
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"조회 실패: {str(e)}")
    
# 사용자 통합 정보
@app.get("/api/users/{user_id}")
def get_user_profile(user_id: str):
    """
    사용자 프로필 조회 (설문 + 세션 통계)
    
    사용자의 설문조사 응답과 세션 통계를 통합하여 반환합니다.
    """
    try:
        # 설문조사 조회
        survey_doc = surveys_collection.find_one(
            # {"$or": [
            #     {"answers.user_id": user_id},
            #     {"user_id": user_id}
            # ]},
            {"user_id": user_id},
            sort=[("created_at", -1)]
        )

        # 세션 조회
        sessions = list(sessions_collection.find({"user_id": user_id}).sort("timestamp", -1))

        # 세션 통계 계산
        session_stats = {
            "total_sessions": len(sessions),
            "total_duration_ms": sum(s.get("analysis", {}).get("duration_ms", 0) for s in sessions),
            "latest_session": object_id_to_str(sessions[0]) if sessions else None
        }

        return {
            "user_id": user_id,
            "survey": survey_doc.get("answers") if survey_doc else None,
            "session_stats": session_stats,
            "survey_submitted_at": survey_doc.get("created_at").isoformat() if survey_doc else None
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"조회 실패: {str(e)}")

@app.get("/api/stats/summary")
def get_summary_stats():
    """
    전체 시스템 통계

    개발/디버깅용 엔드포인트
    """
    try:
        total_surveys = surveys_collection.count_documents({})
        total_sessions = sessions_collection.count_documents({})

        # 최근 세션들
        recent_sessions = list(
            sessions_collection.find()
            .sort("timestamp", -1)
            .limit(5)
        )

        return {
            "total_surveys": total_surveys,
            "total_sessions": total_sessions,
            "recent_sessions": [object_id_to_str(s) for s in recent_sessions]
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"조회 실패: {str(e)}")
    
# 데이터 삭제 (개발용)
@app.delete("/api/sessions/{session_id}")
def delete_session(session_id: str):
    """세션 삭제 (개발/테스트용)"""
    try:
        if not ObjectId.is_valid(session_id):
            raise HTTPException(status_code=400, detail="유효하지 않은 session_id")
        
        result = sessions_collection.delete_one({"_id": ObjectId(session_id)})

        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="세션을 찾을 수 없습니다")
        
        return {"message": "세션이 삭제되었습니다", "session_id": session_id}
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"삭제 실패: {str(e)}")